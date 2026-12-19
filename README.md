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
  - **물리화학적·3차원 심화 분석**: MOPAC PM7 양자계산(반응물·생성물 생성열 및 2×2 3D HOMO/LUMO 오비탈), PubChem·CRC 핸드북 1 atm BP/MP 기반 상전이 상태 분석, Jmol 3D CPK 입체 구조 점검

---

## 2. 저장소 구조

| 폴더 / 파일 | 역할 | 주요 내용 |
|---|---|---|
| `skill/synthesis-report/` | Solar Pro 4 재현용 핵심 스킬 및 검증 스크립트 | `SKILL.md`, `scripts/` (`build_analysis.py`, `verify_evidence.py`, `check_numbers.py`, `make_sumatriptan_route_fig.py`, `make_sumatriptan_mechanism_fig.py`, `md_to_docx_shared.py`, `audit_report_quality.py`) |
| `skill/{docx,humanizer,scientific-visualization,scientific-writing}/` | 저장소 내장 단계별 동반 스킬 4종 | 시각화·학술 글쓰기·문체 다듬기·DOCX 조판 표준 번들 |
| `results/sumatriptan/` | 원본 모델 출력, 파생 요약표, 문헌 원장 및 시행착오 기록 | `input.json`, `summary.json`, `tables/*.csv`, `external_literature_evidence.csv`, `step_notes.md`, `attempt_log.md`, `render_supporting_figures.py`, `raw/` (6개 모델 원본, `mopac/`, `bp_mp_state_analysis.json`, `candidate_screening.json`, `model_versions.json`) |
| `report/` | 최종 한국어 합성 보고서 및 300-DPI 그림 8종 | `report.md`, `report.docx`, `report.pdf`, `figures/` (`fig0` 다중 경로 비교, `fig1` 전체 경로도, `fig1b` 확대 메커니즘, `fig2` 조건·구조, `fig3` MOPAC 에너지, `fig4` BP/MP 상태도, `fig5` 2×2 HOMO/LUMO, `fig6` 3D CPK) |
| `docs/` | 과제 체크리스트 및 인수인계 기록 | `ai-drug-organic-synthesis_체크리스트.md`, `ai-drug-organic-synthesis_인수인계.md` |
| `기말고사_공지_원문.md` / `.docx` | LMS 공식 기말 프로젝트 공지 원문 | 배점 및 필수 요구사항 기준 |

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

## 4. 재현성 설정 및 실행 명령어 (Omx / Solar Pro 4)
- **Recommended Model**: `solar-pro4` (`upstage/solar-pro4`)
- **Reasoning Effort**: `medium` (`skill/synthesis-report/SKILL.md` YAML 헤더에 명시)
- **Context Window**: `max`
- **재현 범위**: 본 저장소에 준비된 동일 대상 물질 **Sumatriptan (`results/sumatriptan/`)**의 실측 결과만을 근거로 보고서를 재현합니다.

> **재현성 검증 프롬프트 예시**:
> "Read `README.md` and `skill/synthesis-report/SKILL.md` in this repository. Using the verified outputs under `results/sumatriptan/` and figures under `report/figures/`, regenerate the Korean synthesis report for Sumatriptan (`report/report.md` and `report/report.docx`) following all rules in `SKILL.md` (11pt body font, <= 20 pages including references, no fabricated numbers or unverified yields)."

```bash
# 1) 파생 요약표 재계산 및 그림 재생성
python skill/synthesis-report/scripts/build_analysis.py
python skill/synthesis-report/scripts/make_sumatriptan_route_fig.py
python skill/synthesis-report/scripts/make_sumatriptan_mechanism_fig.py
python results/sumatriptan/render_supporting_figures.py

# 2) 학술지 스타일 DOCX 컴파일 및 20개 자동 품질 게이트(PDF 자동 추출 포함) 검증
python skill/synthesis-report/scripts/md_to_docx_shared.py report/report.md report/report.docx
python skill/synthesis-report/scripts/audit_report_quality.py
```
