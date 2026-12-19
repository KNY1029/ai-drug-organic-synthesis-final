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


# 공통 학술 문체 · Humanizer · 자기완결성 규칙 (`datamining-final-project` 통합)

1. **통제 용어 및 절대 금지 표현 (Prohibited Wording)**:
   - **수업·과제 메타 발언 금지**: `"수업 실습 예시 제외"`, `"수업 슬라이드에서"`, `"가산점 항목"`, `"기말 프로젝트 요구사항"` 같은 강의실·채점 기준 메타 표현을 보고서 본문·표·캡션에 절대 쓰지 않는다. 후보 제외 기준은 화학적·데이터적 규칙(예: `"단일 단계 단순 골격 제외"`, `"ZINC 기본 재고 기등록 제외"`)으로 직접 서술한다.
   - **과장·홍보성 수식어 금지**: `"100%"`, `"완벽한"`, `"확실히 입증된"`, `"최적임이 증명된"` 등의 표현을 금지하고, 모델 출력은 `"합성 설계 가설"`, `"산 촉매 후보"`, `"외삽 진단값"`으로 정확히 한정한다.
   - **AI 문체 습관(Humanizer) 제거**:
     - `"A가 아니라 B다(not X, but Y)"` 식의 기계적 부정 대비 구문 남발을 금지한다(보고서 전체 2회 이하; 꼭 필요한 오해 방지 외에는 긍정 평서문으로 바로 뜻을 말한다).
     - 본문 산문과 표 셀 안에 `->` 또는 `→` 화살표 체인을 넣지 않고 자연스러운 한국어 문장(`"~로부터 ~를 생성한다"`, `"~후 ~로 이어진다"`)으로 서술한다.
     - `$...$`, `\text{...}` 등 LaTeX 수식 문법을 절대 쓰지 않고 유니코드 화학식(`ZnCl₂`, `H₂O`, `NH₃`, `C–N`, `×`)으로 표기한다.
2. **본문 자기완결성 및 시행착오 분리 원칙**:
   - **1~5절 본문은 처음 읽는 학부 전공 독자에게 완전히 자기완결적**이어야 한다. 작업 중 겪은 코드 패치나 초안 수정 이력(`CRLF 줄바꿈 버그`, `160-worker 멈춤`, `초기 제약 실패` 등)을 1~5절 과학 본문에 섞지 말고 오직 **6절 표 7(`results/sumatriptan/attempt_log.md` 기반 시도·문제점·배운 점·개선 기록)**에만 모아서 정리한다.
   - 전문 용어(`MCTS`, `정책 확률`, `[3,3]-시그마트로피 자리옮김`, `적용 범위(Applicability Domain)`, `생성열`, `CPK 모형`)는 첫 등장 시 괄호나 짧은 어구로 한 번만 간결히 정의하고 이후 반복 설명하지 않는다.
3. **시각 자료와 산문의 리듬 (`Brief framing -> Visual/Table -> Interpretation & limits`)**:
   - 모든 표와 그림 앞에는 **1~2문장 도입(무엇을 어떤 기준으로 비교하는지)**을 두고, 표·그림 직후에 **핵심 패턴 해석과 한계 1~2문장**을 배치한다.
   - **두 개의 그림을 연결 산문 없이 연속으로 배치하지 않는다.** 표에 적힌 모든 숫자를 산문에서 다시 줄줄이 나열하지 않는다.
   - 모든 H1/H2 소제목은 간결한 **명사구**로 작성하며(`어떻게/왜/무엇` 의문절 금지), H2 번호 뒤에는 마침표(`2.1.`, `2.2.`, `5.1.`, `5.2.`, `5.3.`, `6.1.`)를 찍는다. 참고문헌은 하위 절이 아닌 최상위 H1 절(`7. 참고문헌 (References)`)로 둔다.
   - 모든 요약·발췌 표(표 1~표 8)의 제목(캡션)에는 요약·발췌 범위와 **전체 원본 파일 경로(`results/sumatriptan/...`)**를 함께 명시한다.
4. **학술지 서식 통일 (`datamining-final-project` DOCX 규격)**:
   - 본문 `Normal` 스타일 및 모든 산문 run은 **11.0pt**(`Calibri` + `Malgun Gothic`), 페이지 여백 `0.65"`, 줄간격 `1.12`, 세로선 없는 3선(booktabs) 표(`<= 6열`, `#E8EAED` 헤더, `#FFFFFF` 본문, 첫 열 굵게, `w:tblHeader`, `w:cantSplit`)로 컴파일한다.


# 절별 보고서 작성 청사진 (Section-by-Section Blueprint — Solar Pro 4 재현 지침)

Solar Pro 4는 `results/sumatriptan/`의 원본 데이터 및 `attempt_log.md`, 그리고 `report/figures/`의 그림 7종만 근거로 아래 순서대로 작성한다(목차 생략, 참고문헌 포함 20쪽 이하).

