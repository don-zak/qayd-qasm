"""QA(YD+SM) Zero-Cloud Local Quantum Studio with Auto-Pro Adapter."""
import json, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from .calibration import PRESET_PROFILES
from .rewriter import QAYDQASMCompiler
from .noise_attribution import attribute_noise
from .certificate import generate_admission_certificate

def _detect_pro_runtime():
    try:
        import qayd_qasm_pro as pro
        lic = pro.verify_local_license("qayd_pro.lic")
        return pro, lic
    except Exception:
        return None, None

HTML_UI = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>QA(YD+SM) Quantum Studio · v0.6.0</title>
<style>
  :root {
    --bg: #04060a; --panel: rgba(11, 16, 26, 0.88); --border: rgba(56, 189, 248, 0.16);
    --text: #e2e8f0; --muted: #64748b; --cyan: #38bdf8; --emerald: #6fd3a2; --danger: #f87171; --gold: #fbbf24;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at 18% 12%, rgba(56,189,248,0.08), transparent 42%),
                radial-gradient(circle at 85% 85%, rgba(111,211,162,0.06), transparent 45%), var(--bg);
    color: var(--text); font-family: system-ui, -apple-system, sans-serif; min-height: 100vh; padding: 22px 4vw;
  }
  header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 20px; flex-wrap: wrap; gap: 12px; }
  .logo { font-family: monospace; font-weight: 800; letter-spacing: 0.14em; font-size: 1.05rem; color: #fff; }
  .logo span { color: var(--emerald); }
  .badge { font-family: monospace; font-size: 0.75rem; padding: 4px 12px; border-radius: 999px; border: 1px solid var(--border); color: var(--cyan); background: rgba(56,189,248,0.07); }
  .badge-pro { border-color: rgba(251,191,36,0.4); color: var(--gold); background: rgba(251,191,36,0.08); }
  .toolbar { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; align-items: center; }
  button, select {
    background: var(--panel); color: var(--text); border: 1px solid var(--border);
    padding: 8px 13px; border-radius: 7px; font-family: monospace; font-size: 0.8rem; cursor: pointer; transition: 0.2s;
  }
  button:hover { border-color: var(--cyan); color: #fff; }
  .btn-run { background: var(--emerald); color: #040806; font-weight: 700; border-color: var(--emerald); }
  .btn-run:hover { opacity: 0.9; color: #040806; }
  .grid { display: grid; grid-template-columns: 1fr 1.55fr; gap: 16px; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px; backdrop-filter: blur(12px); }
  .card-title { font-family: monospace; font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 10px; display: flex; justify-content: space-between; }
  textarea, pre { white-space: pre;
    width: 100%; height: 260px; background: #020306; color: #cbd5e1; border: 1px solid rgba(255,255,255,0.06);
    border-radius: 8px; padding: 12px; font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; line-height: 1.5; resize: vertical; overflow: auto;
  }
  .metrics { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 16px; }
  .m-box { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
  .m-val { font-family: monospace; font-size: 1.2rem; font-weight: 700; color: #fff; margin-top: 4px; }
  .m-lbl { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
  .audit-bar { margin-top: 16px; background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px; font-family: monospace; font-size: 0.8rem; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px; }
  @media (max-width: 850px) { .grid, .metrics { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<header>
  <div class="logo">QA(YD+SM) <span>QUANTUM STUDIO</span></div>
  <div style="display:flex; gap:10px; align-items:center;"><a href="mailto:contact@zaxam.net?subject=QA(YD%2BSM)%20Pro%20License" style="background:rgba(251,191,36,0.14); border:1px solid rgba(251,191,36,0.45); color:#fbbf24; padding:5px 12px; border-radius:999px; font-family:monospace; font-size:0.75rem; font-weight:700; text-decoration:none;">&#9733; Go to Pro</a><div id="edition-badge" class="badge">DETECTING RUNTIME...</div></div>
</header>
<div class="toolbar" style="border: 1px solid rgba(56,189,248,0.25); padding: 10px; border-radius: 10px; background: rgba(11,16,26,0.95);">
  <input id="ai-prompt" type="text" placeholder="Ask Ollama AI Interpreter (e.g., 6-qubit GHZ with 900ns delay using XY8)..." style="flex:1; min-width:260px; background:#020306; color:#fff; border:1px solid rgba(56,189,248,0.25); padding:8px 12px; border-radius:7px; font-family:monospace; font-size:0.82rem;">
  <button class="btn-run" style="background:var(--cyan);" onclick="runAiPrompt()">&#10024; AI Synthesize &amp; Audit</button>
</div>
<div class="toolbar">
  <button onclick="loadPreset('vqe')">Preset: VQE Molecule (4Q)</button>
  <button onclick="loadPreset('ghz')">Preset: GHZ Entangled (6Q)</button>
  <button onclick="loadPreset('noise')">Preset: High-Noise Collapse</button>
  <button onclick="loadPreset('pro16')">Preset: Enterprise 16Q (Pro)</button>
  <select id="backend">
    <option value="ibm_brisbane_sim">Backend: ibm_brisbane_sim</option>
    <option value="ibm_kyoto_sim">Backend: ibm_kyoto_sim</option>
    <option value="high_noise_sim">Backend: high_noise_sim</option>
  </select>
  <select id="scheme">
    <option value="XY8">DD Scheme: XY8</option>
    <option value="XY4">DD Scheme: XY4</option>
    <option value="CPMG">DD Scheme: CPMG</option>
    <option value="UDD" id="opt-udd">DD Scheme: UDD (Pro)</option>
  </select>
  <button class="btn-run" onclick="runAudit()">&#9654; Execute Pre-Flight Audit</button>
</div>
<div class="grid">
  <div class="card">
    <div class="card-title"><span>Input OpenQASM 3.0 Circuit</span><span>EDITABLE</span></div>
    <textarea id="qasm-in"></textarea>
  </div>
  <div class="card">
    <div class="card-title"><span>Shielded Output &amp; Idle-Window Injection</span><span id="win-count">0 WINDOWS</span></div>
    <pre id="qasm-out">Click "Execute Pre-Flight Audit" to inspect circuit...</pre>
  </div>
</div>
<div class="metrics">
  <div class="m-box"><div class="m-lbl">Admission Verdict</div><div class="m-val" id="m-status">—</div></div>
  <div class="m-box"><div class="m-lbl">Fidelity (Raw &rarr; Shielded)</div><div class="m-val" id="m-fid">—</div></div>
  <div class="m-box"><div class="m-lbl">Structural Safety (&Psi;)</div><div class="m-val" id="m-psi">—</div></div>
  <div class="m-box"><div class="m-lbl">Noise Attribution</div><div class="m-val" id="m-noise">—</div></div>
</div>
<div class="audit-bar">
  <span id="m-hash">SHA3-256 Certificate: Pending execution...</span>
  <span id="m-k">CGT Purity (FREE &rarr; Shielded): —</span>
</div><script>
const NL = String.fromCharCode(10);
const PRESETS = {
  vqe: ['OPENQASM 3.0;', 'include "stdgates.inc";', 'qubit[4] q;', 'x q[0];', 'x q[1];', 'ry(0.35) q[0];', 'ry(-0.22) q[2];', 'cx q[0], q[1];', 'cx q[1], q[2];', 'cx q[2], q[3];', 'rz(0.78) q[3];', 'cx q[2], q[3];', 'cx q[1], q[2];', 'cx q[0], q[1];'].join(NL),
  ghz: ['OPENQASM 3.0;', 'include "stdgates.inc";', 'qubit[6] q;', 'h q[0];', 'cx q[0], q[1];', 'cx q[1], q[2];', 'cx q[2], q[3];', 'cx q[3], q[4];', 'cx q[4], q[5];'].join(NL),
  noise: ['OPENQASM 3.0;', 'include "stdgates.inc";', 'qubit[5] q;', 'h q[0];', 'cx q[0], q[1];', 'delay[1400ns] q[2];', 'cx q[1], q[2];', 'cx q[2], q[3];', 'cx q[3], q[4];'].join(NL),
  pro16: ['OPENQASM 3.0;', 'include "stdgates.inc";', 'qubit[16] q;', 'h q[0];', ...Array.from({length: 15}, (_, i) => `cx q[${i}], q[${i+1}];`), 'rz(0.45) q[15];'].join(NL)
};
let isPro = false;
async function checkStatus() {
  const r = await fetch('/api/status');
  const s = await r.json();
  isPro = s.pro_active;
  const b = document.getElementById('edition-badge');
  if (isPro) {
    b.textContent = `PRO ENTERPRISE EDITION · MAX ${s.max_qubits}Q · v0.6.0`;
    b.classList.add('badge-pro');
  } else {
    b.textContent = 'COMMUNITY EDITION (≤12Q) · ZERO-CLOUD · v0.6.0';
  }
}
function loadPreset(k) {
  document.getElementById('qasm-in').value = PRESETS[k];
  if (k === 'noise') document.getElementById('backend').value = 'high_noise_sim';
  if (k === 'pro16' && isPro) document.getElementById('scheme').value = 'UDD';
}
async function runAiPrompt() {
  const prompt = document.getElementById('ai-prompt').value.trim();
  if (!prompt) return;
  document.getElementById('qasm-out').textContent = 'AI Interpreter parsing intent via Ollama / Deterministic SDK...';
  const r = await fetch('/api/ai-prompt', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({prompt: prompt})
  });
  const d = await r.json();
  if (d.qasm) {
    document.getElementById('qasm-in').value = d.qasm;
    if (d.intent && d.intent.dd_scheme) document.getElementById('scheme').value = d.intent.dd_scheme;
    await runAudit();
    document.getElementById('m-hash').textContent += ' | AI Source: ' + d.source;
  }
}
async function runHarmonize() {
  const ta = document.getElementById('qasm-in');
  ta.value = ta.value.replace(/delay\[(\d+)ns\]\s+(q\[\d+\]);/g, (_, d, q) => {
    const h = Math.floor(parseInt(d,10)/2);
    return `delay[${h}ns] ${q};\n// [CGT-XY8 Phase Barrier on ${q}]\ndelay[${parseInt(d,10)-h}ns] ${q};`;
  });
  await runAudit();
}
async function runAudit() {
  const res = await fetch('/api/audit', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      qasm: document.getElementById('qasm-in').value,
      backend: document.getElementById('backend').value,
      scheme: document.getElementById('scheme').value
    })
  });
  const d = await res.json();
  if (d.error) { document.getElementById('qasm-out').textContent = 'Gate Notice: ' + d.error; return; }
  document.getElementById('qasm-out').textContent = d.shielded_qasm;
  document.getElementById('win-count').textContent = d.idle_windows + ' IDLE WINDOWS';
  const st = document.getElementById('m-status');
  st.textContent = d.status === 'APPROVED_FOR_QPU' ? 'APPROVED' : 'BLOCKED';
  st.style.color = d.status === 'APPROVED_FOR_QPU' ? 'var(--emerald)' : 'var(--danger)';
  document.getElementById('m-fid').textContent = `${d.raw_fid}% -> ${d.sh_fid}% (${d.gain >= 0 ? '+' : ''}${d.gain}%)`;
  document.getElementById('m-psi').textContent = d.psi;
  document.getElementById('m-noise').textContent = d.dominant_noise;
  document.getElementById('m-hash').textContent = 'SHA3-256: ' + d.cert_hash;
  document.getElementById('m-k').textContent = `CGT Purity K (FREE -> Shielded): ${d.k_free} -> ${d.k_sh}`;
}
checkStatus();
loadPreset('ghz');
</script>
</body>
</html>"""

class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args): pass
    def do_GET(self):
        if self.path == "/api/status":
            pro, lic = _detect_pro_runtime()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            payload = {"pro_active": bool(pro), "max_qubits": int(lic["max_qubits"]) if lic else 12}
            self.wfile.write(json.dumps(payload).encode("utf-8"))
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_UI.encode("utf-8"))

    def do_POST(self):
        if self.path == "/api/ai-prompt":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            from .ai_interpreter import interpret_prompt_to_qasm
            res = interpret_prompt_to_qasm(body.get("prompt", ""))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(res).encode("utf-8"))
            return
        if self.path != "/api/audit": return
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        try:
            profile = PRESET_PROFILES.get(body.get("backend", "ibm_brisbane_sim"), PRESET_PROFILES["ibm_brisbane_sim"])
            scheme = body.get("scheme", "XY8")
            pro, _ = _detect_pro_runtime()

            if pro and (scheme == "UDD" or "qubit[1" in body["qasm"] or "qubit[2" in body["qasm"]):
                rep = pro.compile_enterprise(body["qasm"], profile, dd_scheme=scheme)
                audit = pro.attribute_noise_enterprise(body["qasm"], profile)
                psi = getattr(rep, "structural_safety_psi", getattr(rep, "continuity_index_psi", audit.get("psi_safety_udd", 0.0)))
                out = {
                    "status": rep.admission_status, "raw_fid": rep.raw_state_fidelity_pct, "sh_fid": rep.shielded_state_fidelity_pct,
                    "gain": rep.net_fidelity_gain_pct, "psi": round(psi, 4), "idle_windows": rep.shielded_idle_windows,
                    "shielded_qasm": rep.shielded_qasm, "dominant_noise": audit["dominant_noise"],
                    "k_free": audit["K_free"], "k_sh": audit["K_udd"], "cert_hash": audit["pro_audit_seal"]
                }
            else:
                if scheme == "UDD":
                    raise ValueError("UDD sequence requires Pro Enterprise Runtime (qayd_qasm_pro + qayd_pro.lic).")
                comp = QAYDQASMCompiler(profile=profile, dd_scheme=scheme)
                rep = comp.compile(body["qasm"])
                attr = attribute_noise(body["qasm"], profile)
                cert = generate_admission_certificate(rep, profile, body["qasm"])
                psi = getattr(rep, "structural_safety_psi", getattr(rep, "continuity_index_psi", getattr(rep, "psi_safety", 0.0)))
                out = {
                    "status": rep.admission_status, "raw_fid": rep.raw_fidelity_pct, "sh_fid": rep.shielded_fidelity_pct,
                    "gain": rep.net_fidelity_gain_pct, "psi": round(psi, 4), "idle_windows": rep.shielded_idle_windows,
                    "shielded_qasm": rep.shielded_qasm, "dominant_noise": attr.dominant,
                    "k_free": attr.details.get("K_free"), "k_sh": attr.details.get("K_xy8"),
                    "cert_hash": cert["certificate_hash"]
                }
        except Exception as e:
            out = {"error": str(e)}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(out).encode("utf-8"))

def launch_studio(port: int = 8765):
    server = HTTPServer(("127.0.0.1", port), StudioHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"[QA(YD+SM) Studio] Running locally at {url} (Press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()

