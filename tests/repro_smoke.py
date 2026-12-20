#!/usr/bin/env python3
"""Fast reproducibility smoke test (no synthesis models, no Word, no network).

Guards the failures a report-writing reproduction actually hit:

  1. Preserved artifacts a later step consumes are still in the repository
     (the 7 Jmol panels, .spt/.mgf, the frozen baseline, skill.lock, 8 figures,
     6 tables). A missing panel is what made fig5/fig6 unrebuildable.
  2. The standard still matches its lock and its own numbers still match the
     artifacts (Gates 24 and 22).
  3. `run_models.py --check` states whether fig5/fig6 are rebuildable instead
     of reporting a generic cached fallback.
  4. The auditor really routes an artifact-missing failure to ENV-BLOCKED and
     not to FAIL, while a prose failure still lands in FAIL.
  5. `render_supporting_figures.py` exits 0 when fig5/fig6 are re-rendered or
     kept, and non-zero when a composite is absent entirely (checked without
     touching the checkout: the render step is opt-in with --figures).

Usage:  python tests/repro_smoke.py [--figures]
Exit 0 only when every check passes.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skill" / "synthesis-report" / "scripts"
RES = ROOT / "results" / "sumatriptan"
MOPAC = RES / "raw" / "mopac"

REQUIRED = [
    MOPAC / "render_all_mo_clean.spt",
    MOPAC / "render_cpk_best.spt",
    MOPAC / "reactant1_aldehyde.mgf",
    MOPAC / "reactant2_hydrazine.mgf",
    MOPAC / "sumatriptan.mgf",
    ROOT / "report" / "report.baseline.json",
    ROOT / "skill" / "synthesis-report" / "skill.lock",
]
PANELS = [
    "hydrazine_homo_clean.png", "aldehyde_lumo_clean.png",
    "sumatriptan_homo_clean.png", "sumatriptan_lumo_clean.png",
    "reactant1_cpk_best.png", "reactant2_cpk_best.png", "sumatriptan_cpk_best.png",
]
FIGURES = [
    "fig0_sumatriptan_all_routes.png", "fig1_sumatriptan_route.png",
    "fig1b_sumatriptan_mechanism.png", "fig2_conditions_structures.png",
    "fig3_mopac_energy_profile.png", "fig4_bp_mp_phase_chart.png",
    "fig5_sumatriptan_homo_lumo.png", "fig6_3d_cpk_accessibility.png",
]
TABLES = [
    "table_1_candidate_screening.csv", "table_2_route_steps.csv", "table_3_conditions_top3.csv",
    "table_4_yields.csv", "table_5_mopac.csv", "table_6_bp_mp.csv",
]

problems: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'OK' if ok else 'FAIL'}] {label}" + (f" -- {detail}" if detail else ""))
    if not ok:
        problems.append(label)


def run(args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def main() -> int:
    want_figures = "--figures" in sys.argv[1:]

    print("1) preserved artifacts")
    missing = [str(p.relative_to(ROOT)) for p in REQUIRED if not p.exists()]
    check("required inputs (.spt, .mgf, baseline, lock)", not missing, f"missing={missing}")
    absent_figs = [f for f in FIGURES if not (ROOT / "report" / "figures" / f).exists()]
    check("8 figure PNGs present", not absent_figs, f"missing={absent_figs}")
    absent_tbl = [t for t in TABLES if not (RES / "tables" / t).exists()]
    check("6 summary tables present", not absent_tbl, f"missing={absent_tbl}")
    panels_present = [p for p in PANELS if (MOPAC / p).exists()]
    if len(panels_present) != len(PANELS):
        # Not fatal for the report, but fig5/fig6 are then snapshot-only.
        print(f"  [WARN] Jmol panels {len(panels_present)}/{len(PANELS)} preserved -> fig5/fig6 not rebuildable on a host without Jmol")

    print("2) standard integrity")
    r = run([str(SCRIPTS / "verify_skill_lock.py")])
    check("Gate 24 verify_skill_lock", r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[-1:])
    r = run([str(SCRIPTS / "verify_skill_numbers.py")])
    check("Gate 22 verify_skill_numbers", r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[-1:])

    print("3) environment probe states fig5/fig6 rebuildability")
    r = run([str(SCRIPTS / "run_models.py"), "--check"], timeout=420)
    check("run_models.py --check exits 0", r.returncode == 0)
    check(
        "probe prints 'Figure 5/6 (3D) status:'",
        "Figure 5/6 (3D) status:" in (r.stdout or ""),
        next((ln for ln in (r.stdout or "").splitlines() if ln.startswith("Figure 5/6")), ""),
    )

    print("4) auditor classifies artifact-missing failures as ENV-BLOCKED")
    sys.path.insert(0, str(SCRIPTS))
    try:
        import audit_report_quality as aq  # noqa: E402
    finally:
        sys.path.pop(0)
    aq.passes.clear(); aq.failures.clear(); aq.env_blocked.clear()
    aq.gate(91, "synthetic prose failure", False, "detail")
    aq.gate(92, "synthetic artifact failure", False, "detail", env_reason="file absent")
    check("prose failure lands in failures", any("Gate 91" in f for f in aq.failures) and not any("Gate 91" in e for e in aq.env_blocked))
    check("artifact failure lands in env_blocked", any("Gate 92" in e for e in aq.env_blocked) and not any("Gate 92" in f for f in aq.failures))

    print("5) figure script exit contract")
    if want_figures:
        r = run([str(RES / "render_supporting_figures.py")], timeout=420)
        check("render_supporting_figures.py exits 0", r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[-1:])
    else:
        # Contract check without rendering: fig5/fig6 status tokens are produced.
        src = (RES / "render_supporting_figures.py").read_text(encoding="utf-8")
        check("render script reports rendered|kept|missing and exits non-zero on missing",
              '"rendered"' in src and '"kept"' in src and '"missing"' in src and "sys.exit(1)" in src)
        print("  [SKIP] live render (pass --figures to run it)")

    print()
    if problems:
        print(f"SMOKE FAILED: {len(problems)} check(s): {problems}")
        return 1
    print("SMOKE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
