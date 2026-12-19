# 수마트립탄(Sumatriptan)의 AI 기반 합성 경로·조건·수율 예측 보고서

**대상 물질**: 수마트립탄 (Sumatriptan, CAS: `103628-46-2`)  
**SMILES**: `CN(C)CCc1c[nH]c2ccc(CS(=O)(=O)NC)cc12`  
**분자량**: 295.41 Da (입체중심 0개)

---

## 요약

- **합성 경로 (AiZynthFinder)**: ZINC 기본 재고와 USPTO 정책만으로 **2단계 해결 경로(`state score = 0.9940`)**를 도출했다. 1단계는 아릴 히드라진과 알데히드의 **히드라존 형성(`prob = 0.9232`)**, 2단계는 **Fischer 인돌 합성(`prob = 0.0142`)**으로 실제 문헌 합성 경로와 일치한다.
- **합성 조건 (ASKCOS vs Parrot)**: 1단계는 두 모델 모두 1위 용매로 **에탄올**을 제안해 일치했다(ASKCOS `16.49 °C`, Parrot 에탄올 + 염산). 2단계는 Parrot이 브뢴스테드 산(포름산·아세트산)을, ASKCOS는 3위에서 루이스 산 촉매(염화아연, `56.03 °C`)를 제안했으나 ASKCOS 1위(아세토니트릴 단독)에는 산 촉매가 누락되었다.
- **산출율 (Yield-BERT, DRFP)**: 두 모델 모두 진단값을 산출했으나(Yield-BERT 1단계 `34.91%`, 2단계 `28.67%`), 학습 범위(Buchwald–Hartwig 커플링) 밖 반응이므로 **보고 수율은 '미평가'**로 판정했다.
- **추가 분석 (MOPAC, BP/MP 상태 분석)**: PM7 양자 계산 결과 아릴 히드라진의 HOMO(`-8.633 eV`)가 알데히드(`-9.016 eV`)보다 높아 친핵체 역할을 뒷받침하며, 생성물 수마트립탄의 생성열(`-50.88 kcal/mol`)이 출발물질보다 낮아 열역학적으로 안정화된다.

---

## 1. 선택한 물질과 선정 이유

수업 실습 예시(아스피린, 프로프라놀롤, 아세트아미노펜, 벤조카인, 카페인)를 제외한 FDA 승인 약물 8종을 대상으로 1차 자동 스크리닝(AiZynthFinder, USPTO + ZINC, 15초)을 수행해 최종 물질을 선정했다.

표 1. 후보 약물 8종 1차 스크리닝 Funnel 및 Tier 등급화 결과 (`basic-ai-drug-lab` 다단계 게이트·Tier 패턴 적용)

| Tier | 후보 약물 (분류) | MW (Da) / 입체중심 | ZINC 재고 | 탐색 결과 (경로수 / 최상위) | 게이트 판정 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **Tier A** | **Sumatriptan** (편두통) | 295.4 / 0 | 없음 | 해결 (7개 / 2~3단계) | **최종 선정 (전 기준 통과)** |
| **Tier B** | Modafinil (기면증) | 273.4 / 1 | 없음 | 해결 (2개 / 3단계) | 유망 (우회 템플릿 혼재) |
| **Tier B** | Donepezil (알츠하이머) | 379.5 / 1 | 없음 | 해결 (24개 / 1~4단계) | 유망 (보호기 뭉뚱그림) |
| **Tier C** | Flurbiprofen (소염진통) | 244.3 / 1 | 없음 | 해결 (2개 / 4단계) | 보류 (4단계로 김) |
| **Tier C** | Sildenafil (PDE5 억제) | 474.6 / 0 | 없음 | 해결 (2개 / 4단계) | 보류 (MW > 450) |
| **Tier C** | Celecoxib (소염진통) | 381.4 / 0 | 없음 | 해결 (27개 / 1단계) | 탈락 (다단계 미형성) |
| **Tier C** | Lidocaine (국소마취) | 234.3 / 0 | 있음 | 해결 (38개 / 1단계) | 탈락 (ZINC 기등록) |
| **Tier C** | Ibuprofen (소염진통) | 206.3 / 1 | 없음 | 미해결 (0개) | 탈락 (15초 내 미해결) |

