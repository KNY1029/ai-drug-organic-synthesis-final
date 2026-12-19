# 수마트립탄(Sumatriptan)의 다중 AI 모델 기반 합성 경로·조건·수율 예측 및 물리화학적 타당성 분석

*6종 합성 예측 모델(AiZynthFinder · SynthEx · ASKCOS · Parrot · Yield-BERT · DRFP)과 양자·물성 보조 검증 통합 (CAS 103628-46-2 · SMILES CN(C)CCc1c[nH]c2ccc(CS(=O)(=O)NC)cc12 · MW 295.41 Da)*

본 보고서는 편두통 치료제 수마트립탄(Sumatriptan)을 대상으로 역합성 경로 탐색(AiZynthFinder, SynthEx), 반응 조건 추론(ASKCOS Context Recommender, Parrot), 수율 예측 및 적용 범위 판정(Yield-BERT, DRFP)을 통합 수행하고, 반경험적 양자 계산(MOPAC PM7)과 순물질 상전이 물성 및 3차원 공간 채움(CPK) 시각화로 화학적 타당성과 한계를 검증하였다. 후보 물질은 수업 실습 예시 5종을 제외한 FDA 승인 약물 8종을 동일 조건(USPTO 정책 + ZINC 재고, 15초 탐색)으로 스크리닝하여 다단계 경로 형성 여부와 구조 가독성을 기준으로 선정하였다.

AiZynthFinder는 ZINC 기본 재고에 존재하는 두 출발물질로부터 히드라존 형성(정책 확률 0.9232)과 Fischer 인돌 고리화(정책 확률 0.0142)를 거치는 2단계 경로(route score = 0.9940)를 제안하였다. 1단계 조건에서는 ASKCOS(에탄올, 16.49 °C)와 Parrot(에탄올 + 염산)이 용매에서 일치하였고, 2단계에서는 Parrot의 브뢴스테드 산(포름산·아세트산)과 ASKCOS 3위의 루이스 산 후보(염화아연, 56.03 °C)가 보완적으로 도출된 반면 ASKCOS 1위(아세토니트릴 단독)에서는 산 성분이 누락되었다. Yield-BERT와 DRFP는 두 단계 모두 Buchwald–Hartwig 학습 범위 밖 반응이므로 원시 출력(34.91%, 28.67%)을 진단값으로만 보존하고 보고 수율은 '미평가'로 판정하였다. 모든 모델 출력은 계산상 가설이며 실제 실험 수율이나 공정 최적화를 대체하지 않는다.

## 1. 후보 약물 스크리닝 및 대상 물질 선정

수업 실습에서 다룬 예시 물질(아스피린, 프로프라놀롤, 아세트아미노펜, 벤조카인, 카페인)을 제외하고 분자량 200–480 Da 범위의 승인 약물 8종을 대상으로 AiZynthFinder 1차 스크리닝을 수행하였다. ZINC 기본 재고 미포함 여부, 2–3단계 역합성 해결 가능성, 입체중심 수 및 주요 작용기 구성을 기준으로 Tier A–C 등급을 부여하였다.

표 1. 승인 약물 8종 1차 역합성 스크리닝 및 Tier 등급화 요약 (전체 8종; 원본 기록: results/sumatriptan/raw/candidate_screening.json).

