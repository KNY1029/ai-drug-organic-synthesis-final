# AI Drug Organic Synthesis — 기말 프로젝트 (`ai-drug-organic-synthesis-final`)

**AI 신약 유기합성** 기말 프로젝트용 GitHub 저장소입니다.  
물질 이름과 SMILES를 입력하면 6개 AI 모델(경로·조건·수율)을 실행하고, RDKit 분자 구조·경로도 이미지가 포함된 한국어 합성 보고서(DOCX, 20쪽 이하)를 생성하는 **Skill**과 결과물을 관리합니다.

## 폴더 구조

```text
ai-drug-organic-synthesis-final/
├── README.md
├── .gitignore
├── docs/
│   ├── ai-drug-organic-synthesis_체크리스트.md
│   └── ai-drug-organic-synthesis_인수인계.md
├── skill/
│   └── synthesis-report/
│       ├── SKILL.md                 # Solar Pro 4 재현용 지침서
│       └── scripts/                 # 모델 실행 스크립트 + 후처리 스크립트 4종
├── results/
│   └── <약물명>/                    # 모델 원본 출력(raw/) 및 요약(summary.json, tables/)
└── report/
    ├── report.md
    ├── report.docx
    └── figures/                     # RDKit 분자 구조 및 경로도 이미지
```

## 사용 모델 출처

| 역할 | 모델 | 저장소 |
| :--- | :--- | :--- |
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 수율 예측 | Yield-BERT (`rxn_yields`) | https://github.com/rxn4chemistry/rxn_yields |
| 수율 예측 | DRFP | https://github.com/reymond-group/drfp |

## 작업 흐름 (2대 PC 병행)

1. **메인 PC (모델 실행)**: 6개 모델 실행 → 가벼운 결과물(`results/<약물명>/raw/*.json`, `*.csv`)만 저장 후 `git push`
2. **다른 PC (분석·작성)**: `git pull` 후 아래 후처리 및 보고서·Skill 개선 진행
   ```bash
   python skill/synthesis-report/scripts/collect_results.py --dir results/<약물명>
   python skill/synthesis-report/scripts/make_figures.py --dir results/<약물명> --out report/figures
   python skill/synthesis-report/scripts/check_numbers.py --report report/report.md --dir results/<약물명>
   python skill/synthesis-report/scripts/md_to_docx.py report/report.md report/report.docx
   ```
