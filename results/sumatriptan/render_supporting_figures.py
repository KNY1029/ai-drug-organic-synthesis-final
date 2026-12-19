from pathlib import Path
import json
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results" / "sumatriptan" / "raw"
MOPAC_DIR = RAW / "mopac"
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def autocrop_white(img_path: Path, pad: int = 14, target_aspect: float | None = None) -> np.ndarray:
    """Crop pure-white margins around a rendered 3D molecule so it fills its Word panel."""
    im = Image.open(img_path).convert("RGB")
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


def build_fig3_mopac_energy():
    data = json.loads((RAW / "mopac_summary.json").read_text(encoding="utf-8"))
    keys = ["reactant1_aldehyde", "reactant2_hydrazine", "sumatriptan"]
    labels = ["알데히드\n(1단계 친전자체)", "아릴 히드라진\n(1단계 친핵체)", "수마트립탄\n(최종 생성물)"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.5, 3.35), dpi=300)

    vals = [data[k]["heat_of_formation_kcal_mol"] for k in keys]
    bar_colors = ["#2A7B6F", "#2B4C7E", "#C85A32"]
    bars = ax1.bar(range(len(keys)), vals, color=bar_colors, width=0.54, edgecolor="#1A1A1A", linewidth=0.5)
    ax1.axhline(0, color="#6B7280", lw=0.8)
    ax1.set_xticks(range(len(keys)), labels, fontsize=8.8)
    ax1.set_ylabel("생성열 (kcal/mol)", fontsize=9.5, color="#1A1A1A")
    ax1.set_title("(a) 기체상 단분자 생성열", fontsize=10.5, fontweight="bold", color="#1A1A1A", pad=8)
    ax1.set_ylim(-61, 4)
    ax1.tick_params(axis="y", labelsize=8.8)
    ax1.grid(axis="y", alpha=0.22, color="#9CA3AF")
    for b, v in zip(bars, vals):
        ax1.text(
            b.get_x() + b.get_width() / 2,
            v - 1.6,
            f"{v:.2f}",
            ha="center",
            va="top",
            fontsize=9.0,
            fontweight="bold",
            color="#1A1A1A",
        )
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)

    x = list(range(len(keys)))
    series = [
        ("homo_eV", "HOMO", "#2B4C7E", "o", -0.14),
        ("lumo_eV", "LUMO", "#C85A32", "D", 0.14),
    ]
    for field, label, color, marker, off in series:
        v = [data[q][field] for q in keys]
        xs = [i + off for i in x]
        ax2.scatter(xs, v, s=62, marker=marker, label=label, color=color, zorder=3, edgecolors="white", linewidths=0.6)
        for xi, yi in zip(xs, v):
            dy = -0.82 if field == "homo_eV" else 0.64
            ax2.text(xi, yi + dy, f"{yi:+.3f}" if yi > 0 else f"{yi:.3f}", ha="center", va="center", color=color, fontsize=8.6, fontweight="bold")

    ax2.axhline(0, color="#9CA3AF", lw=0.7, ls=":")
    ax2.set_xlim(-0.52, 2.52)
    ax2.set_xticks(x, labels, fontsize=8.8)
    ax2.set_ylabel("궤도 에너지 (eV)", fontsize=9.5, color="#1A1A1A")
    ax2.set_title("(b) HOMO · LUMO 궤도 에너지", fontsize=10.5, fontweight="bold", color="#1A1A1A", pad=8)
    ax2.set_ylim(-10.7, 2.15)
    ax2.tick_params(axis="y", labelsize=8.8)
    ax2.legend(frameon=True, facecolor="white", edgecolor="#D1D5DB", loc="center right", fontsize=8.8)
    ax2.grid(axis="y", alpha=0.22, color="#9CA3AF")
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)

    fig.tight_layout(pad=1.0, w_pad=1.6)
    fig.savefig(OUT / "fig3_mopac_energy_profile.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_fig5_3d_homo_lumo():
    panels = [
        ("hydrazine_homo_clean.png", "(a) 아릴 히드라진 HOMO (-8.633 eV)"),
        ("aldehyde_lumo_clean.png", "(b) 알데히드 친전자체 LUMO (+0.739 eV)"),
        ("sumatriptan_homo_clean.png", "(c) 수마트립탄 HOMO (-8.610 eV)"),
        ("sumatriptan_lumo_clean.png", "(d) 수마트립탄 LUMO (-0.473 eV)"),
    ]
    if not all((MOPAC_DIR / fn).exists() for fn, _ in panels):
        return False

    fig, axes = plt.subplots(2, 2, figsize=(7.4, 4.9), dpi=300)
    for ax, (fn, title) in zip(axes.flat, panels):
        cropped = autocrop_white(MOPAC_DIR / fn, pad=14, target_aspect=1.48)
        ax.imshow(cropped, interpolation="lanczos")
        ax.set_title(title, fontsize=9.8, fontweight="bold", color="#1A1A1A", pad=5)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#D1D5DB")
            spine.set_linewidth(0.8)

    fig.tight_layout(pad=0.7, h_pad=0.9, w_pad=0.8)
    fig.savefig(OUT / "fig5_sumatriptan_homo_lumo.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return True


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

    fig, ax = plt.subplots(figsize=(7.5, 3.55), dpi=300)
    ypos = list(range(len(rows) - 1, -1, -1))

    for y, (ko, key, col) in zip(ypos, rows):
        item = by[key]
        lo, hi = item["mp_C"], item["bp_C"]
        ax.plot([lo, hi], [y, y], lw=9.5, color=col, solid_capstyle="butt", zorder=2)
        if key == "HCl":
            ax.text(lo - 2.0, y, f"{lo:.1f}", ha="right", va="center", fontsize=8.5, fontweight="bold", color="#374151")
            ax.text(hi + 2.0, y, f"{hi:.1f}", ha="left", va="center", fontsize=8.5, fontweight="bold", color="#374151")
        else:
            ax.text(lo - 2.0, y, f"{lo:.1f}", ha="right", va="center", fontsize=8.5, fontweight="bold", color="#1A1A1A")
            ax.text(hi + 2.0, y, f"{hi:.1f}", ha="left", va="center", fontsize=8.5, fontweight="bold", color="#1A1A1A")

    ax.set_yticks(ypos, [r[0] for r in rows], fontsize=9.5)
    ax.set_xlim(-142, 142)
    ax.set_ylim(-0.6, 4.65)
    ax.tick_params(axis="x", labelsize=8.8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("온도 (°C, 1 atm 기준 순물질 액체 범위: 녹는점 ~ 끓는점)", fontsize=9.3, color="#1A1A1A")
    ax.set_title("주요 용매·시약의 1 atm 액체 온도 범위와 ASKCOS 예측 반응 온도", fontsize=10.5, fontweight="bold", color="#1A1A1A", pad=10)

    temp_lines = [
        (16.49, "#1D4ED8", "--", "ASKCOS 1단계 (16.49 °C)"),
        (41.67, "#C85A32", "--", "ASKCOS 2단계 1위 (41.67 °C)"),
        (56.03, "#7C2D12", ":", "ASKCOS 2단계 ZnCl₂ (56.03 °C)"),
    ]
    handles = []
    for t, c, ls, lbl in temp_lines:
        ax.axvline(t, color=c, ls=ls, lw=1.6, zorder=3)
        handles.append(Line2D([0], [0], color=c, ls=ls, lw=1.8, label=lbl))

    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False, fontsize=8.6)
    ax.grid(axis="x", alpha=0.22, color="#9CA3AF")
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT / "fig4_bp_mp_phase_chart.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_fig6_3d_cpk():
    panels = [
        ("reactant1_cpk_best.png", "(a) 4-(디메틸아미노)부탄알 (-CH=O)"),
        ("reactant2_cpk_best.png", "(b) 아릴 히드라진 친핵체 (-NH₂)"),
        ("sumatriptan_cpk_best.png", "(c) 수마트립탄 (최종 생성물)"),
    ]
    if not all((MOPAC_DIR / fn).exists() for fn, _ in panels):
        return False

    fig, axes = plt.subplots(1, 3, figsize=(7.5, 2.75), dpi=300)
    for ax, (fn, title) in zip(axes, panels):
        cropped = autocrop_white(MOPAC_DIR / fn, pad=12, target_aspect=1.32)
        ax.imshow(cropped, interpolation="lanczos")
        ax.set_title(title, fontsize=9.2, fontweight="bold", color="#1A1A1A", pad=5)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#D1D5DB")
            spine.set_linewidth(0.8)

    fig.tight_layout(pad=0.55, w_pad=0.65)
    fig.savefig(OUT / "fig6_3d_cpk_accessibility.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return True


if __name__ == "__main__":
    build_fig3_mopac_energy()
    ok5 = build_fig5_3d_homo_lumo()
    build_fig4_bp_mp_phase()
    ok6 = build_fig6_3d_cpk()
    print(f"Rendered fig3, fig4, fig5={ok5}, fig6={ok6} into {OUT}")