| Tier | 후보 약물 (분류) | MW (Da) / 입체중심 | ZINC 재고 | 탐색 결과 (해결 경로 / 단계) | 선정 판정 및 사유 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| Tier A | 수마트립탄 (편두통) | 295.4 / 0 | 없음 | 해결 (7개 / 2–3단계) | 최종 선정 (전 기준 충족·문헌 대조 명확) |
| Tier B | 모다피닐 (기면증) | 273.4 / 1 | 없음 | 해결 (2개 / 3, 5단계) | 유망 대안 (탈보호·산화 우회 템플릿 포함) |
| Tier B | 도네페질 (알츠하이머) | 379.5 / 1 | 없음 | 해결 (24개 / 1–4단계) | 유망 대안 (최상위 1단계·Boc 보호기 혼재) |
| Tier C | 플루르비프로펜 (소염진통) | 244.3 / 1 | 없음 | 해결 (2개 / 4단계) | 보류 (4단계 경로만 해결) |
| Tier C | 실데나필 (PDE5 억제) | 474.6 / 0 | 없음 | 해결 (2개 / 4단계) | 보류 (분자량 450 Da 초과·4단계) |
| Tier C | 셀레콕시브 (소염진통) | 381.4 / 0 | 없음 | 해결 (27개 / 1단계) | 제외 (다단계 경로 미형성) |
| Tier C | 리도카인 (국소마취) | 234.3 / 0 | 있음 | 해결 (38개 / 1단계) | 제외 (목표 분자가 ZINC 재고에 기등록) |
| Tier C | 이부프로펜 (소염진통) | 206.3 / 1 | 없음 | 미해결 (0개) | 제외 (15초 탐색 시간 내 미해결) |

수마트립탄은 목표 분자가 ZINC 재고에 없어 실제 다단계 역합성 탐색이 요구되며, 입체중심이 0개이고 분자량(295.41 Da)이 적정해 2D 경로도와 3D 양자·입체 구조 해석이 명확하다. 또한 인돌 고리, 3차 지방족 아민, 설폰아마이드를 한 분자 안에 모두 포함하고 있어 단계별 결합 형성 메커니즘과 문헌 공정(Fischer 인돌 합성) 대조에 적합하다 [10, 11].

## 2. 역합성 경로 탐색 및 실패 원인 분석

### 2.1. AiZynthFinder 채택 경로 및 전자 이동 메커니즘

