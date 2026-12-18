#!/usr/bin/env python
"""Generate a publication-quality, ChemDraw-style 2-step Sumatriptan synthesis
pathway with RDKit MolDraw2DCairo (fixed bond length) and red curved
electron-pushing arrows based on exact atom pixel coordinates.
"""
import io
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from PIL import Image
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def render_mol_with_coords(smiles, width=900, height=460, highlight_atoms=None, highlight_bonds=None):
    mol = Chem.MolFromSmiles(smiles)
    AllChem.Compute2DCoords(mol)
    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    opts = drawer.drawOptions()
    opts.bondLineWidth = 2.8
    opts.fixedBondLength = 44
    opts.padding = 0.12
    opts.minFontSize = 16
    opts.maxFontSize = 24
    if highlight_atoms or highlight_bonds:
        ha = highlight_atoms or []
        hb = highlight_bonds or []
        atom_colors = {i: (1.0, 0.90, 0.78) for i in ha}
        bond_colors = {i: (0.95, 0.55, 0.20) for i in hb}
        drawer.DrawMolecule(
            mol,
            highlightAtoms=ha,
            highlightAtomColors=atom_colors,
            highlightBonds=hb,
            highlightBondColors=bond_colors,
        )
    else:
        drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    img = Image.open(io.BytesIO(drawer.GetDrawingText()))
    coords = {}
    for atom in mol.GetAtoms():
        pt = drawer.GetDrawCoords(atom.GetIdx())
        coords[atom.GetIdx()] = (pt.x, pt.y)
    return mol, img, coords


def find_substruct_atoms(mol, smarts):
    patt = Chem.MolFromSmarts(smarts)
    match = mol.GetSubstructMatch(patt)
    return list(match) if match else []


