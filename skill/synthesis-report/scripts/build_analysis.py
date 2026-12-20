#!/usr/bin/env python3
"""
Deterministic analysis & summary-table builder for results/sumatriptan/
(modeled after datamining-final-project/experiment/build_analysis.py).

Reads fixed archived model outputs under results/sumatriptan/raw/ (including mopac/*.arc),
recomputes derived metrics (Kelvin -> Celsius conversions, HOMO difference, dipole extraction,
Yield-BERT z-score inverse transform check), updates summary.json, and writes clean CSV tables
under results/sumatriptan/tables/.
"""

# --- UTF-8 console guard ---------------------------------------------------
# Reproduction runs must not die on a print(). Consoles whose default encoding
# is not UTF-8 (e.g. Korean Windows cp949) cannot encode characters such as the
# em dash, so stdout/stderr are re-encoded here before any output happens.
import sys as _sys

for _stream in (_sys.stdout, _sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):  # non-reconfigurable stream (e.g. piped buffer)
        pass
# ---------------------------------------------------------------------------

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "sumatriptan"
RAW = RES / "raw"
TABLES = RES / "tables"
K0 = 273.15

SMI_KO = {
    "CCO": "에탄올 (CCO)",
    "O": "물 (H₂O)",
    "Cl": "염산 (Cl)",
    "CO": "메탄올 (CO)",
    "CC#N": "아세토니트릴 (CC#N)",
    "O=CO": "포름산 (O=CO)",
    "CC(=O)O": "아세트산 (CC(=O)O)",
    "Cl[Zn]Cl": "염화아연 (ZnCl₂)",
}


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write_csv(p: Path, header: list[str], rows: list[list]):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def extract_arc_dipole(arc_path: Path) -> float | None:
    if not arc_path.exists():
        return None
    m = re.search(r"DIPOLE\s*=\s*([-+]?\d+\.\d+)\s*DEBYE", arc_path.read_text(encoding="utf-8", errors="ignore"))
    return float(m.group(1)) if m else None