AiZynthFinder [1] 탐색 결과 총 7개의 해결 경로가 도출되었으며, 이 중 모든 출발물질이 ZINC 기본 재고에 존재하고 결합 절단 논리가 명확한 2단계 경로(Route #2, route score = 0.9940)를 주 경로로 채택하였다. 표 2와 그림 1은 정방향 합성 순서로 정리한 단계별 반응과 구조이고, 그림 2는 각 단계의 핵심 전자 이동 메커니즘을 나타낸다.

표 2. AiZynthFinder 채택 2단계 정방향 합성 경로 요약 (채택 Route #2 전 단계; 원본 기록: results/sumatriptan/raw/route_reactions.json).

| 단계 | 정방향 반응 요약 | 화학적 반응 유형 | 정책 확률 | 출발물질 재고 출처 |
| :---: | :--- | :--- | :---: | :--- |
| 1단계 | 4-(디메틸아미노)부탄알 + 아릴 히드라진 → 히드라존 중간체 | 히드라존 축합 형성 | 0.9232 | 두 출발물질 모두 ZINC |
| 2단계 | 히드라존 중간체 → 수마트립탄 | Fischer 인돌 고리화 | 0.0142 | 1단계 생성물 (중간체) |

![그림 1. AiZynthFinder가 도출한 수마트립탄 2단계 정방향 합성 경로도 (route score = 0.9940; RDKit 고정 결합 길이 렌더링). 신규 형성되는 C=N 결합(1단계)과 인돌 고리(2단계)를 강조 표시하였다.](figures/fig1_sumatriptan_route.png)

AiZynthFinder 템플릿 메타데이터는 두 단계를 모두 `Unrecognized`로 기록하였으나, 원자 매핑과 결합 변화를 대조하면 각각 히드라존 축합과 Fischer 인돌 고리화에 해당한다. 경로 점수(0.9940)와 단계별 정책 확률(0.9232, 0.0142)은 몬테카를로 트리 탐색(MCTS)의 우선순위 지표일 뿐 실제 수율이나 실험 성공 확률을 뜻하지 않는다.

![그림 2. 수마트립탄 2단계 경로의 핵심 전자 이동 메커니즘. (A) 1단계 말단 히드라진 질소의 카보닐 친핵 첨가(화살표 2개) 및 탈수 축합, (B) 2단계 엔히드라진 중간체의 [3,3]-시그마트로피 자리옮김(3중 동시 화살표) 및 인돌 고리화.](figures/fig1b_sumatriptan_mechanism.png)

1단계에서는 아릴 히드라진 말단 `-NH₂` 비공유전자쌍이 알데히드 카보닐 탄소를 친핵 공격한 뒤 양성자 이동과 물(`H₂O`) 이탈을 거쳐 `C=N` 이중결합을 형성한다. 2단계에서는 산 촉매 하에 히드라존이 엔히드라진으로 호변이성질화한 뒤 `[3,3]`-시그마트로피 자리옮김으로 신규 방향족 `C–C` 결합 형성과 `N–N` 결합 절단이 동시에 일어나고, 고리화 및 암모니아(`NH₃`) 이탈로 인돌 골격이 완성된다. 실제 산업 문헌 공정도 Fischer 인돌 고리화를 핵심 단계로 사용하나, 불안정한 유리 알데히드 대신 아세탈 전구체와 에틸 폴리인산(20–25 °C)을 사용한다는 점에서 본 모델 제안과 세부 전구체·조건에 차이가 있다 [10, 11].

### 2.2. SynthEx 실행 분석: 자동 추론 실패 진단 및 구조 편집 검증

LLM 기반 역합성 에이전트 SynthEx [2]에 대해서는 Windows 체크포인트 줄바꿈(CRLF/LF) 해시 불일치 버그를 수정한 뒤, Solar Pro 4 자동 추론(`synthex plan`)과 수동 구성한 `RouteJSON` 구조 편집 검증(`synthex route`)을 분리해 평가하였다.

Solar Pro 4 자동 추론(전략 3개, 최대 6단계, 제안 재시도 8회, Critic/Editor 수정 3회, 총 42회 LLM 호출)에서는 1단계(`S1`)에서 인돌–측쇄 간 `C–C` 단일결합(`break_bond(map_a=13, map_b=14)`) 절단에 성공해 2개 전구체(`frontier size 2`)를 생성하였다. 그러나 2단계(`S2`)에서 이미 두 분자로 분리되어 동일 분자 내 결합이 사라진 원자 쌍 `[13, 14]`에 대해 `break_bond`를 8회 연속 재호출하면서 `op map ids [13, 14] not in any frontier mol` 오류로 중단되었다. 또한 초기 전략 텍스트에서 수마트립탄의 인돌 골격을 벤즈이미다졸로 오인하는 구조 환각과, 내장 `break_bond` 연산자가 비정수 결합차수의 방향족 고리 절단(`map 11–12`)을 구조적으로 허용하지 않는 연산자 제약도 확인되었다.

반면 SynthEx 연산자 규칙(방향족 인돌 고리 유지, 고리 외 단일결합 절단)에 맞춰 정확한 원자 번호(`C15–N16`, `S3–N2`)를 지정한 별도 2단계 `RouteJSON`을 구성해 `synthex route validate` 및 `render`로 시험한 결과, `valid routejson-1.0` 스키마 검증과 전구체 렌더링(1단계 지방족 `C–N` 절단 → 디메틸아민 + 2-브로모에틸 인돌; 2단계 설폰아마이드 `S–N` 절단 → 메틸아민 + 설포닐 클로라이드)이 정상 실행되었다. 다만 해당 렌더링 산출물은 재고 종결(`solved: false`)까지 연결된 자동 탐색 경로가 아니므로, 자동 LLM 추론 실패와 구분되는 편집 엔진 작동 확인 자료로만 해석한다.

## 3. 반응 조건 추론 및 모델 간 교차 비교

채택된 2단계 정방향 반응 SMILES를 ASKCOS Context Recommender [3]와 Parrot [4]에 각각 입력해 상위 후보를 추출하였다. ASKCOS 점수는 개별 시약 확률의 곱이고 Parrot 점수는 빔 서치 로그 순위 점수여서 수치 크기를 직접 비교하지 않고, 제안된 화학종과 온도·역할 타당성을 중심으로 대조하였다.

표 3. ASKCOS와 Parrot의 단계별 상위 3개 합성 조건 후보 발췌 비교 (단계별 상위 3개 발췌; 전체 원본 출력: results/sumatriptan/raw/askcos_raw.json, results/sumatriptan/raw/parrot_raw.csv).

| 단계 | 순위 | ASKCOS 제안 성분 (예측 온도) | ASKCOS 점수 | Parrot 용매 / 시약 슬롯 | Parrot 점수 |
| :---: | :---: | :--- | :---: | :--- | :---: |
| 1단계 | 1위 | 에탄올 (CCO, 16.49 °C) | 0.1526 | 에탄올 (CCO) / 염산 (Cl) | -0.8354 |
| 1단계 | 2위 | 에탄올 + 물 (14.60 °C) | 0.0289 | 메탄올 (CO) / 염산 (Cl) | -1.8322 |
| 1단계 | 3위 | 에탄올 계열 용매 (-) | - | 에탄올 (CCO) / 없음 | -3.1367 |
| 2단계 | 1위 | 아세토니트릴 (CC#N, 41.67 °C, 산 누락) | 0.0541 | 포름산 (O=CO) / 없음 | -1.2470 |
| 2단계 | 2위 | 아세토니트릴 + 물 (36.60 °C) | 0.0153 | 아세트산 (CC(=O)O) / 없음 | -3.1380 |
| 2단계 | 3위 | 염화아연 (ZnCl₂, 56.03 °C) | 0.0118 | 메탄올 (CO) / 없음 | -3.8402 |

1단계 히드라존 형성에서는 두 모델 모두 1위 용매로 에탄올(`CCO`)을 일치하게 제시하였다. 에탄올은 극성 양성자성 용매로서 알데히드와 아릴 히드라진을 균일하게 용해하며, Parrot이 시약 슬롯에 추가한 염산(`HCl`)은 카보닐 산소 양성자화를 통해 친핵 첨가와 탈수를 촉진하는 산 촉매 후보로 부합한다.

![그림 3. 1·2단계에서 ASKCOS와 Parrot이 상위권으로 제안한 주요 용매 및 산 촉매 후보의 2D 화학 구조 비교.](figures/fig2_conditions_structures.png)

2단계 Fischer 인돌 고리화는 엔히드라진 형성과 `[3,3]`-자리옮김을 촉진하기 위해 브뢴스테드 산 또는 루이스 산 조건이 요구된다 [11]. Parrot은 브뢴스테드 산 겸 용매인 포름산(1위)과 아세트산(2위)을 일관되게 제시하였고, ASKCOS는 3위에서 루이스 산 후보인 염화아연(`ZnCl₂`, 56.03 °C)을 포함하였다. 반면 ASKCOS 1·2위(아세토니트릴 단독 또는 물 혼합)에는 산 성분이 빠져 있어 단독 조건으로는 고리화 진행을 기대하기 어렵다. 한편 Parrot의 공개 USPTO 설정은 반응 온도를 출력하지 않고 ASKCOS는 성분의 역할(용매·촉매) 라벨을 구분하지 않으므로 두 모델을 상호 보완적으로 읽어야 한다.

## 4. 수율 예측 및 적용 범위(Applicability Domain) 판정

단계별 반응 SMILES에 대해 Yield-BERT(`rxn_yields`) [5] 추론과 DRFP [6] 반응 지문 인코딩을 수행하고, 모델 학습 반응군과의 일치 여부 및 조건 성분 포함 여부에 따라 적용 가능성을 판정하였다.

표 4. 단계별 Yield-BERT 진단 출력, DRFP 활성 비트 수 및 수율 적용 판정 (전 단계 요약; 원본 기록: results/sumatriptan/raw/yieldbert_route_results.json, results/sumatriptan/raw/drfp_route_results.json).

| 단계 (반응 유형) | Yield-BERT 표준화 출력 | 역변환 진단값 (%) | DRFP 활성 비트 | 학습 범위 일치 | 최종 보고 수율 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 1단계 (히드라존 형성) | +0.080859 | 34.91 | 35 / 2048 | 아니오 (범위 밖) | 미평가 |
| 2단계 (Fischer 인돌) | -0.148704 | 28.67 | 69 / 2048 | 아니오 (범위 밖) | 미평가 |

사용한 Yield-BERT 체크포인트(`buchwald_hartwig/FullCV_01_split_2768`)는 팔라듐 촉매 Buchwald–Hartwig 아릴 `C–N` 교차결합 데이터(평균 32.71%, 표준편차 27.16%)로 학습된 회귀 모델이다. 수마트립탄의 두 단계는 히드라존 축합과 Fischer 인돌 고리화로서 반응 메커니즘이 전혀 다르고 촉매·리간드·염기 성분도 입력에 포함되지 않으므로, 역변환 수치(34.91%, 28.67%)는 외삽 진단값으로만 기록하고 보고 수율이나 누적 수율 계산에는 사용하지 않았다. DRFP 역시 2048비트 차분 반응 지문 생성기 자체이며 본 반응군에 검증된 조건 포함 회귀기가 없으므로 동일하게 '미평가'로 판정하였다.

## 5. 물리화학적 및 3차원 구조 보조 분석

### 5.1. MOPAC PM7 반경험적 양자 계산 및 분자 오비탈

출발물질 2종과 생성물 수마트립탄의 중성 고립 분자 구조에 대해 MOPAC 23.2.5 [7] `PM7 OPT GRAPHF CHARGE=0` 계산을 수행하였으며 세 작업 모두 정상 종료(`JOB ENDED NORMALLY`)되었다.

표 5. MOPAC 23.2.5 PM7 기체상 중성 단일 분자 계산 요약 (전체 3종; 원본 기록: results/sumatriptan/raw/mopac_summary.json).

| 분자 (역할) | 생성열 (kcal/mol) | HOMO (eV) | LUMO (eV) | HOMO–LUMO 간격 (eV) | 쌍극자 모멘트 (D) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 4-(디메틸아미노)부탄알 (1단계 알데히드) | -44.04 | -9.016 | +0.739 | 9.755 | 2.66 |
| 아릴 히드라진 (1단계 친핵체) | -40.93 | -8.633 | -0.119 | 8.514 | 4.86 |
| 수마트립탄 (최종 생성물) | -50.88 | -8.610 | -0.473 | 8.137 | 4.94 |

1단계 출발물질 중 아릴 히드라진의 HOMO 에너지(-8.633 eV)는 알데히드(-9.016 eV)보다 0.383 eV 높게 계산되어, 히드라진 질소가 전자 공여체(친핵체)로 작용하는 정성적 방향성과 부합한다. 다만 기체상 단분자 궤도 에너지 비교만으로 용액 내 활성화 장벽이나 반응 속도를 정량 입증할 수는 없으며, 원소 조성이 서로 다른 개별 분자의 생성열(-44.04, -40.93, -50.88 kcal/mol)은 탈수·탈암모니아 부산물(`H₂O`, `NH₃`)을 포함한 균형 반응식이 아니므로 직접적인 반응열을 뜻하지 않는다(그림 4).

![그림 4. MOPAC 23.2.5 PM7 기체상 중성 분자의 계산 생성열(좌) 및 HOMO·LUMO 에너지 준위(우). 서로 다른 조성 분자의 생성열 차이는 반응열을 직접 나타내지 않는다.](figures/fig3_mopac_energy_profile.png)

Jmol로 렌더링한 수마트립탄의 3차원 경계 분자 오비탈 표면(그림 5)에서 HOMO(-8.610 eV)는 인돌 방향족 π-전자계와 측쇄 3차 아민 비공유전자쌍 주위에 걸쳐 분포하며, LUMO(-0.473 eV)는 인돌 고리의 반결합성 π* 마디 구조를 보인다. 표면에 표시된 빨강과 파랑 두 색은 전자밀도의 과부족이나 양·음전하가 아니라 파동함수의 반대 부호(위상)를 나타낸다.

![그림 5. 수마트립탄의 3차원 HOMO(-8.610 eV) 및 LUMO(-0.473 eV) 등위면 시각화 (MOPAC PM7 GRAPHF + Jmol 렌더링, 시점 y 45°, x 20°; 빨강·파랑은 파동함수의 반대 위상).](figures/fig5_sumatriptan_homo_lumo.png)

### 5.2. 순물질 상전이 물성 기반 반응 온도 상태 점검

ASKCOS가 제시한 반응 온도(1단계 16.49 °C, 2단계 41.67 °C 및 56.03 °C)에서 주요 용매와 시약이 기화하거나 고체화되어 반응 진행을 저해하는지 점검하기 위해 1 atm 기준 순물질 녹는점·끓는점 자료를 대조하였다 [8, 12].

표 6. 주요 용매·시약·생성물의 1 atm 순물질 녹는점·끓는점 및 예측 온도 상태 점검 (원본 기록: results/sumatriptan/raw/bp_mp_state_analysis.json).

| 물질 (CAS / PubChem CID) | 녹는점 (°C) | 끓는점 (°C) | 예측 온도 대비 순물질 상 및 실험 취급 주의 |
| :--- | :---: | :---: | :--- |
| 에탄올 (64-17-5 / CID 702) | -114.1 | 78.37 | 1단계 16.49 °C에서 안정적 액체 범위 유지 |
| 염산 (7647-01-0 / CID 313) | -114.2 | -85.05 | 무수 염화수소는 기체 → 에탄올성 HCl 또는 진한 염산 수용액 투입 |
| 아세토니트릴 (75-05-8 / CID 6342) | -45.7 | 81.60 | 2단계 41.67 °C에서 끓는점 미만의 액체 유지 |
| 포름산 (64-18-6 / CID 284) | 8.4 | 100.80 | 2단계 온도 구간에서 액체 산 매질로 사용 가능 |
| 아세트산 (64-19-7 / CID 176) | 16.6 | 117.90 | 2단계 가온 시 액체이나 16.6 °C 이하 냉각 시 빙초산 고체화 주의 |
| 수마트립탄 (103628-46-2 / CID 5358) | 169.5 | - | 순물질은 고융점 고체; 실제 반응액 내 용해·석출은 혼합 조성에 의존 |

그림 6에서 보듯 에탄올, 아세토니트릴, 포름산, 아세트산은 각 단계의 예측 온도 구간에서 모두 끓는점 아래의 액체 범위에 놓여 급격한 휘발 손실 위험이 낮다. 반면 Parrot이 `Cl`로 출력한 염화수소는 무수 순물질 기준 끓는점이 -85.05 °C인 기체이므로 실제 실험에서는 용액 형태(수용액 또는 에탄올 용액)로 계량·투입해야 하며, 아세트산은 겨울철 실온(16.6 °C 이하)에서 응고될 수 있어 사전 액화 확인이 필요하다.

![그림 6. 주요 용매 및 시약의 1 atm 순물질 액체 범위(녹는점~끓는점)와 ASKCOS 예측 반응 온도 비교.](figures/fig4_bp_mp_phase_chart.png)

### 5.3. 3차원 CPK(공간 채움) 모형 기반 반응 중심 입체 구조 점검

MOPAC PM7으로 최적화된 기체상 단일 최저에너지 구조를 Jmol `spacefill 100%`와 `rotate best` 시점으로 렌더링하여 출발물질 반응 중심 주위의 반데르발스 부피 가려짐을 정성적으로 확인하였다(그림 7). 1단계 친전자체인 4-(디메틸아미노)부탄알의 말단 포밀기(`-CH=O`)와 친핵체인 아릴 히드라진의 말단 `-NH₂` 기는 모두 사슬 또는 파라(para) 치환 방향족 고리의 외측 말단에 위치해 인접 치환기에 의한 심각한 입체 차폐가 관찰되지 않는다. 다만 이는 기체상 단일 형태(conformer)에 대한 시각적 점검이므로, 실제 용액 내 사슬 회전 분포나 전이상태 입체 에너지를 단독으로 입증하지는 않는다.

![그림 7. 출발물질 2종과 수마트립탄의 3차원 CPK 반데르발스 공간 채움 모형 (MOPAC PM7 최적화 구조, Jmol rotate best 시점).](figures/fig6_3d_cpk_accessibility.png)

## 6. AI 모델 성능·한계 종합 및 자체 점검

여섯 개 지정 모델의 실행 결과와 로컬 버전·환경 기록(`results/sumatriptan/raw/model_versions.json`)을 종합하면 표 7과 같다. AiZynthFinder(v4.4.1, 커밋 `21ff546d`), ASKCOS(`askcos-context-recommender:1.0-cpu`), Parrot(커밋 `0fb23255`), Yield-BERT(`rxn-yields 0.0.1`, 커밋 `d9e6b87c`), DRFP(`0.1.dev1+gf3b713446`), SynthEx(`0.1.0`, 커밋 `e4ff392e+dirty`)의 체크아웃 및 컨테이너 식별자를 모두 대조하여 재현 근거를 남겼다.

표 7. 지정 6종 모델의 실행 상태, 도출 정보 및 핵심 한계 요약 (전체 6종; 상세 버전 기록: results/sumatriptan/raw/model_versions.json).

| 역할 | 모델명 (버전 / 환경) | 실행 상태 | 핵심 도출 결과 및 확인된 한계 |
| :--- | :--- | :---: | :--- |
| 경로 | AiZynthFinder (4.4.1) | 실행 완료 | ZINC 재고 기반 2단계 Fischer 인돌 경로 도출; 정책 확률은 수율이 아니며 라벨 미분류 |
| 경로 | SynthEx (0.1.0 / Solar) | 자동실패·편집검증 | 42회 자동 호출은 2단계 `map [13,14]` 중복 절단·구조 오인으로 실패; 별도 측쇄 RouteJSON은 렌더링 통과(`solved: false`) |
| 조건 | ASKCOS (1.0-cpu Docker) | 실행 완료 | 단계별 성분과 온도(°C) 제시; 역할 미구분 및 2단계 1위 후보에서 필수 산 촉매 누락 |
| 조건 | Parrot (USPTO CPU) | 실행 완료 | 1단계 에탄올+HCl, 2단계 포름산·아세트산 등 타당한 산 조건 제시; 공개 설정상 온도 미출력 |
| 수율 | Yield-BERT (FullCV_01) | 실행 완료 | 역변환 진단값(34.91%, 28.67%) 산출; Buchwald–Hartwig 범위 밖이므로 보고 수율 미평가 |
| 수율 | DRFP (2048-bit) | 실행 완료 | 단계별 차분 반응 지문(35, 69 활성 비트) 생성; 조건 포함 학습 회귀 범위 밖으로 수율 미평가 |

종합하면, 수마트립탄 합성에 대해 다중 AI 모델은 **1단계 에탄올 매질 내 산 촉매 히드라존 형성(약 16.5 °C 후보) → 2단계 브뢴스테드 산(포름산·아세트산) 또는 루이스 산(ZnCl₂) 조건의 Fischer 인돌 고리화**라는 일관된 화학적 골격을 제시하였다. 그러나 단일 모델만으로는 산 촉매 누락(ASKCOS 2단계 1위), 온도 미제공(Parrot), 방향족 고리 편집 불가 및 원자 번호 추적 오류(SynthEx), 학습 범위 밖 외삽(Yield-BERT·DRFP) 등 뚜렷한 한계가 존재하므로, 교차 검증과 문헌 공정(아세탈 전구체·에틸 폴리인산 조건 [10]) 대조 및 실험적 검증이 필수적이다.

### 6.1. 기말 프로젝트 요구사항 및 규칙 준수 자체 점검

표 8. 기말 프로젝트 공지 요구사항 및 공통 보고서 품질 규칙 준수 점검표.

| 점검 항목 | 본 보고서 및 저장소 반영 내용 | 판정 |
| :--- | :--- | :---: |
| 지정 6종 모델 출처·실행·버전 기록 | 6종 전체 GitHub/GitLab 출처, 로컬 커밋·컨테이너 해시 및 실패 로그 보존 | 준수 |
| 구조·메커니즘·3D 시각화 가독성 | 고해상도(300 DPI) 그림 7종(2D 경로·곡선 화살표·조건·MOPAC·3D MO·상전이·3D CPK) 삽입 | 준수 |
| 수율 모델 적용 범위(AD) 엄수 | Buchwald–Hartwig 학습 범위 밖 반응으로 판정해 진단값과 분리하고 '미평가'로 기록 | 준수 |
| 모델 점수 직접 비교·과장 해석 금지 | 모델 간 점수 우열 비교 배제, 단분자 생성열과 반응열 구분 및 미검증 한계 명시 | 준수 |
| 서식·분량·부분 발췌 출처 규칙 | 본문 11pt, 학술지 3선 표(6열 이하), 참고문헌 포함 20쪽 이하, 표 캡션 원본 경로 명시 | 준수 |

## 7. 참고문헌 (References)

1. Genheden, S., Thakkar, A., Chadimová, V., Reymond, J.-L., Engkvist, O., & Bjerrum, E. (2020). AiZynthFinder: a fast, robust and flexible open-source software for retrosynthetic planning. *Journal of Cheminformatics*, 12(1), 70. https://github.com/MolecularAI/aizynthfinder
2. Schwaller Group. SynthEx (submission branch): LLM-assisted retrosynthetic planning framework. https://github.com/schwallergroup/synthex/tree/submission
3. Gao, H., Struble, T. J., Coley, C. W., Wang, Y., Green, W. H., & Jensen, K. F. (2018). Using machine learning to predict suitable conditions for organic reactions. *ACS Central Science*, 4(11), 1465–1476. https://gitlab.com/mlpds_mit/askcosv2/context_recommender
4. Wang, X., Hsieh, C.-Y., Yin, X., Wang, J.,chen, Y., Deng, Y., Jiang, D., & Hou, T. (2023). Generic interpretable reaction condition predictions with open reaction condition datasets and unsupervised learning of reaction centre (Parrot). *Research*, 6, 0231. https://github.com/wangxr0526/Parrot
5. Schwaller, P., Vaucher, A. C., Laino, T., & Reymond, J.-L. (2021). Prediction of chemical reaction yields using deep learning (Yield-BERT / rxn_yields). *Machine Learning: Science and Technology*, 2(1), 015016. https://github.com/rxn4chemistry/rxn_yields
6. Probst, D., Schwaller, P., & Reymond, J.-L. (2022). Reaction classification and yield prediction using the differential reaction fingerprint DRFP. *Digital Discovery*, 1(2), 91–97. https://github.com/reymond-group/drfp
7. Stewart, J. J. P. (2013). Optimization of parameters for semiempirical methods VI: more modifications to the NDDO approximations and re-optimization of parameters (PM7, MOPAC). *Journal of Molecular Modeling*, 19(1), 1–32.
8. National Center for Biotechnology Information (NCBI). PubChem Compound Database — Sumatriptan (CID 5358), Ethanol (CID 702), Acetonitrile (CID 6342), Formic acid (CID 284), Acetic acid (CID 176), Hydrochloric acid (CID 313). https://pubchem.ncbi.nlm.nih.gov/
9. Muddasani, P. R., Konakanchi, D., & Chowdary, N. V. (2006). Improved process for the preparation of high purity sumatriptan. Patent WO2006054311A2. https://patents.google.com/patent/WO2006054311A2/en
10. Inman, M., & Moody, C. J. (2013). Indole synthesis – something old, something new. *Chemical Science*, 4(1), 29–41. https://doi.org/10.1039/C2SC21185H
11. Rumble, J. R. (Ed.). *CRC Handbook of Chemistry and Physics*. CRC Press.
