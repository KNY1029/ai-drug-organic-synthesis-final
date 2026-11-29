# AI 신약 유기합성 프로젝트 및 수업 작업 인수인계

작성일: 2026-11-16 (Asia/Seoul)

이 문서는 새 세션에서 과제 배경과 지금까지의 작업 상태를 이어받기 위한 기록이다. 아래의 “완료/실패”는 파일 존재만으로 판단하지 않고 실제 실행 결과를 기준으로 쓴다.

## 새 세션에서 지켜야 할 사용자 선호

- 기존 환경이나 파일을 바꾸기 전에 실제 상태를 먼저 확인한다. 저장소 폴더가 있다는 이유만으로 설치 완료라고 하지 않는다.
- 오류가 나면 사용자가 물을 때까지 기다리지 말고, 로그·실행 결과에서 원인을 찾아 가능한 수정 후 재실행한다.
- 진행 상태를 물으면 현재 명령, 마지막 성공 단계, 오류, 다음 행동을 구체적으로 말한다. 자동 선제 메시지는 제품상 보장되지 않으므로, 세션 내 진행 시 commentary를 간결하게 자주 보낸다.
- 보고서와 경로 그림에는 SMILES만 넣지 않는다. RDKit으로 그린 분자 구조 이미지를 포함한다.
- 모델의 `solved`, 점수, 산출율 출력은 실험 검증이나 실제 수율과 같은 뜻으로 쓰지 않는다.
- GitHub 제출은 나중에 하기로 했으므로, 사용자가 다시 지시하기 전에는 업로드하지 않는다.
- 모델 설치는 처음 OpenCode/DeepSeek로 맡기려 했지만 실제 후속 확인은 Antigravity가 진행한 작업도 포함한다. OpenCode 기록만 보고 전체 설치 상태를 판단하지 않는다.

## 1. 기말 프로젝트 공식 요구사항

### 제출물

- GitHub repository: 물질 정보를 입력하면 합성경로를 예측하고 보고서를 작성하는 skill, 실행 코드, 예측 모델과 출처 정보를 포함한다.
- DOCX 보고서: 최대 20장, 합성경로·합성조건·산출율 정리.
- 교수님은 업로드된 skill을 Solar Pro 4로 실행해 재현할 예정. 보고서 문체나 품질이 부족하면 사람이 보고서를 직접 고치는 방식보다 skill 안의 프롬프트를 고쳐 개선한다.

### 지정된 모델 저장소

- 경로: AiZynthFinder https://github.com/MolecularAI/aizynthfinder, SyntheX https://github.com/schwallergroup/synthex/tree/submission
- 조건: ASKCOS Context Recommender https://gitlab.com/mlpds_mit/askcosv2/context_recommender, Parrot https://github.com/wangxr0526/Parrot
- 수율: rxn_yields https://github.com/rxn4chemistry/rxn_yields, DRFP https://github.com/reymond-group/drfp

### 평가와 보고서 내용

- 경로·조건·수율 정보의 다양성
- 반응물·중간체·생성물의 구조 그림을 포함한 가독성 높은 경로도
- skill 기반 재현성
- 가산점 후보: OpenCode/Pi/Feynman 등 harness 비교, MOPAC HOMO/LUMO, EPI Suite BP/MP, Discovery Studio Visualizer 반응물 접근성 분석
- 필수: 물질 선정 이유, 합성경로·조건·수율, 모델 성능과 한계, 예측 실패 분석

## 2. 수업 자료에서 전달된 방향

사용자가 설명한 `w0802_반응과_전자이동_개선_v2.pptx` 내용:

- MOPAC은 필수가 아니지만 HOMO/LUMO 등을 분석하면 도움이 된다.
- 여러 물질을 얕게 하는 것보다 한 물질을 깊게 설명한다.
- 모델 경로에 반응 메커니즘 설명을 추가한다.
- 수율과 안정성의 이유를 설명한다.
- 용매가 사용되면 용해, 이온 안정화 등 역할을 간단히 설명한다.

`w10_03_합성경로_탐색과_해석_개선_v7.pptx`에서 확인한 주요 사례는 프로프라놀롤이다. 문헌 경로 개요는 1-naphthol + epichlorohydrin으로 glycidyl ether를 만든 뒤 isopropylamine으로 epoxide 고리를 여는 2단계다. epichlorohydrin은 별도 공급처 stock이 필요할 수 있다.

`w801_작용기_구조와_이름_개선.pptx`는 작용기와 구조 명명 관련 수업 자료다.

## 3. MOPAC·Jmol·분자오비탈 실습 기록