def main():
    out_path = r"C:\Users\DS\NY\ai-drug-organic-synthesis\ai-drug-organic-synthesis-final\report\figures\fig1_sumatriptan_route.png"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    # 1. Step 1 reactants combined so we can draw intermolecular nucleophilic attack arrow
    s1_react_smi = "CNS(=O)(=O)Cc1ccc(NN)cc1.CN(C)CCCC=O"
    m1, img1, c1 = render_mol_with_coords(s1_react_smi, width=1100, height=480)
    # Find terminal hydrazine NH2 (N bonded to N and 2 H's) and aldehyde C=O
    hydrazine_match = find_substruct_atoms(m1, "[c][NH][NH2]")
    aldehyde_match = find_substruct_atoms(m1, "[CH]=O")

    # 2. Intermediate (hydrazone) — highlight newly formed C=N bond
    inter_smi = "CNS(=O)(=O)Cc1ccc(NN=CCCCN(C)C)cc1"
    m_inter_tmp = Chem.MolFromSmiles(inter_smi)
    cn_match = find_substruct_atoms(m_inter_tmp, "[N]=[CH]")
    cn_bonds = []
    if len(cn_match) == 2:
        b = m_inter_tmp.GetBondBetweenAtoms(cn_match[0], cn_match[1])
        if b:
            cn_bonds = [b.GetIdx()]
    m2, img2, c2 = render_mol_with_coords(inter_smi, width=820, height=480, highlight_atoms=cn_match, highlight_bonds=cn_bonds)

    # 3. Step 2 starting material (hydrazone) with intramolecular Fischer indole arrows
    m3, img3, c3 = render_mol_with_coords(inter_smi, width=900, height=480)
    fischer_match = find_substruct_atoms(m3, "c1ccc([NH][N]=[CH][CH2])cc1")
    # In SMARTS c1ccc([NH][N]=[CH][CH2])cc1:
    # idx 3 = ipso C, idx 2 or 4 = ortho C, idx 4.. = [NH], [N], [CH], [CH2]
    # Let's match precisely: [cH]1[c]([NH][N]=[CH][CH2])[cH][cH][cH][cH]1
    f_exact = find_substruct_atoms(m3, "[cH]1[c]([NH][N]=[CH][CH2])[cH][cH][c][cH]1")

    # 4. Product: Sumatriptan — highlight newly formed indole pyrrole ring
    prod_smi = "CNS(=O)(=O)Cc1ccc2[nH]cc(CCN(C)C)c2c1"
    m_prod_tmp = Chem.MolFromSmiles(prod_smi)
    indole_match = find_substruct_atoms(m_prod_tmp, "c1c[nH]c2ccccc12")
    indole_bonds = []
    if indole_match:
        iset = set(indole_match)
        for bond in m_prod_tmp.GetBonds():
            if bond.GetBeginAtomIdx() in iset and bond.GetEndAtomIdx() in iset:
                indole_bonds.append(bond.GetIdx())
    m4, img4, c4 = render_mol_with_coords(prod_smi, width=820, height=480, highlight_atoms=indole_match, highlight_bonds=indole_bonds)

    # Build spacious 2-row wide figure
    fig = plt.figure(figsize=(16, 8.6), dpi=300, facecolor="white")
    gs = fig.add_gridspec(2, 3, width_ratios=[1.35, 0.72, 1.0], height_ratios=[1, 1], wspace=0.04, hspace=0.22)

    # --- ROW 1: Step 1 ---
    ax1_l = fig.add_subplot(gs[0, 0])
    ax1_l.imshow(img1)
    ax1_l.axis("off")
    ax1_l.set_title("출발물질 (ZINC 재고): 아릴 히드라진 + 4-(디메틸아미노)부탄알", fontsize=11, fontweight="bold", color="#1A1A1A", pad=6)

    # Draw red curved electron-pushing arrows on Step 1
    if len(hydrazine_match) == 3 and len(aldehyde_match) == 2:
        n_term = c1[hydrazine_match[2]]
        c_carb = c1[aldehyde_match[0]]
        o_carb = c1[aldehyde_match[1]]
        # Arrow 1: Terminal NH2 lone pair -> Carbonyl C
        arr1 = FancyArrowPatch(
            (n_term[0], n_term[1] - 10), (c_carb[0], c_carb[1] - 10),
            connectionstyle="arc3,rad=-0.28",
            arrowstyle="-|>,head_length=7,head_width=4.5",
            color="#D62728", lw=2.2, zorder=10
        )
        ax1_l.add_patch(arr1)
        # Arrow 2: C=O pi bond -> O
        mid_co = ((c_carb[0] + o_carb[0]) / 2, (c_carb[1] + o_carb[1]) / 2)
        arr2 = FancyArrowPatch(
            mid_co, (o_carb[0] + 8, o_carb[1] - 12),
            connectionstyle="arc3,rad=-0.45",
            arrowstyle="-|>,head_length=6,head_width=3.8",
            color="#D62728", lw=2.0, zorder=10
        )
        ax1_l.add_patch(arr2)
        ax1_l.text(0.5, 0.03, "빨간 화살표: 친핵성 아민(-NH₂)의 카보닐 탄소(C=O) 공격 및 π 전자 이동",
                   transform=ax1_l.transAxes, ha="center", va="bottom", fontsize=9, color="#B22222", fontweight="bold")

    ax1_m = fig.add_subplot(gs[0, 1])
    ax1_m.axis("off")
    ax1_m.set_xlim(0, 1)
    ax1_m.set_ylim(0, 1)
    ax1_m.annotate("", xy=(0.94, 0.50), xytext=(0.06, 0.50),
                   arrowprops=dict(arrowstyle="-|>,head_length=0.8,head_width=0.45", lw=2.4, color="#1A1A1A"))
    ax1_m.text(0.5, 0.68, "1단계: 히드라존 형성", ha="center", va="bottom", fontsize=11, fontweight="bold", color="#1A1A1A")
    ax1_m.text(0.5, 0.56, "EtOH, HCl (Parrot 1위)\n정책 확률: 0.9232", ha="center", va="bottom", fontsize=9.5, color="#333333")
    ax1_m.text(0.5, 0.42, "16.49 °C (ASKCOS 1위)\n- H₂O (탈수 축합)", ha="center", va="top", fontsize=9.5, color="#333333")

    ax1_r = fig.add_subplot(gs[0, 2])
    ax1_r.imshow(img2)
    ax1_r.axis("off")
    ax1_r.set_title("히드라존 중간체 (1단계 생성물, 신규 C=N 강조)", fontsize=11, fontweight="bold", color="#0072B2", pad=6)

    # --- ROW 2: Step 2 ---
    ax2_l = fig.add_subplot(gs[1, 0])
    ax2_l.imshow(img3)
    ax2_l.axis("off")
    ax2_l.set_title("히드라존 중간체 (Fischer 인돌 [3,3]-자리옮김 전구체)", fontsize=11, fontweight="bold", color="#0072B2", pad=6)

    # Draw red curved arrows on Step 2 (beta-C -> ortho-C ring closure, N-N cleavage)
    if len(f_exact) >= 6:
        c_ortho = c3[f_exact[0]]
        n_nh = c3[f_exact[2]]
        n_im = c3[f_exact[3]]
        c_ch2 = c3[f_exact[5]]
        # Arrow 1: beta-CH2 (enehydrazine) -> ortho aryl C (new C-C bond)
        arr3 = FancyArrowPatch(
            c_ch2, c_ortho,
            connectionstyle="arc3,rad=0.35",
            arrowstyle="-|>,head_length=7,head_width=4.5",
            color="#D62728", lw=2.2, zorder=10
        )
        ax2_l.add_patch(arr3)
        # Arrow 2: N-N bond cleavage indicator
        mid_nn = ((n_nh[0] + n_im[0]) / 2, (n_nh[1] + n_im[1]) / 2)
        arr4 = FancyArrowPatch(
            mid_nn, (n_im[0], n_im[1] - 18),
            connectionstyle="arc3,rad=-0.45",
            arrowstyle="-|>,head_length=6,head_width=3.8",
            color="#D62728", lw=2.0, zorder=10
        )
        ax2_l.add_patch(arr4)
        ax2_l.text(0.5, 0.03, "빨간 화살표: [3,3]-시그마트로피 자리옮김 (신규 C–C 형성 및 N–N 결합 절단)",
                   transform=ax2_l.transAxes, ha="center", va="bottom", fontsize=9, color="#B22222", fontweight="bold")

    ax2_m = fig.add_subplot(gs[1, 1])
    ax2_m.axis("off")
    ax2_m.set_xlim(0, 1)
    ax2_m.set_ylim(0, 1)
    ax2_m.annotate("", xy=(0.94, 0.50), xytext=(0.06, 0.50),
                   arrowprops=dict(arrowstyle="-|>,head_length=0.8,head_width=0.45", lw=2.4, color="#1A1A1A"))
    ax2_m.text(0.5, 0.68, "2단계: Fischer 인돌 합성", ha="center", va="bottom", fontsize=11, fontweight="bold", color="#1A1A1A")
    ax2_m.text(0.5, 0.56, "HCOOH / AcOH (Parrot 1·2위)\n정책 확률: 0.0142", ha="center", va="bottom", fontsize=9.5, color="#333333")
    ax2_m.text(0.5, 0.42, "ZnCl₂, 56.03 °C (ASKCOS 3위)\n- NH₃ (고리화·방향족화)", ha="center", va="top", fontsize=9.5, color="#333333")

    ax2_r = fig.add_subplot(gs[1, 2])
    ax2_r.imshow(img4)
    ax2_r.axis("off")
    ax2_r.set_title("수마트립탄 (Sumatriptan, MW 295.4 Da, 인돌 고리 강조)", fontsize=11, fontweight="bold", color="#D55E00", pad=6)

    fig.suptitle("수마트립탄(Sumatriptan) 2단계 합성 경로 및 핵심 전자 이동 메커니즘 (AiZynthFinder 예측, score = 0.9940)",
                 fontsize=14, fontweight="bold", color="#1A1A1A", y=0.97)
    plt.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.04)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    print("SAVED UPGRADED ROUTE FIGURE:", out_path)


if __name__ == "__main__":
    main()
