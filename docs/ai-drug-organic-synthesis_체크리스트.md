# AI 신약 유기합성 기말 프로젝트 진행 체크리스트

작성일: 2026-11-27

---

## 1. 프로젝트 핵심 목표 및 평가 기준

- **핵심 목표**: 약물 이름과 SMILES를 입력하면 6개 AI 모델을 실행하고, RDKit 분자 구조·경로도 그림이 포함된 한국어 합성 보고서(DOCX, 20쪽 이하)를 생성하는 **Skill(자동화 패키지)** 구축.
- **교수님 평가 방식**: 제출된 GitHub 저장소의 **Skill을 Solar Pro 4로 직접 실행해 보고서를 재현**함.
  - 보고서 문체나 내용이 부족하면 보고서를 사람이 직접 고치지 않고, **Skill(`SKILL.md`)의 프롬프트·규칙과 스크립트를 수정해 재생성**해야 함.
- **작성 원칙**:
  - 여러 물질을 얕게 다루지 않고 **한 물질을 깊이 있게** 분석(문헌 경로 비교, 반응 메커니즘, 용매 역할, 수율·안정성 이유).
  - 보고서와 경로 그림에는 SMILES만 넣지 않고 **RDKit으로 그린 분자 구조·경로도 이미지**를 반드시 포함.
  - 모델 출력(`solved`, 점수, 예측 수율)은 실험 검증이나 실제 수율과 동일시하지 않고 한계를 명시.

---

## 2. 최종 제출물

1. **GitHub 저장소** *(모든 작업 완료 후 마지막에 업로드)*
   - `skill/<스킬명>/SKILL.md`: 6개 모델 실행 절차, 해석 주의사항, 수율 적용 판정, 보고서 구성 및 문체 규칙
   - `skill/<스킬명>/scripts/`:
     - 모델 실행 스크립트 (AiZynthFinder, SynthEx, ASKCOS, Parrot, Yield-BERT, DRFP)
     - 후처리 스크립트 4종 (`collect_results.py`, `make_figures.py`, `check_numbers.py`, `md_to_docx.py`)
   - `results/<약물명>/`: `input.json`, `raw/`, `names.json`, `step_notes.md`, `summary.json`, `tables/`
   - `report/`: `report.md`, `report.docx`, `figures/`
2. **DOCX 보고서 (최대 20장)**
   - 필수 항목: ① 선택한 물질과 이유, ② 합성 경로(구조 그림 포함) 및 메커니즘·용매·안정성 해석, ③ 합성 조건 비교(ASKCOS vs Parrot), ④ 수율 예측 및 적용 가능성 판정(Yield-BERT, DRFP), ⑤ 모델 성능·한계 및 예측 실패 분석(6개 모델 모두 표기).

---

## 3. 현재 6개 모델 설치 및 테스트 현황

기준 폴더: `C:\Users\DS\NY\ai-drug-organic-synthesis\ai-synthesis-project`

| 분야 | 모델 | 환경 / 위치 | 현재 상태 |
| :--- | :--- | :--- | :--- |
| 경로 | **AiZynthFinder** | `aizynth-course` | 설치·실행 완료 (아스피린·프로프라놀롤 `is_solved=true`, RDKit SVG 생성 확인) |
| 경로 | **SyntheX** | `repos/SyntheX-submission/.venv` | 오프라인 데모 PASS / 11/18 Solar Pro 4 아스피린 실행 테스트 진행(실패·미완성 로그 보존됨) |
| 조건 | **ASKCOS Context Recommender** | Docker (`context_recommender`, port 9901) | 컨테이너 실행 및 `/health`, 조건 추천 API 응답 확인 완료 |
| 조건 | **Parrot** | `parrot-env` | 설치 및 기존 예시 출력 확인 완료 (선정 약물 대상 신규 실행 필요) |
| 수율 | **Yield-BERT (`rxn_yields`)** | `rxn-yields-env` | CPU 예측 및 표준화 역변환(`raw × 표준편차 + 평균`) 검증 완료 (`course-results/test_rxn_yields.py`) |
| 수율 | **DRFP** | `drfp-env` | 512/2048-bit 지문 생성 확인 완료 (회귀 모델 학습 및 held-out 성능 기록 필요) |

---

## 4. 단계별 진행 체크리스트

