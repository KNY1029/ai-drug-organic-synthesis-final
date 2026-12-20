from pathlib import Path
import io
import json
import sys
import numpy as np
from PIL import Image
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results" / "sumatriptan" / "raw"
MOPAC_DIR = RAW / "mopac"
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def autocrop_white(img_path_or_pil, pad: int = 12, target_aspect: float | None = None) -> np.ndarray:
    """Crop pure-white margins around a rendered 2D/3D molecule."""
    im = Image.open(img_path_or_pil).convert("RGB") if isinstance(img_path_or_pil, (str, Path)) else img_path_or_pil.convert("RGB")
    arr = np.asarray(im)
    mask = np.any(arr < 248, axis=2)
    if mask.any():
        ys, xs = np.where(mask)
        y0 = max(0, int(ys.min()) - pad)
        y1 = min(arr.shape[0], int(ys.max()) + pad + 1)
        x0 = max(0, int(xs.min()) - pad)
        x1 = min(arr.shape[1], int(xs.max()) + pad + 1)
        cropped = arr[y0:y1, x0:x1]
    else:
        cropped = arr

    if target_aspect is not None:
        h, w, _ = cropped.shape
        cur_aspect = w / max(h, 1)
        if cur_aspect < target_aspect:
            new_w = int(round(h * target_aspect))
            canvas = np.full((h, new_w, 3), 255, dtype=np.uint8)
            off = (new_w - w) // 2
            canvas[:, off:off + w] = cropped
            cropped = canvas
        elif cur_aspect > target_aspect:
            new_h = int(round(w / target_aspect))
            canvas = np.full((new_h, w, 3), 255, dtype=np.uint8)
            off = (new_h - h) // 2
            canvas[off:off + h, :] = cropped
            cropped = canvas
    return cropped


def draw_rdkit_mol_pil(smiles: str, w: int = 380, h: int = 230, bond_lw: float = 2.2, max_fs: int = 22) -> Image.Image:
    mol = Chem.MolFromSmiles(smiles)
    AllChem.Compute2DCoords(mol)
    drawer = rdMolDraw2D.MolDraw2DCairo(w, h)
    opts = drawer.drawOptions()
    opts.bondLineWidth = bond_lw
    opts.padding = 0.08
    opts.minFontSize = 13
    opts.maxFontSize = max_fs
    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    return Image.open(io.BytesIO(drawer.GetDrawingText())).convert("RGB")


