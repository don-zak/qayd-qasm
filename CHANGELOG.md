## - 2026-12-30
### Added
- **Zero-Regression Admission Gate:** Automatically bypasses DD injection and reverts to NONE when pulse overhead exceeds coherence gain (shielded_fidelity_pct < raw_fidelity_pct).
- **Baseline Mode (--dd-scheme none):** Explicit unshielded execution mode for reproducible benchmarking.
- **Automated Regression Tests:** Added 	ests/test_zero_regression.py and 	ests/test_cgt_harmonizer.py (64 passing tests).

### Fixed
- Unified schedule_and_shield across explicit and implicit idle windows in scheduler.py.
- Propagated dd_scheme to compute_B and compute_D in physics_sim.py.
- Fixed pulse count and active scheme reporting in OptimizationReport.
# Changelog

## - 2026-12-25
- Unified scientific package title and metadata across PyPI, GitHub, and ZAXAM-TECH portfolio.
- Added exact unitary support for parametric rotations (`rx`, `ry`, `rz`) and entangling gates (`cz`, `ecr`) in `physics_sim.py`.
- Added `CITATION.cff` and `docs/physics.md` for reproducible academic archival.

## - 2026-12-25
- Replaced heuristic formulas with exact Kraus-channel density-matrix evaluation ($N \le 7$) and analytical XY4 filter-function integration.
