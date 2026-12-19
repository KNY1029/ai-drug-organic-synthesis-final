---
name: synthesis-report
description: 물질 이름과 SMILES가 주어지면 합성 경로·반응 조건·수율 예측 모델을 실행하고, 그 결과만 근거로 구조 이미지가 들어간 합성 보고서(한국어, 20쪽 이하)를 작성한다. 약물의 합성 경로 예측, 조건·수율 모델 결과 정리, 합성 보고서 작성이 필요할 때 사용한다.
recommended_model: solar-pro4
reasoning_effort: medium
context_window: max
---

# 입력

사용자가 주는 물질 정보:

| 항목 | 필수 | 예 |
|---|---|---|
| 물질 이름 | 필수 | 프로프라놀롤 (propranolol) |
| SMILES | 필수 | `CC(C)NCC(O)COc1cccc2ccccc12` |
| 선택 이유 메모 | 선택 | 있으면 보고서 1절에 쓴다 |

SMILES를 RDKit로 읽지 못하거나 이름과 구조가 맞지 않으면 작업을 멈추고 사용자에게 알린다.

# 작업 폴더

```
results/<영문 소문자 이름>/
  input.json            입력 (name, name_ko, smiles)
  raw/                  모델 원본 출력. 만든 뒤에는 고치지 않는다
  names.json            화합물·반응 유형 이름. 검증된 이름만 넣는다
  step_notes.md         단계별 반응 설명. 코드로 검증한 내용만 쓴다
  summary.json, tables/ scripts/collect_results.py 가 만든다
report/
  report.md, report.docx, figures/
```

`raw/`에 둘 파일과 이름은 이 저장소의 `results/propranolol/raw/`를 따른다.

# 절차

단계마다 결과를 파일로 저장한다. 어느 단계든 실패하면 아래 "실패했을 때"를 따른다.

1. **입력 점검** 위 입력 규칙을 확인하고 `input.json`을 만든다.
2. **경로 예측** AiZynthFinder로 경로를 탐색하고 `aizynth_summary.json`, `aizynth_route.json`을 저장한다. 기본 설정(USPTO 정책, ZINC 재고)의 결과도 `aizynth_plain_summary.json`에 남긴다. 목표 분자가 재고에 있는지 `target_in_original_stock`으로 기록한다. 재고를 보충했으면 `aizynth_catalog_stock.json`에 출처와 조회일을 적는다. 채택한 경로의 단계를 정방향 순서로 `route_reactions.json`에 적는다.
3. **단계 설명** 채택한 단계마다 결합 변화와 반응 유형을 `step_notes.md`에 쓴다. 구조 파싱, 원자 보존, 템플릿 재현을 코드로 확인한 내용만 쓰고, 확인하지 못한 부분은 "미확인"으로 둔다.
4. **반응 조건** 단계마다 ASKCOS와 Parrot을 실행하고 원본을 `askcos_raw.json`, `parrot_raw.csv`로 저장한다.
5. **수율** 단계마다 Yield-BERT와 DRFP 회귀를 실행하고, 아래 "수율 적용 판정"을 함께 기록해 `yieldbert_route_results.json`, `drfp_route_results.json`에 저장한다. 평가 성능은 `drfp_heldout_metrics.json`에 둔다.
6. **버전 기록** 모델마다 저장소, 버전 또는 커밋, 체크포인트, 실행 여부를 `model_versions.json`에 쓴다.
7. **취합** `python skill/synthesis-report/scripts/collect_results.py --dir results/<이름>`. `names_missing`에 나온 화합물은 `names.json`에 이름을 추가한다. 이름을 새로 지어내지 않는다.
8. **그림** `python skill/synthesis-report/scripts/make_figures.py --dir results/<이름> --out report/figures` (RDKit, Pillow, matplotlib 필요).
9. **보고서 작성** 아래 "보고서 구성"과 "문체와 근거"를 따라 `report/report.md`를 쓴다.
10. **점검과 변환** `python skill/synthesis-report/scripts/check_numbers.py --report report/report.md --dir results/<이름>`이 근거 없는 수치를 보고하지 않을 때까지 `report.md`의 수치를 `summary.json`과 `tables/`에서 다시 가져온다. 그 뒤 `python skill/synthesis-report/scripts/md_to_docx.py report/report.md report/report.docx` (python-docx 필요).

# 사용하는 모델

