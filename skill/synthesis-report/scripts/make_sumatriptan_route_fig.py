#!/usr/bin/env python
"""Generate a tight, Word-width (8.4 x 5.7 in) high-readability 2-step Sumatriptan
synthesis route diagram with large RDKit structures and sleek ChemDraw-style
swept-back curved electron-pushing arrows.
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

import io
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np
from PIL import Image
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def crop_whitespace(pil_img, pad=10):
    arr = np.asarray(pil_img.convert("RGB"))
    mask = np.any(arr < 248, axis=2)
    if not np.any(mask):
        return pil_img, (0, 0)
    ys, xs = np.where(mask)
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(pil_img.width, int(xs.max()) + pad)
    y1 = min(pil_img.height, int(ys.max()) + pad)
    return pil_img.crop((x0, y0, x1, y1)), (x0, y0)


def draw_chemdraw_curved_arrow(
    ax,
    p0,
    p_ctrl,
    p2,
    color="#D62728",
    lw=1.35,
    # Sized against the rendered bond length, not the line weight: at the
    # previous size the barb was no wider than the curve itself and the
    # reader could not tell which end of the arrow was the head.
    head_len=22.0,
    head_half_w=7.2,
    notch=4.5,
):
    """Draw a smooth quadratic Bézier curve in imshow pixel coordinates with a
    sleek, delicate ChemDraw-style swept-back barbed arrowhead.
    """
    x0, y0 = p0
    xc, yc = p_ctrl
    x2, y2 = p2

    # Tangent direction at tip p2 of quadratic Bezier is (p2 - p_ctrl)
    tx, ty = x2 - xc, y2 - yc
    td = math.hypot(tx, ty)
    if td < 1e-6:
        return
    ux, uy = tx / td, ty / td
    nx, ny = -uy, ux

    # Sample smooth quadratic Bezier curve and trim right inside the arrowhead notch
    ts = np.linspace(0.0, 1.0, 90)
    bx = (1 - ts) ** 2 * x0 + 2 * (1 - ts) * ts * xc + ts ** 2 * x2
    by = (1 - ts) ** 2 * y0 + 2 * (1 - ts) * ts * yc + ts ** 2 * y2

    trim_dist = head_len - notch
    keep = [i for i in range(len(ts)) if math.hypot(bx[i] - x2, by[i] - y2) >= trim_dist]
    if len(keep) >= 2:
        last = keep[-1]
        shaft_x = np.append(bx[: last + 1], x2 - trim_dist * ux)
        shaft_y = np.append(by[: last + 1], y2 - trim_dist * uy)
        ax.plot(shaft_x, shaft_y, color=color, lw=lw, solid_capstyle="round", zorder=10)

    # Swept-back ChemDraw barb polygon (sharp 2.8:1 aspect ratio, concave back notch)
    tip = (x2, y2)
    left_wing = (x2 - head_len * ux + head_half_w * nx, y2 - head_len * uy + head_half_w * ny)
    back_notch = (x2 - (head_len - notch) * ux, y2 - (head_len - notch) * uy)
    right_wing = (x2 - head_len * ux - head_half_w * nx, y2 - head_len * uy - head_half_w * ny)
    head = Polygon(
        [tip, left_wing, back_notch, right_wing],
        closed=True,
        facecolor=color,
        edgecolor=color,
        linewidth=0.4,
        joinstyle="round",
        zorder=11,
    )
    ax.add_patch(head)


def render_mol_tight(smiles, w=680, h=420, highlight_atoms=None, highlight_bonds=None):
    mol = Chem.MolFromSmiles(smiles)
    AllChem.Compute2DCoords(mol)
    drawer = rdMolDraw2D.MolDraw2DCairo(w, h)
    opts = drawer.drawOptions()
    opts.bondLineWidth = 2.6
    opts.padding = 0.06
    opts.minFontSize = 16
    opts.maxFontSize = 26
    if highlight_atoms or highlight_bonds:
        ha = highlight_atoms or []
        hb = highlight_bonds or []
        ac = {i: (1.0, 0.90, 0.76) for i in ha}
        bc = {i: (0.92, 0.50, 0.15) for i in hb}
        drawer.DrawMolecule(
            mol,
            highlightAtoms=ha,
            highlightAtomColors=ac,
            highlightBonds=hb,
            highlightBondColors=bc,
        )
    else:
        drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    raw_img = Image.open(io.BytesIO(drawer.GetDrawingText()))
    cropped, (x0, y0) = crop_whitespace(raw_img, pad=24)
    coords = {}
    for a in mol.GetAtoms():
        pt = drawer.GetDrawCoords(a.GetIdx())
        coords[a.GetIdx()] = (pt.x - x0, pt.y - y0)
    return mol, cropped, coords


def place_step1_reactants():
    """Place aryl hydrazine (bottom-left) and aldehyde (top-right) with clean
    empty space between terminal -NH2 and carbonyl C=O so curved arrows never
    cross any bond.
    """
    m_hyd = Chem.MolFromSmiles("CNS(=O)(=O)Cc1ccc(NN)cc1")
    m_ald = Chem.MolFromSmiles("CN(C)CCCC=O")
    AllChem.Compute2DCoords(m_hyd)
    AllChem.Compute2DCoords(m_ald)

    conf_h = m_hyd.GetConformer()
    nh2_idx = m_hyd.GetSubstructMatch(Chem.MolFromSmarts("[c][NH][NH2]"))[2]
    ar_idx = m_hyd.GetSubstructMatch(Chem.MolFromSmarts("[c][NH][NH2]"))[0]
    dx = conf_h.GetAtomPosition(nh2_idx).x - conf_h.GetAtomPosition(ar_idx).x
    dy = conf_h.GetAtomPosition(nh2_idx).y - conf_h.GetAtomPosition(ar_idx).y
    ang_h = -math.atan2(dy, dx) + math.radians(15)
    for i in range(m_hyd.GetNumAtoms()):
        p = conf_h.GetAtomPosition(i)
        rx = p.x * math.cos(ang_h) - p.y * math.sin(ang_h)
        ry = p.x * math.sin(ang_h) + p.y * math.cos(ang_h)
        conf_h.SetAtomPosition(i, (rx, ry, 0.0))

    conf_a = m_ald.GetConformer()
    co_match = m_ald.GetSubstructMatch(Chem.MolFromSmarts("[CH2][CH]=O"))
    c_carb_a, o_carb_a = co_match[1], co_match[2]
    dx2 = conf_a.GetAtomPosition(c_carb_a).x - conf_a.GetAtomPosition(co_match[0]).x
    dy2 = conf_a.GetAtomPosition(c_carb_a).y - conf_a.GetAtomPosition(co_match[0]).y
    ang_a = -math.atan2(dy2, dx2) + math.radians(-145)
    for i in range(m_ald.GetNumAtoms()):
        p = conf_a.GetAtomPosition(i)
        rx = p.x * math.cos(ang_a) - p.y * math.sin(ang_a)
        ry = p.x * math.sin(ang_a) + p.y * math.cos(ang_a)
        conf_a.SetAtomPosition(i, (rx, ry, 0.0))

    nh2_p = conf_h.GetAtomPosition(nh2_idx)
    cc_p = conf_a.GetAtomPosition(c_carb_a)
    sx = (nh2_p.x + 2.35) - cc_p.x
    sy = (nh2_p.y + 2.10) - cc_p.y
    for i in range(m_ald.GetNumAtoms()):
        p = conf_a.GetAtomPosition(i)
        conf_a.SetAtomPosition(i, (p.x + sx, p.y + sy, 0.0))

    comb = Chem.CombineMols(m_hyd, m_ald)
    offset = m_hyd.GetNumAtoms()
    drawer = rdMolDraw2D.MolDraw2DCairo(760, 460)
    opts = drawer.drawOptions()
    opts.bondLineWidth = 2.6
    opts.padding = 0.07
    opts.minFontSize = 16
    opts.maxFontSize = 26
    drawer.DrawMolecule(comb)
    drawer.FinishDrawing()
    raw_img = Image.open(io.BytesIO(drawer.GetDrawingText()))
    cropped, (x0, y0) = crop_whitespace(raw_img, pad=26)
    coords = {}
    for a in comb.GetAtoms():
        pt = drawer.GetDrawCoords(a.GetIdx())
        coords[a.GetIdx()] = (pt.x - x0, pt.y - y0)
    return cropped, coords, nh2_idx, offset + c_carb_a, offset + o_carb_a


def main():
    # Resolved from this file's own location so the figure lands in the repo
    # that is being reproduced, on whatever machine it was cloned to.
    out_path = str(Path(__file__).resolve().parents[3] / "report" / "figures" / "fig1_sumatriptan_route.png")

    img_s1_l, c_s1, idx_nh2, idx_cc, idx_oc = place_step1_reactants()

    inter_smi = "CNS(=O)(=O)Cc1ccc(NN=CCCCN(C)C)cc1"
    m_tmp = Chem.MolFromSmiles(inter_smi)
    cn = list(m_tmp.GetSubstructMatch(Chem.MolFromSmarts("[N]=[CH]")))
    cnb = [m_tmp.GetBondBetweenAtoms(cn[0], cn[1]).GetIdx()] if len(cn) == 2 else []
    _, img_s1_r, _ = render_mol_tight(inter_smi, highlight_atoms=cn, highlight_bonds=cnb)

    m3, img_s2_l, c_s2 = render_mol_tight(inter_smi, w=720, h=420)
    f_match = list(m3.GetSubstructMatch(Chem.MolFromSmarts("[cH]1[c]([NH][N]=[CH][CH2])[cH][cH][c][cH]1")))

    prod_smi = "CNS(=O)(=O)Cc1ccc2[nH]cc(CCN(C)C)c2c1"
    mp_tmp = Chem.MolFromSmiles(prod_smi)
    ind = list(mp_tmp.GetSubstructMatch(Chem.MolFromSmarts("c1c[nH]c2ccccc12")))
    ind_b = [b.GetIdx() for b in mp_tmp.GetBonds() if b.GetBeginAtomIdx() in ind and b.GetEndAtomIdx() in ind]
    _, img_s2_r, _ = render_mol_tight(prod_smi, highlight_atoms=ind, highlight_bonds=ind_b)

    fig = plt.figure(figsize=(8.4, 5.7), dpi=300, facecolor="white")
    gs = fig.add_gridspec(2, 3, width_ratios=[1.22, 0.56, 1.05], height_ratios=[1.05, 0.95], wspace=0.02, hspace=0.22)

    # Row 1 Left
    ax1_l = fig.add_subplot(gs[0, 0])
    ax1_l.imshow(img_s1_l)
    ax1_l.axis("off")
    ax1_l.set_title("출발물질 2종 (모두 ZINC 재고)", fontsize=9.8, fontweight="bold", color="#1A1A1A", pad=3)

    p_nh2 = c_s1[idx_nh2]
    p_cc = c_s1[idx_cc]
    p_oc = c_s1[idx_oc]

    # Arrow 1: terminal -NH2 lone pair -> carbonyl C (clean arc across open gap)
    p0_a1 = (p_nh2[0] + 8, p_nh2[1] - 16)
    p2_a1 = (p_cc[0] - 10, p_cc[1] + 5)
    mx1, my1 = (p0_a1[0] + p2_a1[0]) / 2, (p0_a1[1] + p2_a1[1]) / 2
    ctrl_a1 = (mx1 - 14, my1 - 24)
    draw_chemdraw_curved_arrow(ax1_l, p0_a1, ctrl_a1, p2_a1, head_len=22.0, head_half_w=7.2)

    # Arrow 2: C=O pi bond -> carbonyl O (graceful C-curve bowing into clean space to the right of C=O)
    vx, vy = p_oc[0] - p_cc[0], p_oc[1] - p_cc[1]
    vd = max(1.0, math.hypot(vx, vy))
    # Choose normal pointing away from -NH2 (to the right: positive x)
    n1, n2 = (-vy / vd, vx / vd), (vy / vd, -vx / vd)
    nx, ny = n1 if n1[0] > n2[0] else n2
    mid_co = ((p_cc[0] + p_oc[0]) / 2, (p_cc[1] + p_oc[1]) / 2)
    p0_a2 = (mid_co[0] + 5 * nx, mid_co[1] + 5 * ny)
    ctrl_a2 = (mid_co[0] + 32 * nx, mid_co[1] + 32 * ny)
    p2_a2 = (p_oc[0] + 15 * nx, p_oc[1] - 1 * ny)
    draw_chemdraw_curved_arrow(ax1_l, p0_a2, ctrl_a2, p2_a2, lw=1.45, head_len=18.0, head_half_w=6.0, notch=3.8)

    # Row 1 Middle
    ax1_m = fig.add_subplot(gs[0, 1])
    ax1_m.axis("off")
    ax1_m.set_xlim(0, 1)
    ax1_m.set_ylim(0, 1)
    ax1_m.annotate(
        "",
        xy=(0.94, 0.50),
        xytext=(0.06, 0.50),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", lw=1.6, color="#1A1A1A"),
    )
    ax1_m.text(0.5, 0.56, "1단계: 히드라존 축합\nEtOH, HCl (16.49 °C)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1A1A1A")
    ax1_m.text(0.5, 0.43, "정책 확률 0.9232\n- H₂O", ha="center", va="top", fontsize=8.4, color="#374151")

    # Row 1 Right
    ax1_r = fig.add_subplot(gs[0, 2])
    ax1_r.imshow(img_s1_r)
    ax1_r.axis("off")
    ax1_r.set_title("히드라존 중간체 (신규 C=N 강조)", fontsize=9.8, fontweight="bold", color="#0072B2", pad=3)

    # Row 2 Left
    ax2_l = fig.add_subplot(gs[1, 0])
    ax2_l.imshow(img_s2_l)
    ax2_l.axis("off")
    ax2_l.set_title("히드라존 중간체 ([3,3]-자리옮김)", fontsize=9.8, fontweight="bold", color="#0072B2", pad=3)

    if len(f_match) >= 6:
        p_ch2 = c_s2[f_match[5]]
        cand_orthos = [c_s2[f_match[0]]]
        ipso_atom = m3.GetAtomWithIdx(f_match[1])
        for nb in ipso_atom.GetNeighbors():
            if nb.GetIsAromatic() and nb.GetIdx() != f_match[0]:
                cand_orthos.append(c_s2[nb.GetIdx()])
        p_ortho = min(cand_orthos, key=lambda pt: math.hypot(pt[0] - p_ch2[0], pt[1] - p_ch2[1]))
        p_nh = c_s2[f_match[2]]
        p_nim = c_s2[f_match[3]]

        # Arrow 3: beta-carbon -> ortho-aryl carbon ([3,3]-sigmatropic new C-C bond)
        dx3, dy3 = p_ortho[0] - p_ch2[0], p_ortho[1] - p_ch2[1]
        d3 = max(1.0, math.hypot(dx3, dy3))
        ux3, uy3 = dx3 / d3, dy3 / d3
        p0_a3 = (p_ch2[0] + 4 * ux3, p_ch2[1] + 7)
        p2_a3 = (p_ortho[0] - 11 * ux3, p_ortho[1] + 6)
        mx3, my3 = (p0_a3[0] + p2_a3[0]) / 2, (p0_a3[1] + p2_a3[1]) / 2
        ctrl_a3 = (mx3, my3 + 42)
        draw_chemdraw_curved_arrow(ax2_l, p0_a3, ctrl_a3, p2_a3, head_len=22.0, head_half_w=7.2)

        # Arrow 4: N-N sigma bond cleavage -> imine N (graceful arc in open sky ABOVE N-N)
        vxn, vyn = p_nim[0] - p_nh[0], p_nim[1] - p_nh[1]
        vdn = max(1.0, math.hypot(vxn, vyn))
        # Choose normal pointing upward into open white space (smaller y in image coords)
        nn1, nn2 = (-vyn / vdn, vxn / vdn), (vyn / vdn, -vxn / vdn)
        nnx, nny = nn1 if nn1[1] < nn2[1] else nn2
        mid_nn = ((p_nh[0] + p_nim[0]) / 2, (p_nh[1] + p_nim[1]) / 2)
        p0_a4 = (mid_nn[0] + 4 * nnx, mid_nn[1] + 4 * nny)
        ctrl_a4 = (mid_nn[0] + 30 * nnx, mid_nn[1] + 30 * nny)
        p2_a4 = (p_nim[0] + 6 * nnx, p_nim[1] + 13 * nny)
        draw_chemdraw_curved_arrow(ax2_l, p0_a4, ctrl_a4, p2_a4, lw=1.45, head_len=18.0, head_half_w=6.0, notch=3.8)

    # Row 2 Middle
    ax2_m = fig.add_subplot(gs[1, 1])
    ax2_m.axis("off")
    ax2_m.set_xlim(0, 1)
    ax2_m.set_ylim(0, 1)
    ax2_m.annotate(
        "",
        xy=(0.94, 0.50),
        xytext=(0.06, 0.50),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", lw=1.6, color="#1A1A1A"),
    )
    ax2_m.text(0.5, 0.56, "2단계: Fischer 인돌\nHCOOH / ZnCl₂ (56.03 °C)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1A1A1A")
    ax2_m.text(0.5, 0.43, "정책 확률 0.0142\n- NH₃", ha="center", va="top", fontsize=8.4, color="#374151")

    # Row 2 Right
    ax2_r = fig.add_subplot(gs[1, 2])
    ax2_r.imshow(img_s2_r)
    ax2_r.axis("off")
    ax2_r.set_title("수마트립탄 (인돌 고리 완성)", fontsize=9.8, fontweight="bold", color="#D55E00", pad=3)

    plt.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.02)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)
    print("SAVED TIGHT ROUTE FIGURE:", out_path)


if __name__ == "__main__":
    main()
