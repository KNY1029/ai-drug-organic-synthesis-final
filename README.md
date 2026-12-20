# AI Drug Organic Synthesis — 기말 프로젝트 (`ai-drug-organic-synthesis-final`)

**AI 신약 유기합성** 기말 프로젝트 최종 제출 저장소입니다.  
주력 대상 약물 **수마트립탄(Sumatriptan)**에 대해 지정 6개 AI 모델(합성 경로·반응 조건·수율)과 추가 물성·양자화학 분석(MOPAC PM7 HOMO/LUMO, EPI Suite BP/MP 상태 분석, Jmol 3D CPK 입체 접근성)을 수행하고, RDKit 구조·경로도·메커니즘 그림이 포함된 **한국어 합성 보고서(DOCX, 본문 11pt, 20쪽 이하)**를 재현 생성하는 `SKILL.md`와 결과물을 관리합니다.

---

## 1. 분석 대상 약물 및 핵심 결과
- **대상 약물**: **Sumatriptan (수마트립탄)** — 5-HT1B/1D 작용제(편두통 치료제)
- **결과 경로**: `results/sumatriptan/`
  - **역합성 경로**: AiZynthFinder(USPTO/ZINC) + SynthEx(비제약 8-attempt 원자 매핑 `[13, 14]` 실패 분석 및 2단계 RouteJSON 검증)
  - **반응 조건**: ASKCOS Context Recommender vs Parrot 조건·역할·온도 대조
  - **수율 예측 & 적용 범위 판정**: Yield-BERT (`rxn_yields`), DRFP 회귀 모델 + Out-of-Domain 적용 가능성 판정
  - **물리화학적·3차원 심화 분석**: MOPAC PM7 양자계산(반응물·생성물 생성열 및 1×4 3D HOMO/LUMO 오비탈), PubChem·CRC 핸드북 1 atm BP/MP 기반 상전이 상태 분석, Jmol 3D CPK 입체 구조 점검

---

## 2. 저장소 구조

| 폴더 / 파일 | 역할 | 주요 내용 |
|---|---|---|
| `skill/synthesis-report/` | Solar Pro 4 재현용 핵심 스킬, 병렬 모델 실행기 및 검증 스크립트 | `SKILL.md`, `scripts/` (`run_models.py`, `build_analysis.py`, `verify_evidence.py`, `check_numbers.py`, `make_sumatriptan_route_fig.py`, `make_sumatriptan_mechanism_fig.py`, `md_to_docx_shared.py`, `audit_report_quality.py`) |
| `skill/{docx,humanizer,scientific-visualization,scientific-writing}/` | 저장소 내장 단계별 동반 스킬 4종 | 시각화·학술 글쓰기·문체 다듬기·DOCX 조판 표준 번들 |
| `results/sumatriptan/` | 원본 모델 출력, 파생 요약표, 문헌 원장 및 시행착오 기록 | `input.json`, `summary.json`, `tables/*.csv`, `external_literature_evidence.csv`, `step_notes.md`, `attempt_log.md`, `render_supporting_figures.py`, `raw/` (6개 모델 원본, `mopac/`, `bp_mp_state_analysis.json`, `candidate_screening.json`, `model_versions.json`) |
| `report/` | 최종 한국어 합성 보고서 및 300-DPI 그림 8종 | `report.md`, `report.docx`, `report.pdf`, `figures/` (`fig0` 다중 경로 비교, `fig1` 전체 경로도, `fig1b` 확대 메커니즘, `fig2` 조건·구조, `fig3` MOPAC 에너지, `fig4` BP/MP 상태도, `fig5` 1×4 HOMO/LUMO, `fig6` 3D CPK) |

---

## 3. 사용 모델 출처

| 역할 | 모델 | 저장소 |
| :--- | :--- | :--- |
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS `context_recommender` | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 수율 예측 | Yield-BERT (`rxn_yields`) | https://github.com/rxn4chemistry/rxn_yields |
| 수율 예측 | DRFP | https://github.com/reymond-group/drfp |

---

## 4. 재현성 설정 및 실행 모드 안내 (Omx / Solar Pro 4)
- **Recommended Model**: `solar-pro4` (`upstage/solar-pro4`)
- **Reasoning Effort**: `medium` (`skill/synthesis-report/SKILL.md` YAML 헤더에 명시)
- **Context Window**: `max`
- **실행 모드 사전 확인 원칙 (Dual-Mode: 병렬 재실행 vs 보존 스냅샷 사용)**:
  - `run_models.py --check`가 지정 **6종 합성 모델(`AiZynthFinder`, `SynthEx`, `ASKCOS`, `Parrot`, `Yield-BERT`, `DRFP`)**과 **3종 보조 도구(`MOPAC PM7`, `Jmol 3D`, `RDKit`)**의 설치·가동 여부를 자동 탐색합니다.
  - 기존 `results/sumatriptan/raw/` 스냅샷을 임의로 덮어쓰지 않도록, 대화형 실행에서는 **① 감지된 도구를 병렬로 새로 실행할지(미설치·미기동 도구는 기존 `raw/` 자동 유지)**, **② 기존 보존된 `raw/` 결과로 즉시 표·그림·보고서를 재현할지** 먼저 확인한 뒤 진행합니다(비대화형 `--auto` 배치 실행에서는 입력 대기 없이 자동 분기).
  - **병렬 실행 기준 소요 시간**:
    - **보존된 `raw/` 스냅샷 사용 (`--use-cached`)**: 표 6종·그림 8종 재생성에 **약 10~15초**
    - **로컬 6종 모델 + 보조 도구(MOPAC·Jmol·RDKit) 전체 병렬 재실행 (`--rerun`)**: **약 35~90초**
    - **`SynthEx` 42회 외부 LLM API 자동 추론(`--include-synthex-llm`)까지 포함 시**: API 연속 왕복으로 **약 6~10분**

> **재현성 검증 프롬프트 예시**:
> "Read `README.md` and `skill/synthesis-report/SKILL.md` in this repository. First check available tools with `python skill/synthesis-report/scripts/run_models.py --check` (ask whether to re-run detected models in parallel or use the preserved outputs under `results/sumatriptan/raw/` if not specified), then regenerate the Korean synthesis report for Sumatriptan (`report/report.md` and `report/report.docx`) following all rules in `SKILL.md`."

```bash
# 0) 현재 환경의 6종 합성 모델 + 3종 보조 도구(MOPAC/Jmol/RDKit) 설치·가동 상태 점검
python skill/synthesis-report/scripts/run_models.py --check

# 1-A) 대화형 선택 실행 (새로 병렬 실행할지 / 보존된 raw 스냅샷을 쓸지 질문 후 진행)
python skill/synthesis-report/scripts/run_models.py --ask

# 1-B) 감지된 모든 모델·보조 도구를 병렬 재실행 (미설치 도구는 기존 raw 스냅샷으로 자동 폴백)
python skill/synthesis-report/scripts/run_models.py --rerun

# 1-C) 모델 재실행 없이 보존된 raw 스냅샷으로부터 파생 요약표·그림만 즉시 재생성
python skill/synthesis-report/scripts/run_models.py --use-cached

# 2) 학술지 스타일 DOCX 컴파일 및 20개 자동 품질 게이트(PDF 자동 추출 포함) 검증
python skill/synthesis-report/scripts/md_to_docx_shared.py report/report.md report/report.docx
python skill/synthesis-report/scripts/audit_report_quality.py
```