| 역할 | 모델 | 저장소 |
|---|---|---|
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 산출율(수율) | Yield-BERT (rxn_yields) | https://github.com/rxn4chemistry/rxn_yields |
| 산출율(수율) | DRFP | https://github.com/reymond-group/drfp |

보고서 7절의 표에는 여섯 모델을 모두 쓰고, 실행하지 않은 모델은 "실행하지 않음"과 이유를 적는다.

# 모델별 입력·실행·출력·해석 주의

## AiZynthFinder

- **입력** 목표 SMILES와 설정 파일(`config.yml`: 확장 정책 `uspto` 템플릿 모델, 재고 `zinc`)
- **실행** 수업에서 확인한 Python API 호출 순서: `AiZynthFinder(configfile=...)` → `expansion_policy.select("uspto")` → `stock.select("zinc")` → `target_smiles = ...` → `tree_search()` → `build_routes()` → `extract_statistics()`, `routes.dicts`
- **출력** 탐색 통계(`aizynth_summary.json`), 채택 경로 트리(`aizynth_route.json`)
- **해석 주의** 경로 점수와 정책 확률은 수율이 아니다. 템플릿 분류 라벨은 실제 반응과 다를 수 있다(예: 말단 에폭사이드의 아민 개환이 "Reductive amination"으로 분류됨). 재고에 있다는 기록은 구매 가능을 뜻하지 않는다. 최상위 경로가 1단계이거나 재고에서 완성되는 다단계 경로가 없으면 그 사실을 한계로 쓰고, 탐색 설정을 바꿨다면 바꾼 내용을 쓴다.

## SynthEx

- **입력** ReactionJSON, RouteJSON. 새 목표 물질에는 LLM 호출(예: Gemini)이 필요해 키와 비용이 든다.
- **실행** 오프라인 데모는 키 없이 실행되지만 LLM 응답이 시뮬레이션이다.
- **해석 주의** 자동 실행이 끝까지 완료되지 않을 수 있다(수업 준비 때 아스피린은 경로 생성 단계에서 실패했다). 실행했다면 완료한 단계와 실패한 지점을 쓰고, 실행하지 않았다면 사용하지 않았다고 쓴다.

## ASKCOS context_recommender

- **입력** JSON `{"smiles": "<반응 SMILES>", "reagents": [], "n_conditions": 3}`
- **실행** 서비스(CPU Docker 이미지)를 띄우고 `POST http://localhost:<포트>/api/v2/condition/FP`. 수업 준비 때 포트는 9901이었다.
- **출력** 후보 목록. 후보마다 `agents`(성분), `temperature`(K), `score`
- **해석 주의** 온도는 켈빈이다(°C = K − 273.15). `amt`는 단위가 정의되지 않아 쓰지 않는다. 반응물만 `role`이 `REACTANT`이고 추가된 성분에는 역할이 없다. `score`는 시약 점수의 곱이며 수율이 아니다. 같은 후보 안의 성분끼리 반응하는지 확인한다(수소화물과 물 등).

## Parrot

- **입력** 반응 SMILES를 한 줄씩 적은 텍스트 파일
- **실행** `python inference.py --config_path configs/config_inference_use_uspto.yaml --input_path <입력.txt> --output_path <출력.csv> --num_workers 1 --inference_batch_size 1 --gpu -1`
- **출력** CSV(`rxn_smiles, top-k, catalyst1, solvent1, solvent2, reagent1, reagent2, scores`)
- **해석 주의** 공개 USPTO 설정은 온도를 예측하지 않는다. 빈 칸은 빈 슬롯이다. 성분은 칸 이름 그대로 역할(용매, 시약, 촉매)로 쓴다. `scores`는 빔 서치 순위 점수이며 수율이나 확률이 아니다. ASKCOS와 표기가 다를 수 있다(수산화나트륨: `O[Na]`, `[Na+].[OH-]`). 같은 화합물인지 이름으로 맞춰 비교한다.

## Yield-BERT (rxn_yields)

- **입력** 성분을 모두 넣은 반응 SMILES(반응물, 촉매, 리간드, 염기, 첨가제 >> 생성물)
- **실행** 저장소의 `trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10`을 불러 CPU로 추론하고 학습 평균·표준편차로 역변환한다. 전처리와 역변환은 저장소의 평가 노트북을 따른다.
- **출력** 반응마다 예측 수율(%) 한 개(`raw_model_output_percent`)
- **해석 주의** Buchwald–Hartwig 커플링으로 학습했다. 학습 범위 밖 반응에도 숫자는 나온다. 범위 안 대조 입력으로 오차를 함께 보고한다.