**수마트립탄 선정 이유**:
1. ZINC 기본 재고에 목표 분자가 없어 AI가 실제로 다단계 역합성 경로를 탐색해야 한다.
2. 입체중심이 0개이고 분자량이 295.4 Da로 적절해 RDKit 2D 구조 가독성과 MOPAC 양자 계산 효율이 높다.
3. 인돌 고리, 3차 아민, 설폰아마이드 작용기를 모두 포함하며, AI가 제안한 2단계 경로가 실제 문헌의 **Fischer 인돌 합성**과 일치해 메커니즘·조건 비교 가치가 크다.

---

## 2. 합성 경로 (AiZynthFinder & SynthEx)

![그림 1. 수마트립탄(Sumatriptan) 2단계 합성 경로도 (RDKit 구조 + AiZynthFinder 예측, score = 0.9940).](figures/fig1_sumatriptan_route.png)

![그림 1b. 1단계(히드라존 형성, 2개 화살표) 및 2단계(Fischer 인돌 [3,3]-시그마트로피 자리옮김, 3중 동시 화살표) 핵심 전자 이동 메커니즘.](figures/fig1b_sumatriptan_mechanism.png)

표 2. AiZynthFinder 채택 2단계 합성 경로 (Route #2, state score = 0.9940)

| 단계 | 정방향 반응 | 반응 유형 | 정책 확률 | 출발물질 재고 |
| :---: | :--- | :--- | :---: | :--- |
| **1** | 4-(디메틸아미노)부탄알 + 1-(4-히드라지닐페닐)-N-메틸메탄설폰아마이드 → 히드라존 중간체 | 히드라존 형성 | 0.9232 | 두 출발물질 모두 ZINC |
| **2** | 히드라존 중간체 → 수마트립탄 | Fischer 인돌 합성 | 0.0142 | 앞 단계 생성물 |

- **정책 확률 해석 주의**: 1단계(`0.9232`)와 2단계(`0.0142`)의 정책 확률은 AiZynthFinder가 반응 템플릿을 우선 탐색하는 점수일 뿐, 실제 반응 수율이나 실험 성공 확률이 아니다.
- **메커니즘 요약**:
  - **1단계**: 아릴 히드라진의 말단 질소가 알데히드의 카보닐 탄소를 친핵 공격한 뒤 탈수되어 C=N 결합(히드라존)을 형성한다.
  - **2단계**: 산 촉매 조건에서 히드라존이 엔히드라진으로 호변이성질화하고, [3,3]-시그마트로피 자리옮김(C–C 결합 형성, N–N 결합 절단)과 고리화·암모니아 이탈을 거쳐 인돌 고리가 완성된다.
- **SynthEx 실행 비교 (Solar Pro 4 자동 추론 vs 검증된 RouteJSON 실행)**:
  1. **Solar Pro 4 자동 추론 (`synthex plan`, 제한 해제: `strategy_count=3`, `route_proposal_attempts=8`, `edit_iteration_limit=3`, 총 42회 호출)**: Windows 줄바꿈(CRLF/LF) 체크포인트 해시 버그를 수정한 뒤 인위적 제약 없이 실행한 결과, 1단계(`S1`)에서 고리–측쇄 간 `C–C` 결합(`break_bond(map_a=13, map_b=14)`)을 절단해 2개 전구체(`frontier size 2`)로 분리했으나, 2단계(`S2`)에서 이미 분리된 동일 원자 쌍(`map_a=13, map_b=14`)에 `break_bond`를 8회 연속 반복 호출하며 `op map ids [13, 14] not in any frontier mol` 오류로 중단되었다. 초기 전략에서 수마트립탄의 인돌 고리를 벤즈이미다졸로 오인하는 구조 환각도 확인되었다.
  2. **검증된 RouteJSON 실행 (`synthex route validate & render`, 수동/에이전트 구성 — 자동 추론과 구분 기록)**: SynthEx 연산자 규칙(방향족 인돌 고리 유지, 고리 외 단일결합 절단)에 맞춰 정확한 원자 번호(`C15–N16`, `S3–N2`)로 2단계 `RouteJSON`을 직접 구성해 실행한 결과 **`valid routejson-1.0` 검증과 전체 렌더링을 완료**했다. 도출된 2단계 경로는 ① `S1`(지방족 `C15–N16` 절단 + `Br` 도입 → 디메틸아민 + 2-브로모에틸 인돌 중간체), ② `S2`(설폰아마이드 `S3–N2` 절단 + `Cl` 도입 → 메틸아민 + 인돌 메탄설포닐 클로라이드)이다. 이를 통해 **SynthEx 편집 엔진 자체는 정상 작동하나, 방향족 고리 합성(Fischer 인돌)은 AiZynthFinder 같은 템플릿 모델이 담당하고 SynthEx는 고리 외 측쇄 전략에서 정확한 원자 번호 매핑이 핵심임**을 확인했다.

---

## 3. 합성 조건 비교 (ASKCOS vs Parrot)

두 모델의 점수는 정의가 다르므로(ASKCOS: 시약 점수 곱, Parrot: 빔 서치 순위 점수) 숫자만으로 우열을 비교하지 않고, 용매·촉매 일치도와 화학적 타당성으로 대조했다.

표 3. 단계별 합성 조건 예측 비교 (ASKCOS 온도는 K → °C 변환)

| 단계 | 순위 | ASKCOS 성분 (온도) | ASKCOS 점수 | Parrot 용매 / 시약 | Parrot 점수 |
| :---: | :---: | :--- | :---: | :--- | :---: |
| **1** | 1 | **에탄올 (`CCO`)** (16.49 °C) | 0.1526 | **에탄올 (`CCO`) / 염산 (`Cl`)** | -0.8354 |
| **1** | 2 | 에탄올 + 물 (14.60 °C) | 0.0289 | 메탄올 (`CO`) / 염산 (`Cl`) | -1.8322 |
| **1** | 3 | 에탄올 계열 (-) | - | 에탄올 (`CCO`) / 없음 | -3.1367 |
| **2** | 1 | 아세토니트릴 (`CC#N`, 산 누락) (41.67 °C) | 0.0541 | **포름산 (`O=CO`)** / 없음 | -1.2470 |
| **2** | 2 | 아세토니트릴 + 물 (36.60 °C) | 0.0153 | **아세트산 (`CC(=O)O`)** / 없음 | -3.1380 |
| **2** | 3 | **염화아연 (`ZnCl₂`)** (56.03 °C) | 0.0118 | 메탄올 (`CO`) / 없음 | -3.8402 |

![그림 2. 단계별 주요 예측 용매 및 촉매 2D 구조 비교 (ASKCOS vs Parrot).](figures/fig2_conditions_structures.png)

- **1단계 해석**: 두 모델 모두 1위 용매로 **에탄올**을 일치하게 제안했다. Parrot이 함께 제안한 산 촉매(`HCl`)는 카보닐 활성화를 돕는 교과서적 조건이다.
- **2단계 해석**: Fischer 인돌 합성은 산 촉매가 필수적이다. Parrot은 브뢴스테드 산(포름산·아세트산)을 1·2위로 정확히 제안했고, ASKCOS는 3위에서 대표 루이스 산인 **염화아연(ZnCl₂, 56.03 °C)**을 제안했다. 반면 ASKCOS 1위(아세토니트릴 단독)에는 산 촉매가 빠져 있어 그대로 채택하기 어렵다.

---

## 4. 산출율(수율) 예측 및 적용 가능성 판정

표 4. Yield-BERT 및 DRFP 출력과 적용 범위 판정

| 단계 | Yield-BERT 진단값 (%) | DRFP 지문 (활성 비트) | 학습 범위 일치 여부 | 보고 수율 |
| :---: | :---: | :---: | :---: | :---: |
| **1 (히드라존 형성)** | 34.91 | 35 / 2048 | 아니오 (Out-of-domain) | **미평가** |
| **2 (Fischer 인돌)** | 28.67 | 69 / 2048 | 아니오 (Out-of-domain) | **미평가** |

- Yield-BERT 체크포인트(`buchwald_hartwig/FullCV_01_split_2768`)는 팔라듐 촉매 Buchwald–Hartwig C–N 커플링으로 학습되었으며, 표준화 역변환(`raw × 27.1625 + 32.7096`)을 거쳐 진단값을 산출했다.
- 두 단계 모두 학습 반응군과 다르고 입력 SMILES에 촉매·염기·용매가 포함되지 않았으므로, 원시 숫자를 실제 수율로 해석하지 않고 **'미평가'**로 처리했다.

---

## 5. 추가 분석 (가산점 항목: MOPAC 양자 계산 & 물성 상태 분석)

### 5.1 MOPAC PM7 양자 계산 (`JOB ENDED NORMALLY`)

표 5. MOPAC 23.2.5 (PM7 OPT, CHARGE=0) 계산 결과

| 분자 | 생성열 (kcal/mol) | HOMO (eV) | LUMO (eV) | HOMO–LUMO Gap (eV) |
| :--- | :---: | :---: | :---: | :---: |
| 4-(디메틸아미노)부탄알 (1단계 알데히드) | -44.04 | -9.016 | +0.739 | 9.755 |
| 아릴 히드라진 (1단계 친핵체) | -40.93 | **-8.633** | -0.119 | 8.514 |
| **수마트립탄 (최종 생성물)** | **-50.88** | -8.610 | -0.473 | 8.137 |

![그림 3. MOPAC 23.2.5 (PM7 OPT, CHARGE=0) 생성열 및 HOMO/LUMO 에너지 준위 비교.](figures/fig3_mopac_energy_profile.png)

![그림 4. 수마트립탄 3D HOMO 및 LUMO 분자 오비탈 표면 (MOPAC PM7 GRAPHF + Jmol 렌더링; 두 색은 전자밀도가 아니라 파동함수의 반대 위상을 나타냄).](figures/fig5_sumatriptan_homo_lumo.png)

- 아릴 히드라진의 HOMO(`-8.633 eV`)가 알데히드(`-9.016 eV`)보다 높아, 1단계에서 아릴 히드라진이 전자 공여체(친핵체)로 작용하는 반응 방향과 부합한다.
- 최종 생성물 수마트립탄의 생성열(`-50.88 kcal/mol`)이 두 출발물질보다 낮고, 인돌 방향족 고리 형성으로 HOMO–LUMO 간격이 `8.137 eV`로 줄어들어 열역학적 안정화가 확인된다. *(참고: 오비탈 시각화 시 두 색은 전자밀도가 아니라 파동함수의 반대 위상을 나타낸다.)*

### 5.2 녹는점·끓는점 기반 물질 상태 분석 (1 atm 기준)

표 6. 주요 용매·시약·생성물의 물성 및 반응 온도 대비 상(phase) 판정

| 물질 (CAS / PubChem CID) | 녹는점 (°C) | 끓는점 (°C) | 예측 반응 온도에서의 상태 및 실무 주의 |
| :--- | :---: | :---: | :--- |
| 에탄올 (`64-17-5` / CID 702) | -114.1 | 78.37 | 1단계 16.49 °C에서 안정적 **액체** |
| 염산 (`7647-01-0` / CID 313) | -114.2 | -85.05 | 무수 상태는 **기체** → 에탄올/수용액(conc. HCl) 형태 투입 필수 |
| 아세토니트릴 (`75-05-8` / CID 6342) | -45.7 | 81.60 | 2단계 41.67 °C에서 **액체** 유지 |
| 포름산 (`64-18-6` / CID 284) | 8.4 | 100.80 | 2단계에서 **액체** 산 촉매 겸 용매 |
| 아세트산 (`64-19-7` / CID 176) | 16.6 | 117.90 | 2단계에서 **액체** *(단, 16.6 °C 이하 냉각 시 고체화 주의)* |
| 수마트립탄 (`103628-46-2` / CID 5358) | 169.5 | - | 반응 온도에서 **고체** → 용매 용해 및 결정화 정제 적합 |

![그림 5. 주요 용매·시약의 액체 상태 범위(녹는점~끓는점)와 ASKCOS 예측 반응 온도 비교.](figures/fig4_bp_mp_phase_chart.png)

### 5.3 3차원 CPK(공간 채움) 모형 기반 반응물 입체 접근성 분석

![그림 6. 출발물질 2종 및 생성물 수마트립탄의 3차원 CPK 공간 채움 모형 (Jmol 렌더링).](figures/fig6_3d_cpk_accessibility.png)

- 1단계 친전자체인 4-(디메틸아미노)부탄알의 말단 카보닐 탄소(C=O)는 부피 큰 인접 치환기가 없어 입체적으로 열려 있으며, 친핵체인 아릴 히드라진의 말단 `-NH₂` 기 역시 벤젠 고리로부터 바깥쪽으로 노출되어 접근성이 높다.
- 이는 1단계 히드라존 형성의 높은 정책 확률(`0.9232`) 및 온화한 반응 온도(`16.49 °C`)와 구조적으로 부합한다.

---

## 6. AI 모델 성능·한계 요약 및 결론

표 7. 지정 모델 6종 실행 현황 및 한계 정리

| 역할 | 모델 | 저장소 | 실행 여부 | 주요 한계 및 관찰 |
| :--- | :--- | :--- | :---: | :--- |
| 경로 | AiZynthFinder | `MolecularAI/aizynthfinder` | 실행 완료 | 정책 확률은 수율이 아니며, 2단계 Fischer 인돌 확률이 낮게(`0.0142`) 평가됨 |
| 경로 | SynthEx | `schwallergroup/synthex` | 자동실패 + RouteJSON 검증 완료 | Solar 자동 실행은 2단계 `map [13,14]` 재호출로 중단; 고리 유지 측쇄 2단계 `RouteJSON`(`C15–N16`, `S3–N2`)은 `valid routejson-1.0` 렌더링 성공 |
| 조건 | ASKCOS | `mlpds_mit/askcosv2/context_recommender` | 실행 완료 | 온도 제공은 우수하나, 2단계 1위에서 필수 산 촉매가 누락됨 |
| 조건 | Parrot | `wangxr0526/Parrot` | 실행 완료 | 산 촉매·용매 추천은 우수하나 공개 USPTO 설정에서 온도를 예측하지 않음 |
| 수율 | Yield-BERT | `rxn4chemistry/rxn_yields` | 실행 완료 | Buchwald–Hartwig 학습 범위 밖 반응에도 숫자를 출력하므로 적용 판정 필수 |
| 수율 | DRFP | `reymond-group/drfp` | 실행 완료 | 반응 지문 인코더이며, 조건 성분 없는 비학습 반응군에는 수율 회귀 적용 불가 |

**결론**: 6개 모델과 양자·물성 분석을 종합한 결과, 수마트립탄은 **1단계(에탄올 + 산 촉매, ~16.5 °C, 히드라존 형성) → 2단계(포름산/아세트산 또는 ZnCl₂, ~42–56 °C, Fischer 인돌 합성)**의 2단계 경로가 가장 합리적이다. 다만 AI 예측 결과는 실험 검증이나 실제 수율을 보장하지 않으므로, 실제 합성 전 소규모 실험 검증이 필요하다.


### 6.1 기말 프로젝트 규칙 및 요구사항 준수 자체 점검표 (`basic-ai-drug-lab` 감사 패턴 적용)

표 8. 필수 요구사항 및 해석 규칙 준수 점검

| 점검 항목 | 적용 내용 | 판정 |
| :--- | :--- | :---: |
| 6개 지정 모델 출처·실행/실패 기록 | AiZynthFinder·ASKCOS·Parrot·Yield-BERT·DRFP 실행 완료, SynthEx 실패 manifest 보존 | **준수** |
| 구조 이미지 포함 가독성 | RDKit 2D 구조 그림(`fig1_sumatriptan_molecules.png`) 삽입 | **준수** |
| 수율 적용 범위(Applicability Domain) 판정 | Buchwald–Hartwig 범위 밖 반응으로 판정해 진단값과 분리, 보고 수율 '미평가' 처리 | **준수** |
| 모델 간 점수 직접 우열 비교 금지 | ASKCOS와 Parrot 점수를 분리 표기하고 용매·촉매 타당성으로 비교 | **준수** |
| 가산점 추가 분석 반영 | MOPAC PM7 양자 계산(HOMO/LUMO·생성열) 및 BP/MP 물질 상태 분석 포함 | **준수** |
| 과장 해석 금지 | 모델 출력을 실험 검증·실제 수율과 구분하고 한계 명시 | **준수** |

---

## 7. 참고문헌 (References)

1. Genheden, S., Thakkar, A., Chadimová, V., Reymond, J.-L., Engkvist, O., & Bjerrum, E. (2020). AiZynthFinder: a fast, robust and flexible open-source software for retrosynthetic planning. *Journal of Cheminformatics*, 12(1), 70. (GitHub: https://github.com/MolecularAI/aizynthfinder)
2. Schwaller Group. SynthEx (submission branch): LLM-assisted retrosynthetic planning framework. (GitHub: https://github.com/schwallergroup/synthex/tree/submission)
3. Gao, H., Struble, T. J., Coley, C. W., Wang, Y., Green, W. H., & Jensen, K. F. (2018). Using machine learning to predict suitable conditions for organic reactions. *ACS Central Science*, 4(11), 1465–1476. (ASKCOS Context Recommender: https://gitlab.com/mlpds_mit/askcosv2/context_recommender)
4. Wang, X., et al. (2023). Generic interpretable reaction condition predictions with open reaction condition datasets and unsupervised learning of reaction centre (Parrot). *Research*, 6, 0231. (GitHub: https://github.com/wangxr0526/Parrot)
5. Schwaller, P., Vaucher, A. C., Laino, T., & Reymond, J.-L. (2021). Prediction of chemical reaction yields using deep learning (Yield-BERT / `rxn_yields`). *Machine Learning: Science and Technology*, 2(1), 015016. (GitHub: https://github.com/rxn4chemistry/rxn_yields)
6. Probst, D., Schwaller, P., & Reymond, J.-L. (2022). Reaction classification and yield prediction using the differential reaction fingerprint DRFP. *Digital Discovery*, 1(2), 91–97. (GitHub: https://github.com/reymond-group/drfp)
7. Stewart, J. J. P. (2013). Optimization of parameters for semiempirical methods VI: more modifications to the NDDO approximations and re-optimization of parameters (PM7, MOPAC). *Journal of Molecular Modeling*, 19(1), 1–32.
8. National Center for Biotechnology Information (NCBI). PubChem Compound Database — Sumatriptan (CID 5358), Ethanol (CID 702), Acetonitrile (CID 6342), Formic acid (CID 284), Acetic acid (CID 176), Hydrochloric acid (CID 313). https://pubchem.ncbi.nlm.nih.gov/