- 물 분자 `water.mop` 계산 및 MOPAC 출력의 `JOB ENDED NORMALLY`, heat of formation 확인을 진행했다.
- `PM7 OPT GRAPHF`로 `water-mo.mgf` 생성, Jmol에서 `Open-water-HOMO.bat`로 HOMO를 띄우고 HOMO/LUMO를 전환하는 흐름을 사용했다.
- HOMO/LUMO 표면의 두 색은 전자밀도의 많고 적음이 아니라 파동함수의 반대 위상(phase)을 나타낸다.
- Jmol 설치 예시 경로: `C:\Users\DS\NY\software\Jmol-16.4.23-classroom-Windows-x64\Jmol-classroom`
- 수업별 파일 분리를 위해 사용자 지정 폴더 `D:\ai-drug-organic-synthesis\Jmol-classroom` 사용.
- methane 계산과 orbital 시각화 작업을 했다. XYZ는 좌표 위주라 orbital 데이터를 대신하지 못하며, 기존 script/MGF의 orbital 데이터와 구조가 맞는지 확인해야 한다.
- `ethyne_sp.spt` 같은 SPT는 구조 파일 XYZ가 아니라 Jmol script이며, 전자구름 표시 명령이 들어갈 수 있다. 수소를 추가하거나 XYZ만 바꿔도 예전 orbital surface가 남을 수 있으므로, 해당 구조로 MOPAC을 다시 계산하고 그 결과를 읽는 script를 사용한다.
- RDKit으로 aspirin, acetaminophen, benzocaine, caffeine SMILES를 각각 구조 파일로 변환했다.
- 파일 형식: `.mol`은 한 분자의 구조, `.sdf`/`.sd`는 SDF 계열 구조 및 속성, `.mop`은 MOPAC 입력, `.arc`는 MOPAC archive 출력.
- 약물 CHARGES 계산은 `MOPAC-CHARGES-practice\START-HERE.txt` 흐름을 기준으로 했다. `_1` 이름은 변환/전하 계산용 파일 구분에 사용했다. 결과는 `C:\Users\DS\mopac-class\drug-sdf0928` 아래로 모으길 원했다.
- 별도 pKa 계산 지시 키워드: `PM6 pKa CHARGE=0`; MOP 두 번째 줄 title로 계산 내용을 분명히 구분한다.

## 4. 프로젝트 폴더와 6개 모델 현재 상태

주 작업 폴더:

`C:\Users\DS\NY\ai-drug-organic-synthesis\ai-synthesis-project`

