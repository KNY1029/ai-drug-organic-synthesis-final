# Preserved artifacts and why each one matters

The report is reproducible from `results/sumatriptan/` plus the writing standard
in `skill/synthesis-report/`. That only holds if the artifacts a later step
consumes are still in the repository. Three were not, or were deleted on
purpose, after earlier runs. This file lists what must stay and what regenerates
what.

## Never delete or overwrite

| Path | Produced by | Consumed by |
|---|---|---|
| `results/sumatriptan/raw/*.json`, `*.csv`, `*.md`, `*.txt` | the 6 core models, ASKCOS, Parrot, Yield-BERT, DRFP | `build_analysis.py`, `verify_evidence.py`, `check_numbers.py` |
| `results/sumatriptan/raw/mopac/*.out`, `*.arc`, `*.mgf`, `*.mop`, `*.spt` | MOPAC PM7 and the Jmol render scripts | `verify_evidence.py` (dipoles), fig5/fig6 panels |
| `results/sumatriptan/raw/mopac/*_clean.png`, `*_cpk_best.png` (7 panels) | `java -jar Jmol.jar -ions render_all_mo_clean.spt` / `render_cpk_best.spt` | `render_supporting_figures.py` -> fig5, fig6 |
| `results/sumatriptan/tables/table_*.csv`, `summary.json` | `build_analysis.py` | `verify_evidence.py`, report tables |
| `report/figures/*.png` (8 files) | figure scripts | `report/report.md` image links |
| `report/report.baseline.json` | `verify_skill_numbers.py --freeze` | `verify_skill_numbers.py` (the `ref.` values) |
| `skill/synthesis-report/skill.lock` | `verify_skill_lock.py --relock` | Gate 24 |
| `vendor/jmol/Jmol.jar` (+ `LICENSE.txt`, `COPYRIGHT.txt`) | Jmol 16.4.23 classroom build, LGPL-2.1-or-later | `run_models.py --rerun` re-rendering the 7 panels from `.mgf` |

The 7 Jmol panels used to be deleted at the end of `run_models.py`. They are
kept now: without them fig5 and fig6 cannot be reassembled on a host that has
no Jmol, and `run_models.py --check` can no longer tell whether the figures are
rebuildable. They are Jmol output rendered from the preserved `.mgf` files with
the preserved `.spt` scripts, not hand-made images.

## Regenerating

```bash
python skill/synthesis-report/scripts/run_models.py --check          # reports Figure 5/6 (3D) status
python skill/synthesis-report/scripts/build_analysis.py              # summary.json + 6 CSVs
python results/sumatriptan/render_supporting_figures.py              # fig0, fig2, fig3, fig4 (+ fig5/fig6 from panels)
python skill/synthesis-report/scripts/make_sumatriptan_route_fig.py
python skill/synthesis-report/scripts/make_sumatriptan_mechanism_fig.py
python skill/synthesis-report/scripts/md_to_docx_shared.py report/report.md report/report.docx
python skill/synthesis-report/scripts/audit_report_quality.py
```

If Jmol is available, the panels themselves are rebuilt first:

```bash
cd results/sumatriptan/raw/mopac
java -jar ../../../../vendor/jmol/Jmol.jar -ions render_all_mo_clean.spt
java -jar ../../../../vendor/jmol/Jmol.jar -ions render_cpk_best.spt
```

`render_supporting_figures.py` reports `fig5=rendered|kept|missing` and exits
non-zero only when a composite is neither rebuilt nor kept. `kept` means the
cached composite was preserved because the panels were absent; that is a
limitation to state in the report, not a silent success.

## Gate states

`audit_report_quality.py` prints `PASS`, `FAIL` or `ENV-BLOCKED`. `ENV-BLOCKED`
means a gate needed an artifact that this host did not produce (Gate 14 with a
figure file absent). It is still a failing state and still exits non-zero; it
is reported apart from `FAIL` so a missing tool is not mistaken for bad prose.

## Changing the standard

`SKILL.md` is hashed into `skill.lock`. Change it only on purpose, then run
`verify_skill_lock.py --relock` and commit the standard, the lock and any
baseline JSON together. Widening a budget or rewriting `ref.` to match a
report you just wrote is not a change to the standard.
