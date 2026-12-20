# Jmol 16.4.23 (classroom build)

`Jmol.jar` is the 3D renderer used for the panels behind `그림 6` (HOMO/LUMO)
and `그림 8` (CPK). `run_models.py` picks it up from this directory
(`vendor/jmol/Jmol.jar`) before searching outside the repository; `JMOL_JAR`
overrides the location.

| | |
|---|---|
| Jmol version | 16.4.23 (classroom distribution, `Jmol-classroom`) |
| File | `Jmol.jar` (19,599,473 bytes) |
| SHA-256 | `94C8B4B7773D2ACA4F7586B7021D969D1B667F52433B9A0CD53109824D97B1AB` |
| Licence | LGPL-2.1-or-later (see `COPYRIGHT.txt`, `LICENSE.txt`) |
| Source code | http://www.jmol.org (as stated in `COPYRIGHT.txt`) |
| Runtime | Java 8+; the classroom bundle ships its own JRE, which is not vendored here |

`Jmol.jar` is redistributed unmodified under the LGPL. The companion
`JSpecView.jar` from the classroom bundle is not used by any render script and
is not included.

## How it is invoked

```bash
cd results/sumatriptan/raw/mopac
java -jar ../../../../vendor/jmol/Jmol.jar -ions render_all_mo_clean.spt
java -jar ../../../../vendor/jmol/Jmol.jar -ions render_cpk_best.spt
```

Outputs are the seven panel PNGs in that directory
(`hydrazine_homo_clean.png`, `aldehyde_lumo_clean.png`,
`sumatriptan_homo_clean.png`, `sumatriptan_lumo_clean.png`,
`reactant1_cpk_best.png`, `reactant2_cpk_best.png`,
`sumatriptan_cpk_best.png`), which `render_supporting_figures.py` assembles
into `report/figures/fig5_sumatriptan_homo_lumo.png` and
`report/figures/fig6_3d_cpk_accessibility.png`.

The panels are committed, so Jmol is not needed to rebuild those two figures;
it is only needed to re-render the panels from `raw/mopac/*.mgf`.