### Step 1. 타깃 약물 1종 선정
- [ ] 최종 주력 약물 1종 확정 (예시인 프로프라놀롤 외 본인만의 약물 권장)
  - *좋은 조건*: ZINC 기본 재고에 없어 AiZynthFinder가 2단계 이상 경로를 탐색해야 하며, 작용기·결합 절단 위치가 분명한 약물
- [ ] 약물 이름(한글/영문), SMILES 검증(RDKit 파싱 확인), 선정 이유 정리 → `results/<약물명>/input.json` 작성

### Step 2. 모델 실행 스크립트 통합 및 실제 실행
- [ ] `ai_synthesis_final_project_example` 구조를 참고해 프로젝트 폴더 및 `skill/` 골격 생성
- [ ] **AiZynthFinder** 실행 → `raw/aizynth_summary.json`, `raw/aizynth_route.json`, `raw/aizynth_plain_summary.json`, `raw/route_reactions.json` 저장
- [ ] **SyntheX** 실행 시도 → 성공 시 경로 저장, 실패 시 완료 단계·오류 원인·`manifest.json` 보존(예측 실패 분석 자료)
- [ ] **ASKCOS Context Recommender** (Docker port 9901) 단계별 실행 → `raw/askcos_raw.json` 저장 (온도 K→°C 변환, 시약 충돌 여부 점검)
- [ ] **Parrot** (`parrot-env`) 단계별 실행 → `raw/parrot_raw.csv` 저장
- [ ] **Yield-BERT (`rxn_yields`)** (`rxn-yields-env`) 단계별 실행 및 표준화 역변환 → `raw/yieldbert_route_results.json` 저장
- [ ] **DRFP + 회귀 모델** (`drfp-env`) 단계별 실행 및 held-out 성능(`MAE`, `R²`) 기록 → `raw/drfp_route_results.json`, `raw/drfp_heldout_metrics.json` 저장
- [ ] **수율 적용 판정**: 반응 유형이 학습 범위 안인지, 입력 구성이 동일한지 확인해 `applicable_as_yield_prediction` 기록 (범위 밖이면 보고 수율은 "예측하지 못함"으로 명시)
- [ ] 6개 모델의 저장소, 버전/커밋, 체크포인트, 실행 여부를 `raw/model_versions.json`에 기록

### Step 3. 후처리 및 RDKit 그림 생성
- [ ] `step_notes.md` 작성: 단계별 결합 형성/절단, 반응 메커니즘, 용매 역할, 문헌 경로와의 차이 정리
- [ ] `collect_results.py` 실행 → `summary.json`, `tables/` 생성 및 `names.json` 화합물명 보완
- [ ] `make_figures.py` 실행 → `report/figures/`에 RDKit 분자 구조·경로도·조건 그림 생성 및 육안 확인

### Step 4. Skill(`SKILL.md`) 완성 및 Solar Pro 4 보고서 생성·검증
- [ ] `skill/<스킬명>/SKILL.md` 작성 (입력 규칙, 실행 절차, 모델별 해석 주의, 보고서 구성 및 문체 규칙)
- [ ] **Solar Pro 4**가 `SKILL.md`와 `results/`를 읽고 `report/report.md`를 생성하도록 실행
- [ ] `check_numbers.py` 실행 → 근거 없는 수치가 0건이 될 때까지 수정(필요 시 `SKILL.md` 규칙 보완 후 재생성)
- [ ] `md_to_docx.py` 실행 → `report/report.docx` 생성 및 20쪽 이하·그림 렌더링 확인

### Step 5. (선택) 가산점 항목 진행
- [ ] **MOPAC** HOMO/LUMO 분석 (반응 자리·전자이동 해석 보강)
- [ ] **EPI Suite** 물성(BP/MP 등) 예측
- [ ] **하네스 비교** (동일 Skill·동일 입력으로 OpenCode / Pi / Codex 등 결과 비교)
- [ ] **Discovery Studio Visualizer** 반응물 입체 접근성 분석

### Step 6. 최종 점검 및 GitHub 업로드
- [ ] `.env` 등 API 키가 저장소에 포함되지 않았는지 확인 (`.gitignore` 점검)
- [ ] 대용량 모델 가중치/체크포인트 파일 제외 및 출처·다운로드 경로 문서화 확인
- [ ] GitHub 저장소 업로드 및 최종 제출물(`report.docx`) 확인