## DRFP + 회귀 모델

- **입력** 반응 SMILES(반응물, 용매, 염기 >> 생성물)
- **실행** `DrfpEncoder.encode(...)`로 2048비트 지문(반경 3, rings, 수소 포함)을 만들고, 저장소의 AstraZeneca ELN 자료(학습·검증 577건)로 랜덤 포레스트(1000그루)를 학습한다. 시험 225건으로 성능을 잰다.
- **출력** 예측 수율(%), 나무 간 표준편차, 시험 MAE와 R²
- **해석 주의** DRFP 자체는 지문이며 수율은 회귀 모델이 낸다. 입력 구성이 학습 입력과 다르면 숫자를 수율로 쓰지 않는다.

# 수율 적용 판정

단계마다 두 모델에 대해 다음 둘을 확인하고 `applicable_as_yield_prediction`과 이유를 기록한다.

1. 반응 유형이 모델의 학습 범위 안에 있는가
2. 입력 구성(조건 성분 포함 여부)이 학습 입력과 같은가

둘 다 "예"일 때만 그 값을 수율로 보고한다. 하나라도 "아니오"이면 원시 수치는 표에 진단값으로만 두고 보고 수율은 "예측하지 못함"으로 쓴다. 단계 수율을 곱한 전체 수율이나 수율에 따른 경로 순위를 만들지 않는다.

# 보고서 구성

필수 내용은 선택한 물질과 이유, 경로·조건·수율 결과, 모델의 성능과 한계(예측이 실패한 경우)다. 20쪽 이하로 쓰고, 표와 그림을 먼저 두고 문장은 해석만 쓴다.

| 절 | 내용 | 표·그림 |
|---|---|---|
| 요약 | 경로, 조건, 수율 결과 한 줄씩 | |
| 1. 선택한 물질과 이유 | 구조나 results의 사실에 근거한 이유 | |
| 2. 합성 경로 | 단계별 반응과 반응 유형, 채택 기준, 재고 기록 | 그림 1 정방향 경로 구조, 표 1 단계 정리 |
| 3. 합성 조건 | 단계마다 두 모델의 상위 3개 후보와 검토 | 표 2~3, 그림 2 성분 구조 |
| 4. 산출율(수율) | 두 모델의 원시 출력, 적용 판정, 보고 수율 | 표 4 |
| 5. 합성 실험에 대한 결론 | 모델 결과를 취합한 단계별 조건과 수율 | 표 5 |
| 6. 모델의 성능과 한계 | 예측이 실패하거나 쓸 수 없던 경우, 평가 성능 | 표 6, 그림 3 |
| 7. 사용한 모델과 설정 | 여섯 모델의 저장소, 버전, 설정, 실행 여부 | 표 7 |

추가 분석(하네스별 결과 비교, MOPAC 계산, EPI Suite의 끓는점·녹는점으로 본 물질 상태, Discovery Studio Visualizer의 3차원 구조로 본 반응물 접근성)을 했다면 8절에 결과와 그림·표를 쓴다. 한 분석의 수치는 `results/<이름>/extra/`에 저장해 `check_numbers.py`가 확인하게 한다. 하지 않은 분석은 쓰지 않는다.

# 문체와 근거

- 한국어 평서문(~다)으로 쓴다. 한 문단은 세 문장 이하다.
- 수치, SMILES, 화합물 이름은 `summary.json`, `tables/`, `names.json`에서만 가져온다. 값이 없으면 "예측하지 못했다"고 쓴다.
- 화학 설명(결합 변화, 반응 유형)은 `step_notes.md`에 있는 내용만 쓴다. 명칭, 원자 번호, 아민 차수를 새로 설명하지 않는다.
- "참고용입니다", "정확하지 않을 수 있습니다" 같은 면책 문구를 쓰지 않는다. 한계는 어떤 값이 어떤 조건에서 맞지 않았는지로 한 번만 쓴다.
- 작업 과정("요청에 따라", "스크립트를 실행하여"), 파일 경로, 파일 이름을 본문에 쓰지 않는다.
- 같은 설명을 반복하지 않는다. 표에 있는 수치를 문장으로 다시 나열하지 않고, 표가 말하지 않는 판단만 쓴다.
- 한 개념에는 한 이름을 쓴다. 산출율은 처음에 "산출율(수율)"로 쓰고 이후 "수율"로 쓴다.
- 모델 점수(정책 확률, ASKCOS 점수, Parrot 점수)는 수율이 아님을 처음 나올 때 한 번 쓰고, 서로 다른 모델의 점수를 비교하지 않는다.

