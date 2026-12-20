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

    # The atom indices and coordinates this used to unpack only ever fed the
    # electron-pushing arrows, which this figure no longer draws.
    img_s1_l = place_step1_reactants()[0]

    inter_smi = "CNS(=O)(=O)Cc1ccc(NN=CCCCN(C)C)cc1"
    m_tmp = Chem.MolFromSmiles(inter_smi)
    cn = list(m_tmp.GetSubstructMatch(Chem.MolFromSmarts("[N]=[CH]")))
    cnb = [m_tmp.GetBondBetweenAtoms(cn[0], cn[1]).GetIdx()] if len(cn) == 2 else []
    _, img_s1_r, _ = render_mol_tight(inter_smi, highlight_atoms=cn, highlight_bonds=cnb)

    m3, img_s2_l, c_s2 = render_mol_tight(inter_smi, w=720, h=420)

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

    # No electron-pushing arrows here. This figure is the route: molecules,
    # conditions and the bonds that end up new. Pushing electrons needs the
    # structure the mechanism actually passes through, and for step 2 that is
    # the ene-hydrazine tautomer, not the hydrazone drawn here -- the old
    # arrow started on a saturated beta carbon that has no pi electrons to
    # give, and two arrows cannot carry a six-electron pericyclic step.
    # Figure 3 draws the right tautomer, with all three arrows, for both steps.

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