1. **제목 · 부제 · 도입 요약(2문단)**: 중앙 정렬 명사구 제목(`15.5pt`)과 이탤릭 부제(`*...*`) 아래 별도 소제목 없이 2문단으로 연구 범위, 8종 스크리닝 선정 기준, AiZynthFinder 2단계 경로(`0.9940`), ASKCOS·Parrot 조건, Yield-BERT·DRFP 미평가 판정 및 실험 검증 전 가설 한계를 요약한다.
2. **1. 후보 약물 스크리닝 및 대상 물질 선정**: `raw/candidate_screening.json` 근거 도입 → **표 1**(8종 Tier A–C 요약, 6열) → 탈락·보류 사유 및 수마트립탄(`input.json`) 선정 근거 해석.
3. **2. 역합성 경로 탐색 및 구조 편집 모델 비교**:
   - **2.1. AiZynthFinder 채택 경로와 단계별 전자 이동 메커니즘**: MCTS 첫 등장 정의 → **표 2**(`raw/route_reactions.json`, 화살표 대신 자연어/콜론 표기) → 비수율 점수 해석 → **그림 1**(`fig1_sumatriptan_route.png`) → 전자 이동 도입 → **그림 2**(`fig1b_sumatriptan_mechanism.png`) → `[3,3]`-자리옮김 정의 및 실제 산업 특허 공정(아세탈 전구체·에틸 폴리인산)과의 차이 해석.
   - **2.2. SynthEx 실행 평가: LLM 자동 추론 한계와 구조 편집 검증**: `raw/synthex_full_8att_manifest.json`·`strategies.json`(Solar 42회 자동 호출 1단계 `map 13–14` 통과 후 2단계 동일 원자쌍 재호출 실패·벤즈이미다졸 오인·방향족 결합 제약)과 `raw/synthex_agent_route.json`·`rendered.yaml`(고리 외 측쇄 2단계 `valid routejson-1.0` 렌더링 검증, `solved: false`)을 코드 패치 이력 없이 깔끔히 대조한다.
4. **3. 반응 조건 추론 및 모델 간 교차 비교**: 점수 비비교 원칙 도입 → **표 3**(`raw/askcos_raw.json`, `raw/parrot_raw.csv` 상위 3개 발췌, 6열) → 1단계 에탄올·염산 해석 → **그림 3**(`fig2_conditions_structures.png`) → 2단계 브뢴스테드/루이스 산 조건과 ASKCOS 1위 산 누락·Parrot 온도 미출력의 상호 보완성 해석.
5. **4. 수율 예측 및 적용 범위(Applicability Domain) 판정**: 적용 범위 첫 등장 정의 → **표 4**(`raw/yieldbert_route_results.json`, `raw/drfp_route_results.json`, 6열) → Buchwald–Hartwig 학습 영역 밖 외삽 진단값(`34.91%`, `28.67%`) 분리 및 미평가 확정 근거.
6. **5. 물리화학적 및 3차원 구조 보조 분석**:
   - **5.1. MOPAC PM7 반경험적 양자 계산과 경계 분자 오비탈**: 생성열·HOMO/LUMO 정의 → **표 5**(`raw/mopac_summary.json`, 6열) → 도입 문장 → **그림 4**(`fig3_mopac_energy_profile.png`) → HOMO 비교 및 단분자 생성열과 균형 반응열 구분 설명 → **그림 5**(`fig5_sumatriptan_homo_lumo.png`) → 인돌·3차 아민 오비탈 분포 및 위상 부호 해석.
   - **5.2. 순물질 상전이 물성과 예측 반응 온도 대조**: 1 atm 물성 도입 → **표 6**(`raw/bp_mp_state_analysis.json`, 4열) → 도입 문장 → **그림 6**(`fig4_bp_mp_phase_chart.png`) → 무수 염화수소 기체상(용액 투입 필수) 및 아세트산 응고점(16.6 °C) 실험 주의사항 해석.
   - **5.3. 3차원 CPK 공간 채움 모형 기반 입체 구조 점검**: CPK 모형 정의 → **그림 7**(`fig6_3d_cpk_accessibility.png`) → 최저에너지 단일 형태 기준 말단 반응 중심 개방성과 용액 내 회전 이성질체 한계 서술.
7. **6. 시행착오 기록 및 종합 한계 평가**: **표 7**(`results/sumatriptan/attempt_log.md` 5건 요약, 5열) + **표 8**(`raw/model_versions.json` 6종 모델·커밋·한계 종합, 4열) + **6.1. 연구 의의 및 과학적 한계**(다중 모델 교차 검증의 효용 / 전구체 안정성 및 실제 공정 간극 / 정량 수율 및 기체상 계산 경계 3개 불릿 카드).
8. **7. 참고문헌 (References)**: 본문 인용 11편 전체 수록(미인용 도움말 URL 배제).


# 필수 다중 라운드 자동 검증·수정 루프 (Mandatory Review-Fix-Reverify Loop)

1차 초안 생성 직후 작업을 종료하지 말고, 반드시 아래 2단계를 실행해 **18/18 전 항목 PASS**를 확인한다. 하나라도 실패(`FAIL`)하면 원인이 된 문장·표·스크립트를 고치고 다시 컴파일해 **18/18 PASS**가 나올 때까지 반복한다.

```bash
python skill/synthesis-report/scripts/md_to_docx_shared.py report/report.md report/report.docx
python skill/synthesis-report/scripts/audit_report_quality.py
```