# 실패했을 때

한 단계가 실패하면 중단한 단계와 오류 메시지를 `results/<이름>/failures.md`에 쓰고, 보고서 6절에 같은 내용을 쓴다. 대체 값을 만들지 않는다. 모델이 숫자를 냈더라도 적용 판정이 "아니오"이면 실패 사례로 6절 표에 넣는다.

# 완료 점검

최종 답변에 다음을 쓴다.

- 보고서 필수 내용 세 가지(물질 선택 이유, 경로·조건·수율 결과, 모델 성능과 한계)가 각각 몇 절에 있는지
- 실행하지 않은 모델과 이유
- `check_numbers.py` 결과(확인한 수치 수, 근거를 찾지 못한 수치 수)
- 20쪽 이하인지

# 재현과 개선

같은 입력으로 다시 작성해도 채택 경로, 조건 후보, 수율 판정, 결론이 같아야 한다. 문체가 어색하거나 결과가 달라지면 `report.md`를 직접 고치지 않고 이 파일의 규칙(문체와 근거, 보고서 구성, 판정 규칙)을 고쳐서 다시 생성한다.


# 공통 보고서 디자인·등급화·자체점검 규칙 (`basic-ai-drug-lab` & `ai-drug-finals-hub` 통합)

- **후보 선정 Funnel & Tier 등급화**: 다수 후보를 스크리닝한 경우 `Tier A`(최우선 선정) / `Tier B`(유망 대안) / `Tier C`(보류·탈락)로 구분해 표로 제시하고 탈락 사유를 보존한다.
- **규칙·요구사항 준수 자체 점검표**: 보고서 마지막 절에 필수 요구사항(6개 모델 출처·실행, 구조 이미지, 수율 적용 판정, 가산점 분석, 과장 해석 금지)의 준수 여부를 표로 명시한다.
- **학술지 표준 표 디자인 (AI 티 방지)**:
  - Word 표의 제목 행(Header)만 연한 중립 회색(`#E8EAED`) + 짙은 먹색 굵은 글씨(`#1A1A1A`)로 채우고, 본문 행은 모두 순백색(`#FFFFFF`)으로 둔다(zebra striping 및 진한 파란색 헤더 금지).
  - 표 행 쪼개짐 방지(`w:cantSplit`)와 제목·캡션 `keep_with_next`를 적용한다.
- **문체 및 분량**: 문단은 1~3문장으로 압축하고, 전체 20쪽 이하를 유지하며 과장 표현(`100%`, `완벽한` 등)을 금지한다.
- **DOCX 호환 기호 규칙 (LaTeX 금지)**: Word 변환 시 깨지므로 `$...$`, `\text{...}` 같은 LaTeX 수식 문법을 절대 쓰지 않고, 유니코드 화학식(`ZnCl₂`, `H₂O`, `NH₃`, `C–N`, `×`)으로 직접 표기한다.
- **표 6열 이하 · 발췌 표 원본 경로 명시 · 참고문헌 필수**: Word 가로 폭 가독성을 위해 모든 표는 6열 이하로 구성한다. 본문 산문에는 파일 경로를 나열하지 않되, 표가 상위 일부(대표 행) 발췌이거나 요약 집계인 경우 **표 제목(캡션)에 발췌·요약 범위와 전체 원본 파일 경로(`results/sumatriptan/raw/...`)를 함께 명시**한다. 목차(TOC)는 생략하고 참고문헌 포함 전체 20쪽 이하를 유지한다.
- **학술지 서식 통일 (`datamining-final-project` 스타일)**: 본문 글자 크기는 `Normal` 스타일 및 모든 본문 run에 **11.0pt**(`Calibri` + `Malgun Gothic`), 여백 `0.65"`, 줄간격 `1.12`를 적용하고, 표는 세로선 없는 3선(booktabs) 스타일(`#E8EAED` 헤더, `#FFFFFF` 본문, 첫 열 굵게)로 렌더링한다. 본문은 파편화된 개조식 나열 대신 2~4문장 단위의 자기완결적 학술 문단으로 서술한다.


# 절별 보고서 작성 청사진 (Section-by-Section Blueprint — Solar Pro 4 재현 지침)

