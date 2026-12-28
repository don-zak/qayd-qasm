"""AI Quantum Interpreter Middleware — Safe NL-to-OpenQASM 3.0 Bridge for Ollama."""
from __future__ import annotations
import json, re, urllib.request
from .builder import QAYDCircuitBuilder
from . import generator as gen

SYSTEM_PROMPT = (
    "You are a deterministic quantum circuit intent parser. "
    "Extract the user request into a strict JSON object with keys: "
    "algorithm (one of: ghz, vqe, qaoa, qft, ramsey, hahn_echo), "
    "qubits (integer 2 to 12), delay_ns (integer 0 to 5000), dd_scheme (XY4, XY8, or CPMG). "
    "Respond ONLY with valid JSON, no markdown or explanation."
)

def _fallback_parse(prompt: str) -> dict:
    p = prompt.lower()
    m_q = re.search(r"(\d+)\s*(?:qubit|كيوبت|q\b)", p)
    qubits = max(2, min(12, int(m_q.group(1)))) if m_q else 5
    m_d = re.search(r"(\d+)\s*(?:ns|نانو)", p)
    delay_ns = int(m_d.group(1)) if m_d else 900

    if "vqe" in p or "molecule" in p or "جزي" in p or "كيمياء" in p:
        algo = "vqe"
    elif "qaoa" in p or "maxcut" in p or "تحسين" in p:
        algo = "qaoa"
    elif "qft" in p or "fourier" in p or "فورييه" in p:
        algo = "qft"
    elif "ramsey" in p:
        algo = "ramsey"
    elif "hahn" in p or "echo" in p:
        algo = "hahn_echo"
    else:
        algo = "ghz"

    scheme = "CPMG" if "cpmg" in p else ("XY4" if "xy4" in p else "XY8")
    return {"algorithm": algo, "qubits": qubits, "delay_ns": delay_ns, "dd_scheme": scheme}

def interpret_prompt_to_qasm(prompt: str, model: str = "qwen2.5-coder:latest", ollama_url: str = "http://127.0.0") -> dict:
    """Translate natural language prompt via local Ollama (with deterministic fallback) into verified OpenQASM 3.0."""
    source = "deterministic_fallback"
    intent = _fallback_parse(prompt)

    try:
        payload = json.dumps({"model": model, "system": SYSTEM_PROMPT, "prompt": prompt, "stream": False}).encode("utf-8")
        req = urllib.request.Request(ollama_url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw_json = json.loads(resp.read().decode("utf-8")).get("response", "").strip()
            cleaned = re.sub(r"^```(?:json)?|```$", "", raw_json, flags=re.MULTILINE).strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict) and "algorithm" in parsed:
                intent.update({
                    "algorithm": str(parsed.get("algorithm", intent["algorithm"])).lower(),
                    "qubits": max(2, min(12, int(parsed.get("qubits", intent["qubits"])))),
                    "delay_ns": max(0, min(10000, int(parsed.get("delay_ns", intent["delay_ns"])))),
                    "dd_scheme": str(parsed.get("dd_scheme", intent["dd_scheme"])).upper(),
                })
                source = f"ollama:{model}"
    except Exception:
        pass

    algo = intent["algorithm"]
    n = intent["qubits"]
    delay = intent["delay_ns"]

    if algo == "vqe":
        fn = getattr(gen, "generate_vqe_hea", getattr(gen, "generate_vqe_uccsd", None))
        qasm = fn(n) if fn else QAYDCircuitBuilder(n).ghz_ladder().to_qasm()
    elif algo == "qaoa":
        qasm = gen.generate_qaoa(n)
    elif algo == "qft":
        qasm = gen.generate_qft(n)
    elif algo == "ramsey":
        qasm = gen.generate_ramsey(n, max(200, delay))
    elif algo == "hahn_echo":
        qasm = gen.generate_hahn_echo(n, max(200, delay))
    else:
        b = QAYDCircuitBuilder(n).ghz_ladder()
        if delay > 0 and n >= 3:
            b.delay(delay, n - 1)
        qasm = b.to_qasm()

    return {"intent": intent, "qasm": qasm, "source": source}
