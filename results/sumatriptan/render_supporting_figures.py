from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'results' / 'sumatriptan' / 'raw'
OUT = ROOT / 'report' / 'figures'
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# MOPAC: show per-molecule calculated values without implying reaction thermodynamics.
data = json.loads((RAW / 'mopac_summary.json').read_text(encoding='utf-8'))
keys = ['reactant1_aldehyde', 'reactant2_hydrazine', 'sumatriptan']
labels = ['알데히드', '아릴 히드라진', '수마트립탄']
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.7), dpi=300)
fig.suptitle('MOPAC PM7 개별 분자 계산값 (중성 분자, 최적화 구조)', fontsize=17, fontweight='bold', y=.98)
vals = [data[k]['heat_of_formation_kcal_mol'] for k in keys]
colors = ['#56B4E9', '#009E73', '#D55E00']
bars = ax1.bar(labels, vals, color=colors, width=.62)
ax1.axhline(0, color='#555555', lw=.8)
ax1.set_ylabel('생성열 (kcal/mol)')
ax1.set_title('개별 분자의 계산 생성열', fontsize=13)
ax1.set_ylim(-60, 5)
for b, v in zip(bars, vals):
    ax1.text(b.get_x()+b.get_width()/2, v-1.3, f'{v:.2f}', ha='center', va='top', fontweight='bold')
for spine in ['top','right']:
    ax1.spines[spine].set_visible(False)

x = range(len(keys))
for k, label, color, off in [('homo_eV','HOMO','#0072B2',-.13),('lumo_eV','LUMO','#E69F00',.13)]:
    v=[data[q][k] for q in keys]
    ax2.scatter([i+off for i in x],v,s=85,label=label,color=color,zorder=3)
    for i,y in enumerate(v):
        ax2.text(i+off,y+(0.25 if y<0 else .18),f'{y:.3f}',ha='center',color=color,fontsize=9)
    ax2.plot([i+off-.17 for i in x],[i for i in v],alpha=0) # preserve deterministic artist ordering
ax2.set_xticks(list(x),labels)
ax2.set_ylabel('궤도 에너지 (eV)')
ax2.set_title('계산 궤도 에너지',fontsize=13)
ax2.set_ylim(-10.2, 1.8)
ax2.legend(frameon=True, facecolor='white', edgecolor='#D1D5DB', loc='center right')
ax2.grid(axis='y',alpha=.2)
for spine in ['top','right']:
    ax2.spines[spine].set_visible(False)
fig.text(.5,.015,'서로 다른 분자의 생성열은 균형 반응식의 반응열이 아니며, 단독 비교로 상대적 안정성을 단정할 수 없음.',ha='center',fontsize=9.5,color='#444444')
fig.tight_layout(rect=[0,.05,1,.92])
fig.savefig(OUT/'fig3_mopac_energy_profile.png',bbox_inches='tight',facecolor='white')
plt.close(fig)

# Pure-substance transitions and model temperature candidates; solution phase/solubility are not inferred.
props=json.loads((RAW/'bp_mp_state_analysis.json').read_text(encoding='utf-8'))
by={x['name'].split(' (')[0]:x for x in props}
rows=[('에탄올','Ethanol'),('아세토니트릴','Acetonitrile'),('포름산','Formic acid'),('아세트산','Acetic acid'),('무수 염산','HCl')]
fig,ax=plt.subplots(figsize=(12,6.4),dpi=300)
ypos=list(range(len(rows)-1,-1,-1))
barcols=['#56B4E9','#009E73','#CC79A7','#E69F00','#7A7A7A']
for y,(ko,key),col in zip(ypos,rows,barcols):
 item=by[key]; lo=item['mp_C']; hi=item['bp_C']
 ax.plot([lo,hi],[y,y],lw=12,color=col,solid_capstyle='butt',zorder=2)
 ax.text(lo,y+.18,f'{lo:.1f}',ha='center',va='bottom',fontsize=9)
 ax.text(hi,y+.18,f'{hi:.1f}',ha='center',va='bottom',fontsize=9)
ax.set_yticks(ypos,[x[0] for x in rows])
ax.set_xlim(-130,135)
ax.set_ylim(-.7,5.05)
ax.set_xlabel('온도 (°C, 1 atm; 막대는 순물질의 녹는점~끓는점 범위)')
ax.set_title('주요 용매·시약의 순물질 상전이 범위와 모델 온도',fontsize=16,fontweight='bold',pad=16)
for t,c,ls in [(16.49,'#0072B2','--'),(41.67,'#D55E00','--'),(56.03,'#8C510A',':')]:
 ax.axvline(t,color=c,ls=ls,lw=1.8,zorder=1)
handles=[Line2D([0],[0],color='#0072B2',ls='--',lw=2,label='ASKCOS 1단계 16.49 °C'),Line2D([0],[0],color='#D55E00',ls='--',lw=2,label='ASKCOS 2단계 41.67 °C'),Line2D([0],[0],color='#8C510A',ls=':',lw=2,label='ASKCOS ZnCl₂ 후보 56.03 °C')]
ax.legend(handles=handles,loc='upper center',bbox_to_anchor=(.5,-.17),ncol=3,frameon=False,fontsize=9)
ax.grid(axis='x',alpha=.18)
for spine in ['top','right','left']:
 ax.spines[spine].set_visible(False)
ax.tick_params(axis='y',length=0)
fig.text(.5,.015,'반응 용액의 상·용해도는 조성에 따라 달라짐. 수마트립탄은 끓는점 자료가 없어 이 범위 그림에서 제외.',ha='center',fontsize=9.5,color='#444444')
fig.tight_layout(rect=[.04,.1,.98,.97])
fig.savefig(OUT/'fig4_bp_mp_phase_chart.png',bbox_inches='tight',facecolor='white')
plt.close(fig)
print('Rendered corrected MOPAC and phase figures into',OUT)