Solar Pro 4는 `results/sumatriptan/`의 원본 파일과 `report/figures/`의 그림 7종만 근거로 아래 구성을 순서대로 작성한다. 목차(TOC)는 생략하며, 참고문헌 포함 20쪽 이하로 유지한다.

1. **제목 · 부제 · 도입 요약(2문단)**: 중앙 정렬 제목과 부제(`*...*`) 아래 별도 소제목 없이 2개 문단으로 분석 목적, 8종 스크리닝, AiZynthFinder 2단계 경로(`0.9940`), ASKCOS·Parrot 조건, Yield-BERT·DRFP 미평가 판정 및 한계를 요약한다.
2. **1. 후보 약물 스크리닝 및 대상 물질 선정**: `raw/candidate_screening.json`을 근거로 표 1(8종 Tier A–C 요약, 6열 이하, 캡션에 원본 경로 명시)을 제시하고, 수마트립탄(`input.json`) 선정 근거를 문단으로 서술한다.
3. **2. 역합성 경로 탐색 및 실패 원인 분석**:
   - **2.1. AiZynthFinder 채택 경로 및 전자 이동 메커니즘**: `raw/route_reactions.json` 기반 표 2 + `figures/fig1_sumatriptan_route.png`(그림 1) + `figures/fig1b_sumatriptan_mechanism.png`(그림 2) 삽입. 정책 확률(`0.9232`, `0.0142`) 비수율 명시 및 문헌 공정(아세탈 전구체·에틸 폴리인산)과의 차이를 서술한다.
   - **2.2. SynthEx 실행 분석**: `raw/synthex_full_8att_manifest.json`·`raw/synthex_full_8att_strategies.json`(Solar 42회 자동 호출 2단계 `map [13,14]` 중복 절단 실패·구조 오인·방향족 결합 제약)과 `raw/synthex_agent_route.json`·`raw/synthex_agent_rendered.yaml`(수동 측쇄 2단계 RouteJSON 스키마·렌더링 검증, `solved: false`)을 구분해 문단으로 서술한다.
4. **3. 반응 조건 추론 및 모델 간 교차 비교**: `raw/askcos_raw.json`과 `raw/parrot_raw.csv` 상위 3개 후보로 표 3(6열 이하, 캡션에 원본 파일 경로 명시, K→°C 변환) 작성 및 `figures/fig2_conditions_structures.png`(그림 3) 삽입. 점수 우열 비교 금지, 2단계 산 촉매 유무·온도 미출력 보완성 해석.
5. **4. 수율 예측 및 적용 범위(Applicability Domain) 판정**: `raw/yieldbert_route_results.json`과 `raw/drfp_route_results.json`으로 표 4 작성. Buchwald–Hartwig 범위 밖이므로 역변환 진단값(`34.91%`, `28.67%`)과 분리해 보고 수율은 '미평가'로 기록한다.
6. **5. 물리화학적 및 3차원 구조 보조 분석**:
   - **5.1. MOPAC PM7**: `raw/mopac_summary.json` 표 5 + `figures/fig3_mopac_energy_profile.png`(그림 4) + `figures/fig5_sumatriptan_homo_lumo.png`(그림 5) 삽입. 개별 분자 생성열과 균형 반응열을 구분하고 오비탈 위상 의미를 명시한다.
   - **5.2. 순물질 상전이 물성**: `raw/bp_mp_state_analysis.json` 표 6 + `figures/fig4_bp_mp_phase_chart.png`(그림 6) 삽입(무수 HCl 기체상·아세트산 응고점 주의).
   - **5.3. 3차원 CPK 입체 구조 점검**: `figures/fig6_3d_cpk_accessibility.png`(그림 7) 삽입 및 기체상 단일 최저에너지 구조 기준 말단 개방성과 형태 분포 한계를 균형 있게 서술한다.
7. **6. AI 모델 성능·한계 종합 및 자체 점검**: `raw/model_versions.json` 기반 6종 모델 요약(표 7) 및 종합 결론, **6.1. 요구사항 준수 자체 점검표(표 8)** 수록.
8. **7. 참고문헌 (References)**: 6종 모델 논문·저장소 URL, MOPAC PM7, PubChem CID, 수마트립탄 공정 특허·인돌 리뷰·CRC 문헌 수록.

## 보고서 변환 명령
```bash
python skill/synthesis-report/scripts/md_to_docx_shared.py report/report.md report/report.docx
```
