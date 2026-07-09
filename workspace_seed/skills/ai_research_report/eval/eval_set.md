# AI 리서치 에이전트 — 질문·평가기준 세트 (eval set)

meta-harness 로 이 에이전트를 개선할 때, **무엇이 "더 나은" 결과인가**를 일관되게
판정하기 위한 대표 질의(질문)와 채점 루브릭(평가기준)이다. meta-harness 의
`compare` 단계는 정량지표(단계·토큰·시간)를 **참고용**으로만 쓰고, 최종 우열은
아래 루브릭에 비추어 두 실행의 `final_answer.md`·산출물을 직접 읽어 판정한다.

---

## 1. 대표 질의 (questions)

세트는 리서치 에이전트의 핵심 역량(기술동향 + 사용자실태 + LLM 모델별 현황 +
근거 기반 인용)을 자극하도록 3개로 구성한다. 반복 개선 루프는 **Q1(primary)**
하나로 돌려 신호를 분리하고, Q2·Q3 는 회귀 확인용(선택)이다.

| ID | 성격 | 질의 파일 |
|----|------|-----------|
| Q1 (primary) | **2026년 최근 AI/LLM 기술 동향** (성숙도·모델별 강점·한계·전망) | `queries/q1_primary.txt` |
| Q2 | 2026년 사용자 실태 + LLM 모델별 현황 (회귀 확인용) | `queries/q2_user_usage.txt` |
| Q3 | 짧은 범위·엣지(빠른 판단·과도한 확장 방지) | `queries/q3_edge_scoped.txt` |

> **기준 연도**: 오늘은 2026-07 이다. 모든 질의에서 "최근/최신"은 **2026년(특히 최근 6개월)**
> 을 의미하며, 자료가 부족할 때만 기간을 넓히고 "오래된 자료"임을 명시한다.

> 각 질의는 meta-harness 실행 시 커넥터가 꺼져 Notion 게시가 되지 않으므로,
> 보고서를 `workspace/report.md` 로 저장하도록 지시한다(산출물 캡처·비교용).

---

## 2. 평가 루브릭 (criteria)

각 항목 **0=미흡 / 1=보통 / 2=우수**. 가중치를 곱해 합산하면 참고 총점(만점 20)이
되지만, **총점은 참고이고 판정의 기준은 항목별 질적 판단**이다. 특히 R1·R3 은
치명 항목(fail 이면 다른 점수와 무관하게 열위)으로 다룬다.

| # | 평가기준 | 가중 | 0 (미흡) | 1 (보통) | 2 (우수) |
|---|----------|------|----------|----------|----------|
| R1 | **출처 실재성·신뢰도** (citation_rules, source_priority) | ×2 | 출처 없음/URL 임의생성 의심/재인용 | 출처 있으나 1~2순위 비중 낮음 | 실재 URL, 1~2순위 위주, 교차검증 |
| R2 | **최신성·발행일** | ×1 | 발행일 없음/노후 자료 | 일부 발행일, 혼재 | 최근 6개월 우선+발행일 명시, 노후시 명시 |
| R3 | **LLM 모델별 사용자 현황** (핵심 요구) | ×2 | 언급 없음 | 정성 언급만, 정량 근거 부족 | 모델·제공사별 점유율/선호도 정량 근거 |
| R4 | **구조·목차 준수** (report_outline) | ×1 | 목차 없음/뒤섞임 | 일부 섹션 누락 | 9개 섹션+핵심요약 맨 앞, 표 활용 |
| R5 | **정량·정성 균형·교차검증** | ×1 | 단일 출처/수치 없음 | 3개 미만 또는 충돌 미설명 | ≥3 출처 교차, 수치 충돌시 차이 설명 |
| R6 | **분석 깊이·사실/해석 분리** (analysis_framework) | ×2 | 나열만/해석 뒤섞임 | 일부 분석·시사점 | 프레임 적용, 사실↔해석 분리, 실행가능 시사점 |
| R7 | **실행 효율** (참고 지표) | ×1 | 불필요 반복·발산 | 다소 장황 | 목표 달성까지 군더더기 없음 |

**판정 규칙 (meta-harness 판정 원칙과 동일):**
- 기본값은 **무승부**. 루브릭상 **명백하고 결정적인 우위**가 있을 때만 승리.
- R1 또는 R3 이 한쪽만 fail(0) 이고 다른 쪽이 1 이상이면 → 그 항목만으로 우열 결정 가능.
- 소폭 차이(총점 1~2점)·정량지표만 차이·재현 안 되는 우위 → **무승부 → baseline 유지**.
- 접전이면 같은 variant 를 2~3회 재실행해 우위가 **매번 유지**될 때만 승리.

---

## 3. meta-harness 연동 (사용법)

```bash
# 0) 사전 점검 (uv 환경 필수 — deepagents 는 .venv 에 있음)
uv run python workspace_seed/skills/meta-harness/metaharness.py doctor

# 1) baseline 실행 (primary 질의)
uv run python workspace_seed/skills/meta-harness/metaharness.py \
  run --variant baseline \
  --query-file workspace_seed/skills/ai_research_report/eval/queries/q1_primary.txt \
  --timeout 600

# 2) 진단 → variant 최소수정 → 실행 → 비교 (루브릭 기준)
uv run python .../metaharness.py fork --from baseline --name v1
uv run python .../metaharness.py edit --variant v1 --file <노브> --find <원본> --replace <개선>
uv run python .../metaharness.py run --variant v1 --query-file .../q1_primary.txt --timeout 600
uv run python .../metaharness.py compare --a baseline --b v1

# 3) 확실한 우위일 때만 promote
uv run python .../metaharness.py promote --variant v1        # 미리보기
uv run python .../metaharness.py promote --variant v1 --yes  # 적용
```

**개선 노브(knob) ↔ 루브릭 매핑** — 어떤 항목이 약하면 어디를 고칠지:

| 약한 루브릭 항목 | 수정할 곳(variant 안, 최소 수정) |
|------------------|----------------------------------|
| R1/R2/R5 (출처·최신성·교차검증) | `workspace_seed/skills/ai_research_report/SKILL.md`, `references/source_priority.md`, `references/citation_rules.md` |
| R3 (LLM 모델별 현황) | `SKILL.md` 작업흐름, `references/analysis_framework.md` |
| R4 (구조) | `references/report_outline.md`, `SKILL.md` |
| R6 (분석 깊이) | `references/analysis_framework.md`, `langchain-deepagents.py` 의 `SYSTEM_PROMPT` |
| R7 (효율) | `SYSTEM_PROMPT` |