def build_fig0_all_routes_2x3():
    """Compact 2x3 (3 routes per row) comparison of AiZynthFinder solved routes."""
    routes = json.loads((RAW / "aizynth_all_solved_routes.json").read_text(encoding="utf-8"))

    fig, axes = plt.subplots(2, 3, figsize=(7.6, 4.15), dpi=300, facecolor="white")
    fig.suptitle("AiZynthFinder 해결 경로 후보 비교 (ZINC 출발물질 구성 및 단계 수)", fontsize=10.2, fontweight="bold", color="#1A1A1A", y=0.98)

    for idx in range(5):
        ax = axes.flat[idx]
        r = routes[idx]
        rnum = r["route_num"]
        steps = r["steps"]
        score = r["score"]
        leaves = r["leaves"]
        is_sel = (rnum == 2)

        # Stack leaf molecules compactly onto one panel canvas
        leaf_crops = [autocrop_white(draw_rdkit_mol_pil(smi, w=340, h=170, bond_lw=2.1, max_fs=20), pad=8) for smi in leaves]
        if len(leaf_crops) == 2:
            max_w = max(a.shape[1] for a in leaf_crops)
            padded = []
            for a in leaf_crops:
                row_c = np.full((a.shape[0], max_w, 3), 255, dtype=np.uint8)
                off = (max_w - a.shape[1]) // 2
                row_c[:, off:off + a.shape[1]] = a
                padded.append(row_c)
            gap = np.full((18, max_w, 3), 255, dtype=np.uint8)
            comp = np.vstack([padded[0], gap, padded[1]])
        else:
            # Top row: 2 small precursors side by side; Bottom row: largest precursor
            by_w = sorted(leaf_crops, key=lambda a: a.shape[1])
            top_h = max(by_w[0].shape[0], by_w[1].shape[0])
            t0 = np.full((top_h, by_w[0].shape[1], 3), 255, dtype=np.uint8)
            t1 = np.full((top_h, by_w[1].shape[1], 3), 255, dtype=np.uint8)
            t0[(top_h - by_w[0].shape[0]) // 2:(top_h - by_w[0].shape[0]) // 2 + by_w[0].shape[0], :] = by_w[0]
            t1[(top_h - by_w[1].shape[0]) // 2:(top_h - by_w[1].shape[0]) // 2 + by_w[1].shape[0], :] = by_w[1]
            top_row = np.hstack([t0, np.full((top_h, 22, 3), 255, dtype=np.uint8), t1])
            bot_row = by_w[2]
            max_w = max(top_row.shape[1], bot_row.shape[1])
            tr_pad = np.full((top_row.shape[0], max_w, 3), 255, dtype=np.uint8)
            br_pad = np.full((bot_row.shape[0], max_w, 3), 255, dtype=np.uint8)
            tr_pad[:, (max_w - top_row.shape[1]) // 2:(max_w - top_row.shape[1]) // 2 + top_row.shape[1]] = top_row
            br_pad[:, (max_w - bot_row.shape[1]) // 2:(max_w - bot_row.shape[1]) // 2 + bot_row.shape[1]] = bot_row
            comp = np.vstack([tr_pad, np.full((16, max_w, 3), 255, dtype=np.uint8), br_pad])

        panel_img = autocrop_white(Image.fromarray(comp), pad=16, target_aspect=1.48)
        ax.imshow(panel_img, interpolation="lanczos")
        title_txt = f"Route #{rnum} ({steps}단계, {score:.4f})" + (" [채택]" if is_sel else "")
        ax.set_title(title_txt, fontsize=8.6, fontweight="bold" if is_sel else "normal",
                     color="#C85A32" if is_sel else "#1A1A1A", pad=4)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#D97706" if is_sel else "#D1D5DB")
            sp.set_linewidth(2.1 if is_sel else 0.8)

    # 6th slot: concise selection rationale card
    ax_info = axes.flat[5]
    ax_info.set_xlim(0, 1)
    ax_info.set_ylim(0, 1)
    ax_info.axis("off")
    box = FancyBboxPatch((0.03, 0.04), 0.94, 0.90, boxstyle="round,pad=0.04,rounding_size=0.05",
                         facecolor="#FFFBEB", edgecolor="#D97706", linewidth=1.4)
    ax_info.add_patch(box)
    ax_info.text(0.50, 0.82, "경로 채택 기준", ha="center", va="center", fontsize=8.9, fontweight="bold", color="#92400E")
    summary_lines = (
        "• Route #1, #3, #4 (3–4단계):\n"
        "  할로부탄알 + 포름아마이드 추가 알킬화\n"
        "• Route #5 (4단계):\n"
        "  니트로벤젠 환원 · 아세탈 우회\n"
        "• Route #2 (2단계, 주 경로 채택):\n"
        "  ZINC 출발물질 2종에서 히드라존 축합 후\n"
        "  Fischer 인돌 고리화로 최단 완성"
    )
    ax_info.text(0.08, 0.41, summary_lines, ha="left", va="center", fontsize=7.6, color="#1F2937", linespacing=1.32)

    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.03, top=0.87, wspace=0.10, hspace=0.28)
    fig.savefig(OUT / "fig0_sumatriptan_all_routes.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_fig2_conditions_compact():
    """Compact, restrained 2x3 condition structures grid with smaller structures,
    generous internal breathing room, and Brønsted / Lewis acid labels.
    """
    items = [
        ("CCO", "1단계 공통 1위: 에탄올 (CCO)\nASKCOS 16.49 °C · Parrot 1위", "#1A1A1A"),
        ("Cl", "1단계 산 촉매: 염산 (HCl)\nParrot 1위 · ASKCOS 3위 (15.70 °C)", "#1A1A1A"),
        ("CC#N", "2단계 ASKCOS 1위: 아세토니트릴\n41.67 °C (필수 산 촉매 누락)", "#B91C1C"),
        ("O=CO", "2단계 Parrot 1위: 포름산 (HCOOH)\nBrønsted 산 겸 용매", "#1D4ED8"),
        ("CC(=O)O", "2단계 Parrot 2위: 아세트산 (AcOH)\nBrønsted 산 겸 용매", "#1D4ED8"),
        ("Cl[Zn]Cl", "2단계 ASKCOS 3위: 염화아연 (ZnCl₂)\nLewis 산 촉매 (56.03 °C)", "#047857"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(6.8, 2.85), dpi=300, facecolor="white")
    for ax, (smi, title, col) in zip(axes.flat, items):
        # Use restrained font and generous padding so small molecules look neat & compact!
        pil_im = draw_rdkit_mol_pil(smi, w=250, h=120, bond_lw=1.55, max_fs=13)
        cropped = autocrop_white(pil_im, pad=44, target_aspect=2.15)
        ax.imshow(cropped, interpolation="lanczos")
        ax.set_title(title, fontsize=7.5, fontweight="bold", color=col, pad=4.0, linespacing=1.22)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#E5E7EB")
            sp.set_linewidth(0.75)

    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.03, top=0.86, wspace=0.12, hspace=0.42)
    fig.savefig(OUT / "fig2_conditions_structures.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_fig3_mopac_energy():
    data = json.loads((RAW / "mopac_summary.json").read_text(encoding="utf-8"))
    keys = ["reactant1_aldehyde", "reactant2_hydrazine", "sumatriptan"]
    labels = ["4-(dimethylamino)\nbutanal", "aryl hydrazine\n친핵체", "수마트립탄\n(생성물)"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.15), dpi=300)

    vals = [data[k]["heat_of_formation_kcal_mol"] for k in keys]
    bar_colors = ["#2A7B6F", "#2B4C7E", "#C85A32"]
    bars = ax1.bar(range(len(keys)), vals, color=bar_colors, width=0.52, edgecolor="#1A1A1A", linewidth=0.5)
    ax1.axhline(0, color="#6B7280", lw=0.8)
    ax1.set_xticks(range(len(keys)), labels, fontsize=8.4)
    ax1.set_ylabel("생성열 (kcal/mol)", fontsize=9.2, color="#1A1A1A")
    ax1.set_title("(a) 기체상 단분자 생성열", fontsize=10.0, fontweight="bold", color="#1A1A1A", pad=7)
    ax1.set_ylim(-61, 4)
    ax1.tick_params(axis="y", labelsize=8.5)
    ax1.grid(axis="y", alpha=0.22, color="#9CA3AF")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v - 1.6, f"{v:.2f}",
                 ha="center", va="top", fontsize=8.7, fontweight="bold", color="#1A1A1A")
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)

    # Vertically aligned HOMO and LUMO (offset = 0) with subtle dashed gap connector!
    x = list(range(len(keys)))
    homos = [data[q]["homo_eV"] for q in keys]
    lumos = [data[q]["lumo_eV"] for q in keys]
    for xi, yh, yl in zip(x, homos, lumos):
        ax2.plot([xi, xi], [yh, yl], color="#D1D5DB", lw=1.1, ls="--", zorder=1)

    ax2.scatter(x, homos, s=58, marker="o", label="HOMO", color="#2B4C7E", zorder=3, edgecolors="white", linewidths=0.6)
    ax2.scatter(x, lumos, s=58, marker="D", label="LUMO", color="#C85A32", zorder=3, edgecolors="white", linewidths=0.6)
    for xi, yh, yl in zip(x, homos, lumos):
        ax2.text(xi, yh - 0.80, f"{yh:.3f}", ha="center", va="center", color="#2B4C7E", fontsize=8.5, fontweight="bold")
        ax2.text(xi, yl + 0.65, f"{yl:+.3f}" if yl > 0 else f"{yl:.3f}", ha="center", va="center", color="#C85A32", fontsize=8.5, fontweight="bold")

    ax2.axhline(0, color="#9CA3AF", lw=0.7, ls=":")
    ax2.set_xlim(-0.52, 2.52)
    ax2.set_xticks(x, labels, fontsize=8.4)
    ax2.set_ylabel("궤도 에너지 (eV)", fontsize=9.2, color="#1A1A1A")
    ax2.set_title("(b) HOMO · LUMO 궤도 에너지", fontsize=10.0, fontweight="bold", color="#1A1A1A", pad=7)
    ax2.set_ylim(-10.7, 2.15)
    ax2.tick_params(axis="y", labelsize=8.5)
    ax2.legend(frameon=True, facecolor="white", edgecolor="#D1D5DB", loc="center right", fontsize=8.5)
    ax2.grid(axis="y", alpha=0.22, color="#9CA3AF")
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)

    fig.tight_layout(pad=0.9, w_pad=1.5)
    fig.savefig(OUT / "fig3_mopac_energy_profile.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _panel_status(panels, target):
    """Report which Jmol panels are missing and whether a composite can be kept.

    The panels are Jmol output, so a host without Jmol cannot rebuild them. The
    composite PNG that was already assembled from them is still valid, and the
    honest thing to do is keep it and say so -- not to fail silently and not to
    pretend it was re-rendered. Returns 'rendered' (caller proceeds), 'kept'
    (composite preserved) or 'missing' (nothing to fall back to).
    """
    absent = [fn for fn, _ in panels if not (MOPAC_DIR / fn).exists()]
    if not absent:
        return "render"
    if target.exists():
        print(f"[fig] {target.name}: KEPT (cached composite; Jmol panels absent: {', '.join(absent)})")
        return "kept"
    print(f"[fig] {target.name}: MISSING (Jmol panels absent: {', '.join(absent)}; no cached composite)")
    return "missing"


def build_fig5_3d_homo_lumo_1x4():
    """Compact 1x4 single-row 3D HOMO/LUMO comparison."""
    panels = [
        ("hydrazine_homo_clean.png", "(a) aryl hydrazine\nHOMO (-8.633 eV)"),
        ("aldehyde_lumo_clean.png", "(b) aldehyde\nLUMO (+0.739 eV)"),
        ("sumatriptan_homo_clean.png", "(c) 수마트립탄\nHOMO (-8.610 eV)"),
        ("sumatriptan_lumo_clean.png", "(d) 수마트립탄\nLUMO (-0.473 eV)"),
    ]
    status = _panel_status(panels, OUT / "fig5_sumatriptan_homo_lumo.png")
    if status != "render":
        return status

    fig, axes = plt.subplots(1, 4, figsize=(7.6, 2.25), dpi=300, facecolor="white")
    for ax, (fn, title) in zip(axes, panels):
        cropped = autocrop_white(MOPAC_DIR / fn, pad=10, target_aspect=1.28)
        ax.imshow(cropped, interpolation="lanczos")
        ax.set_title(title, fontsize=8.1, fontweight="bold", color="#1A1A1A", pad=4, linespacing=1.2)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#D1D5DB")
            spine.set_linewidth(0.75)

    fig.tight_layout(pad=0.45, w_pad=0.45)
    fig.savefig(OUT / "fig5_sumatriptan_homo_lumo.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return "rendered"


def build_fig4_bp_mp_phase():
    props = json.loads((RAW / "bp_mp_state_analysis.json").read_text(encoding="utf-8"))
    by = {x["name"].split(" (")[0]: x for x in props}
    rows = [
        ("에탄올", "Ethanol", "#2B4C7E"),
        ("아세토니트릴", "Acetonitrile", "#2A7B6F"),
        ("포름산", "Formic acid", "#7D5A82"),
        ("아세트산", "Acetic acid", "#C99738"),
        ("무수 염화수소", "HCl", "#6B7280"),
    ]

    fig, ax = plt.subplots(figsize=(7.4, 3.35), dpi=300)
    ypos = list(range(len(rows) - 1, -1, -1))

    for y, (ko, key, col) in zip(ypos, rows):
        item = by[key]
        lo, hi = item["mp_C"], item["bp_C"]
        ax.plot([lo, hi], [y, y], lw=9.0, color=col, solid_capstyle="butt", zorder=2)
        txt_col = "#374151" if key == "HCl" else "#1A1A1A"
        ax.text(lo - 2.0, y, f"{lo:.1f}", ha="right", va="center", fontsize=8.4, fontweight="bold", color=txt_col)
        ax.text(hi + 2.0, y, f"{hi:.1f}", ha="left", va="center", fontsize=8.4, fontweight="bold", color=txt_col)

    ax.set_yticks(ypos, [r[0] for r in rows], fontsize=9.2)
    ax.set_xlim(-142, 142)
    ax.set_ylim(-0.6, 4.65)
    ax.tick_params(axis="x", labelsize=8.6)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("온도 (°C, 1 atm 기준 순물질 액체 범위: 녹는점 ~ 끓는점)", fontsize=9.0, color="#1A1A1A")
    ax.set_title("주요 용매·시약의 1 atm 액체 온도 범위와 ASKCOS 예측 반응 온도", fontsize=10.2, fontweight="bold", color="#1A1A1A", pad=9)

    temp_lines = [
        (16.49, "#1D4ED8", "--", "ASKCOS 1단계 (16.49 °C)"),
        (41.67, "#C85A32", "--", "ASKCOS 2단계 1위 (41.67 °C)"),
        (56.03, "#7C2D12", ":", "ASKCOS 2단계 ZnCl₂ (56.03 °C)"),
    ]
    handles = []
    for t, c, ls, lbl in temp_lines:
        ax.axvline(t, color=c, ls=ls, lw=1.6, zorder=3)
        handles.append(Line2D([0], [0], color=c, ls=ls, lw=1.8, label=lbl))

    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=3, frameon=False, fontsize=8.4)
    ax.grid(axis="x", alpha=0.22, color="#9CA3AF")
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT / "fig4_bp_mp_phase_chart.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_fig6_3d_cpk():
    panels = [
        ("reactant1_cpk_best.png", "(a) 4-(dimethylamino)butanal"),
        ("reactant2_cpk_best.png", "(b) aryl hydrazine 친핵체"),
        ("sumatriptan_cpk_best.png", "(c) 수마트립탄 (생성물)"),
    ]
    status = _panel_status(panels, OUT / "fig6_3d_cpk_accessibility.png")
    if status != "render":
        return status

    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.55), dpi=300)
    for ax, (fn, title) in zip(axes, panels):
        cropped = autocrop_white(MOPAC_DIR / fn, pad=12, target_aspect=1.32)
        ax.imshow(cropped, interpolation="lanczos")
        ax.set_title(title, fontsize=8.8, fontweight="bold", color="#1A1A1A", pad=4)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#D1D5DB")
            spine.set_linewidth(0.8)

    fig.tight_layout(pad=0.5, w_pad=0.6)
    fig.savefig(OUT / "fig6_3d_cpk_accessibility.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return "rendered"


if __name__ == "__main__":
    build_fig0_all_routes_2x3()
    build_fig2_conditions_compact()
    build_fig3_mopac_energy()
    status5 = build_fig5_3d_homo_lumo_1x4()
    build_fig4_bp_mp_phase()
    status6 = build_fig6_3d_cpk()
    print(
        f"Rendered fig0, fig2, fig3, fig4 into {OUT}; "
        f"fig5={status5}, fig6={status6} (rendered | kept | missing)"
    )
    # A composite that is neither re-rendered nor kept means report/figures is
    # now short of a required figure. Say it with an exit code so the caller's
    # subprocess check fails instead of logging a false success.
    if "missing" in (status5, status6):
        sys.exit(1)