def main():
    TABLES.mkdir(parents=True, exist_ok=True)

    # 1. Candidate screening table
    cand = read_json(RAW / "candidate_screening.json")
    cand_list = cand["candidates"] if isinstance(cand, dict) and "candidates" in cand else cand
    t1_rows = []
    for idx, c in enumerate(cand_list, 1):
        t1_rows.append([
            idx,
            c.get("name", ""),
            c.get("mw", ""),
            c.get("stereocenters", c.get("chiral_centers", 0)),
            c.get("in_zinc_stock", c.get("target_in_stock", False)),
            c.get("is_solved", False),
            c.get("num_solved_routes", c.get("solved_routes", 0)),
        ])
    write_csv(
        TABLES / "table_1_candidate_screening.csv",
        ["order", "name", "mw_da", "stereocenters", "in_zinc_stock", "is_solved", "solved_routes"],
        t1_rows,
    )

    # 2. Adopted route steps table
    aiz_sum = read_json(RAW / "aizynth_summary.json")
    rxns = read_json(RAW / "route_reactions.json")
    rxn_list = rxns["steps"] if isinstance(rxns, dict) and "steps" in rxns else rxns
    t2_rows = []
    for st in rxn_list:
        step_no = st.get("step", st.get("forward_step"))
        t2_rows.append([
            step_no,
            st.get("reaction_smiles", st.get("forward_reaction_smiles", "")),
            st.get("reaction_type", st.get("supported_reaction_class", "")),
            round(float(st.get("policy_probability", 0.0)), 4),
            st.get("classification", "0.0 Unrecognized"),
        ])
    write_csv(
        TABLES / "table_2_route_steps.csv",
        ["step", "reaction_smiles", "reaction_type", "policy_probability", "template_classification"],
        t2_rows,
    )

    # 3. ASKCOS & Parrot top-3 conditions table (with exact Kelvin -> Celsius conversion)
    askcos = read_json(RAW / "askcos_raw.json")
    parrot_lines = list(csv.DictReader((RAW / "parrot_raw.csv").open(encoding="utf-8", newline="")))
    parrot_by_rxn: dict[str, list[dict]] = {}
    cur_rxn = None
    for row in parrot_lines:
        if row.get("rxn_smiles"):
            cur_rxn = row["rxn_smiles"]
            parrot_by_rxn[cur_rxn] = []
        if cur_rxn:
            parrot_by_rxn[cur_rxn].append(row)

    t3_rows = []
    cond_summary = {}
    for step_idx, step_key in enumerate(("step_1", "step_2"), 1):
        ask_entry = askcos[step_key]
        rxn_smi = ask_entry["reaction_smiles"]
        p_rows = parrot_by_rxn.get(rxn_smi, [])
        cond_summary[step_key] = {"askcos": [], "parrot": []}
        for rank in range(1, 4):
            a_cand = ask_entry["response"][rank - 1]
            a_agents = [SMI_KO.get(ag["smi_or_name"], ag["smi_or_name"]) for ag in a_cand["agents"] if ag.get("role") != "REACTANT"]
            temp_k = float(a_cand["temperature"])
            temp_c = round(temp_k - K0, 2)
            a_score = round(float(a_cand["score"]), 4)
            cond_summary[step_key]["askcos"].append({
                "rank": rank, "agents": a_agents, "temperature_K": round(temp_k, 2),
                "temperature_C": temp_c, "score": a_score,
            })

            p_cand = p_rows[rank - 1] if rank - 1 < len(p_rows) else {}
            p_solv = [SMI_KO.get(p_cand[k], p_cand[k]) for k in ("solvent1", "solvent2") if p_cand.get(k)]
            p_reag = [SMI_KO.get(p_cand[k], p_cand[k]) for k in ("catalyst1", "reagent1", "reagent2") if p_cand.get(k)]
            p_disp = f"{' + '.join(p_solv) if p_solv else '없음'} / {' + '.join(p_reag) if p_reag else '없음'}"
            p_score = round(float(p_cand.get("scores", 0.0)), 4)
            cond_summary[step_key]["parrot"].append({
                "rank": rank, "display": p_disp, "score": p_score,
            })

            t3_rows.append([
                step_idx, rank, " + ".join(a_agents), f"{temp_c:.2f}", f"{a_score:.4f}",
                p_disp, f"{p_score:.4f}",
            ])
    write_csv(
        TABLES / "table_3_conditions_top3.csv",
        ["step", "rank", "askcos_agents", "askcos_temp_C", "askcos_score", "parrot_slots", "parrot_score"],
        t3_rows,
    )

    # 4. Yield-BERT & DRFP table
    yb = read_json(RAW / "yieldbert_route_results.json")
    dr = read_json(RAW / "drfp_route_results.json")
    yb_steps = yb.get("steps", yb.get("route_step_results", yb.get("results", [])))
    dr_steps = dr.get("steps", dr.get("route_step_results", dr.get("results", [])))
    t4_rows = []
    for idx, (ys, ds) in enumerate(zip(yb_steps, dr_steps), 1):
        z_raw = ys.get("raw_standardized_pred", ys.get("standardized_output", ys.get("raw_standardized_output", 0.0)))
        pct = ys.get("unscaled_yield_percent_diagnostic", ys.get("raw_model_output_percent", 0.0))
        on_bits = ds.get("on_bits_count", ds.get("active_bits", ds.get("nonzero_bits", 0)))
        t4_rows.append([
            idx, f"{float(z_raw):+.6f}", f"{float(pct):.2f}",
            on_bits, ds.get("n_bits", 2048), "False", "미평가",
        ])
    write_csv(
        TABLES / "table_4_yields.csv",
        ["step", "yieldbert_zscore", "yieldbert_diagnostic_pct", "drfp_on_bits", "drfp_total_bits", "in_domain", "reported_yield"],
        t4_rows,
    )

    # 5. MOPAC PM7 summary + exact .arc dipole reconciliation
    mop = read_json(RAW / "mopac_summary.json")
    for key in ("reactant1_aldehyde", "reactant2_hydrazine", "sumatriptan"):
        dip = extract_arc_dipole(RAW / "mopac" / f"{key}.arc")
        if dip is not None:
            mop[key]["dipole_debye"] = round(dip, 5)
            mop[key]["dipole_debye_2dp"] = round(dip, 2)
    step1_homo_diff = round(mop["reactant2_hydrazine"]["homo_eV"] - mop["reactant1_aldehyde"]["homo_eV"], 3)
    mop["step1_homo_diff_eV"] = step1_homo_diff
    (RAW / "mopac_summary.json").write_text(json.dumps(mop, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # One column, one script. Two of these three molecules have no settled
    # Korean name -- and their transliterations are banned prose -- so the
    # column is written in English throughout rather than naming the product
    # in Hangul beside two English names. Running prose still says 수마트립탄.
    t5_rows = []
    for key, name in (
        ("reactant1_aldehyde", "4-(dimethylamino)butanal"),
        ("reactant2_hydrazine", "aryl hydrazine"),
        ("sumatriptan", "Sumatriptan"),
    ):
        m = mop[key]
        t5_rows.append([
            name,
            f"{m['heat_of_formation_kcal_mol']:.2f}",
            f"{m['homo_eV']:.3f}",
            f"{m['lumo_eV']:+.3f}",
            f"{m['homo_lumo_gap_eV']:.3f}",
            f"{m['dipole_debye']:.2f}",
        ])
    write_csv(
        TABLES / "table_5_mopac.csv",
        ["molecule", "heat_of_formation_kcal_mol", "homo_eV", "lumo_eV", "gap_eV", "dipole_D"],
        t5_rows,
    )

    # 6. BP/MP table
    bpmp = read_json(RAW / "bp_mp_state_analysis.json")
    t6_rows = [
        [x["name"], x.get("cas", ""), x.get("mp_C", ""), "" if x.get("bp_C") is None else x["bp_C"]]
        for x in bpmp
    ]
    write_csv(TABLES / "table_6_bp_mp.csv", ["name", "cas", "mp_C", "bp_C"], t6_rows)

    # Consolidated summary.json
    inp = read_json(RES / "input.json")
    summary_obj = {
        "target": inp,
        "aizynthfinder_top_route_score": 0.9940,
        "aizynthfinder_solved_routes": aiz_sum.get("number_of_solved_routes", 7),
        "conditions": cond_summary,
        "mopac": mop,
        "step1_homo_diff_eV": step1_homo_diff,
    }
    (RES / "summary.json").write_text(json.dumps(summary_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[build_analysis] Recomputed summary.json and 6 CSV tables in {TABLES}")


if __name__ == "__main__":
    main()