저장소 폴더 `repos\` 아래 AiZynthFinder, SyntheX-submission, context_recommender, Parrot, rxn_yields, drfp가 있다. conda 환경에는 `aizynth-course`, `parrot-env`, `rxn-yields-env`, `drfp-env` 등이 있다.

현재까지 실제 확인한 상태:

| 도구 | 설치/실행 확인 | 간단 테스트 |
|---|---|---|
| AiZynthFinder | 4.4.1 설치, ZINC stock 및 정책 파일 사용 | 아스피린·프로프라놀롤 retrosynthesis 성공 (`is_solved=true`) |
| SyntheX | CLI·오프라인 pipeline 설치됨. Gemini manuscript extras도 설치함. AiZynth asset config 연결 및 manifest 검증 통과 | 오프라인 replay demo PASS. 실시간 Gemini 전략 생성은 아직 성공 안 함(응답 timeout/503 등) |
| ASKCOS Context Recommender | Docker 이미지 빌드, `context_recommender` 컨테이너 실행, port 9901 | `/health` 200, `/api/v1/condition_cleaned` 테스트에서 조건 3개 반환 |
| Parrot | `parrot-env`, PyTorch 1.13.1, RDKit 등 및 모델 파일 존재 | `test_files/predicted_conditions.csv`에 입력 3개에 대한 조건 예측 결과 있음 |
| DRFP | `drfp-env`에 editable 설치 확인 | 테스트 reaction SMILES로 512차원 fingerprint pickle 생성 성공 |
| rxn_yields | `rxn-yields-env`와 학습 checkpoint 설치 | CPU 예측 성공. raw output을 학습 label 통계로 복원해 예측 수율 `36.640829%` 확인 |

따라서 “6개 모두 설치·최소 테스트가 끝났다”는 요약은 맞지만, 의미를 구분해야 한다. SyntheX만 실제 Gemini API 기반 예측이 미완료이고 오프라인 데모만 성공했다. Parrot의 기존 CSV는 실제 예측 결과지만, 사용자 대상 약물의 새로운 입력 예측은 아직 별도 수행해야 한다. AiZynthFinder 계산은 아스피린과 프로프라놀롤에 대해 됐다.

### AiZynthFinder 결과

- 결과 위치: `repos\AiZynthFinder\course-results`
- 아스피린: `is_solved=true`; 전체 실행의 solved route 수 36, HTML에서 저장된 solved tree 13개 표시. 대표적인 1단계 경로는 salicylic acid + acetic anhydride.
- 프로프라놀롤 입력: `CC(C)NCC(COC1=CC=CC2=CC=CC=C21)O`; `is_solved=true`, reported solved route 36, stored solved trees 33, 약 12.3초.
- 상위 제안은 1-naphthol + N-isopropyl azetidinol의 1단계 경로로, 강의 슬라이드의 2단계 문헌 경로와 다르다. stock/model proposal이지 실험 검증된 경로가 아니므로 차이를 해석해야 한다.
- 구조 그림: RDKit이 각 물질의 2D 구조를 SVG로 렌더링해 HTML에 내장했다. 사용자는 향후 보고서에도 그림을 반드시 원한다.
- 파일: `repos\AiZynthFinder\course-results\aspirin_pathway.html`, `propranolol_pathway.html`, `propranolol_all_routes.json`, `propranolol_top_route.json`, `슬라이드_대상물질_AiZynthFinder_결과.md`.

### rxn_yields의 CPU 테스트 원인과 결과

- RTX 4060은 있지만 기존 `rxn-yields-env`의 torch는 `1.13.1+cpu`라 CUDA 사용 불가.
- GPU는 사용자가 단지 가능성으로 질문했으며 필수 요청이 아니었다. 별도 GPU 환경 설치를 시도하다 wheel/conda가 멈춰 중단했고, 임시 `rxn-yields-gpu` 환경은 제거했다. 기존 CPU 환경은 유지.
- CPU 테스트가 처음 멈춘 원인은 Windows multiprocessing이 worker 160개를 만들며 `WaitForMultipleObjects` 63 handle 제한을 넘은 것.
- multiprocessing을 끈 뒤 구형 `simpletransformers`에서 `loss_fct` 미초기화 문제도 발견해 MSE loss를 설정했다. 그 뒤 실제 prediction 성공.
- 테스트 스크립트: `course-results\test_rxn_yields.py`; CUDA 확인 스크립트 `course-results\check_rxn_cuda.py`.
- 테스트 reaction `CC(=O)O.OCC>>CC(=O)OCC.O`에 대한 모델 출력은 `0.14472953975200653`이다.
- 이 checkpoint는 원래 수율(%)을 학습 데이터 평균·표준편차로 표준화해 학습한다. `FullCV_01`의 첫 2767개 학습행 기준 평균 `32.70961316731369`, 표본 표준편차 `27.162499161167496`을 사용한다.
- 복원식은 `예측 수율(%) = raw output × 학습 표준편차 + 학습 평균`이며, 위 입력의 복원값은 `36.640829169423725%`이다. raw output을 14.47%로 해석하거나 100을 곱하면 안 된다.
- `course-results\rxn_yields_label_stats.json`에 현재 확인된 Buchwald–Hartwig checkpoint별 label 통계를 저장했다. `course-results\test_rxn_yields.py`는 checkpoint 경로에서 통계 키를 자동 선택해 raw output과 복원 수율을 함께 출력한다.
- Suzuki–Miyaura와 USPTO checkpoint는 label scale 체계가 다를 수 있으므로, 별도 검증 전에는 Buchwald–Hartwig 복원 통계를 적용하지 않는다.

### 공통 테스트 결과 파일

`course-results\모델_간단_예측_테스트_결과.md`에 SyntheX/Parrot/DRFP/rxn_yields 테스트 요약이 있다. 과거 진행 로그 `opencode_install_progress.md`는 초기 상태라 최신 결과와 충돌할 수 있으므로, 위 현재 상태와 실제 파일을 우선한다.

## 5. SyntheX 상세와 미완료 실시간 Gemini 테스트

SyntheX 저장소:

`C:\Users\DS\NY\ai-drug-organic-synthesis\ai-synthesis-project\repos\SyntheX-submission`

- `.env`에 사용자가 직접 GEMINI_API_KEY를 입력했다. 키는 어떤 로그/문서에도 노출하지 않는다.
- `SYNTHEX_AIZYNTHFINDER_CONFIG`는 `repos\AiZynthFinder\config-course.yml`에 연결.
- SyntheX manifest 형식에 맞춘 `aizynth-external-assets.json`을 만들고 asset SHA 검증 통과: `valid synthex-config-1.0; 6 asset path(s) found`.
- `validate_assets.bat`은 현재 `set`으로 config와 manifest 경로를 환경에 설정하고 config validate를 실행한다. 다만 이 파일은 `.env`에서 API 키를 읽지는 않는다.
- `synthex[manuscript]` 추가 의존성을 `.venv`에 설치. `pyarrow` 최신 버전 충돌을 겪고 16.1.0으로 내렸다. 전체 SyntheX `.venv`는 의존성 변경된 상태라 추후 검증 필요.
- 실제 간단 입력으로 ethanol `CCO`를 시도했다. `gemini-3.7-flash`에서 strategy 단계 TimeoutError(120초), token usage 0.
- 최신 재확인에서 최소 direct generation도 `gemini-2.5-flash`는 404(신규 사용자 unavailable), `gemini-3.8-flash`와 `gemini-flash-latest`는 504 `DEADLINE_EXCEEDED`를 반환했다. 따라서 SyntheX 프롬프트나 AiZynth asset보다 Gemini 모델 제공/백엔드 처리 문제가 1차 원인으로 좁혀졌다.
- Google API key와 모델 목록 조회는 작동했다. 즉 키 문자열은 인식됐고 list models 호출은 성공했지만, 특정 생성 모델 요청은 성공하지 않았다.
- `list_gemini_models.py`로 현재 API에서 generateContent가 표시되는 모델 목록을 조회했다. 이용가능 모델/서비스 조건은 시간에 따라 바뀌므로, 재시도 전 최신 목록과 API 응답을 다시 확인한다.
- SyntheX 실제 Gemini 결과는 아직 없다. 실패 run manifest: `runs\ethanol-live\manifest.json` (failed at strategies, TimeoutError, calls 0). 추가 테스트 설정: `configs\synthex.live-no-completion.yml`, 실행 파일 `run_live_ethanol.bat`; direct API files `test_gemini_api.py`, `list_gemini_models.py`.
- 다음 SyntheX 작업은 의존성 충돌을 점검하고, 현재 활성 모델 하나로 짧은 direct generate call을 먼저 성공시킨 다음, SyntheX의 timeout/retry 설정 안에서 `CCO` 테스트를 재개하는 것이다. 이미 완료된 `runs\ethanol-live`을 덮어쓰지 말고 새 output 디렉터리를 쓴다.

## 6. OpenCode / Antigravity 맥락

- 사용자는 모델 설치를 OpenCode의 무료 DeepSeek 모델로 맡길 수 있는지 물었고, 실제 세션이 잠시 열렸다. 하지만 이후 사용자가 설치는 Antigravity로 했다고 정정했다.
- 이전 assistant가 OpenCode 기록만 보고 미설치라 오판한 적이 있다. 설치 확인은 도구 기록 대신 현재 conda package, 실행파일, model files, 실제 command/API 결과로 한다.
- harness 결과 비교는 프로젝트 추가 점수 목적이며, 같은 skill과 같은 입력으로 비교해야 한다.
- Solar Pro 4가 최종 보고서 작성에 사용될 것이므로, skill 재현성 지침과 자연스러운 한국어 스타일을 중요하게 다룬다.

## 7. 다음 할 일

1. SyntheX의 Gemini live generation 요청을 성공시키고 ethanol 또는 작은 타깃의 실제 경로 결과 생성. 모델/버전·호출 결과·실패 로그 보존.
2. 최종 주력 약물은 아직 확정하지 않았다. 사용자가 물질을 정하면 모든 가능한 모델을 그 물질/경로 단계에 맞춰 실행한다.
3. 수율 예측은 각 reaction SMILES에 적용하고, checkpoint별 label scale 통계를 확인한 뒤 복원된 `%` 값으로 저장한다.
4. Parrot 및 ASKCOS에 사용자 약물의 실제 반응 단계별 입력을 넣어 조건 결과를 저장한다.
5. RDKit으로 화학 구조와 경로도를 이미지(SVG/PNG)로 만들고 보고서에 삽입한다.
6. 문헌 경로와 AI 경로를 비교하고 메커니즘·용매 역할·안정성·모델 한계를 쓴다.
7. 가산점용 MOPAC HOMO/LUMO, EPI Suite, Discovery Studio 및 harness 비교를 선택적으로 수행한다.
8. GitHub 업로드는 사용자 지시 전까지 미룸.

## 8. 파일·환경 보존 주의

- `aizynth-course`와 이미 완료된 AiZynthFinder 결과를 건드리지 않는다.
- `rxn-yields-env`는 CPU 환경이며 실제 예측이 성공했다. GPU는 현재 불필요하고 사용자도 필수로 요구하지 않았다.
- `.env`의 API key를 출력, 복사, 문서화, 채팅 전송하지 않는다.
- SyntheX와 AiZynthFinder 설정을 바꿀 땐 원래 설정을 보존하고 별도 config/output 사용.
- 데이터베이스/체크포인트 대용량 파일은 삭제하거나 다시 받기 전에 크기·경로·기존 상태를 먼저 확인한다.
