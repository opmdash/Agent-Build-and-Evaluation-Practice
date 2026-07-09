# AI 리서치 에이전트 고도화 — 완료 보고서

- 작성일: 2026-07-09
- 대상: AI 기술동향·사용자 실태 리서치 에이전트 (`ai_research_report` 스킬 + `SYSTEM_PROMPT`)
- 방법: **질문·평가기준 세트 + meta-harness 스킬**을 이용한 자기개선(A/B) 루프
- Notion 로그: [리서치 에이전트 meta-harness 고도화 로그](https://app.notion.com/p/398ea4a4bbe981f2bdc7cbda84cb3f02)

---

## 0. 요약 (결론 먼저)

- **질문·평가기준 세트(2026년 기준)를 설계·구축·커밋 완료**했다. 이는 meta-harness가
  "무엇이 더 나은 결과인가"를 일관되게 판정하기 위한 대표 질의 + 7항목 루브릭이다. **재사용 가능한 핵심 산출물.**
- meta-harness로 **baseline 실행·진단까지 완료**했다(저비용 lite 질의 기준). baseline 품질은 우수.
- **개선 반복 루프(Round 1~3)의 A/B 비교는 미완료**다. 원인은 코드/설계 문제가 아니라
  **OpenRouter API 예산 소진**이다. v1(개선안)은 소스 수정까지 적용했으나 **실행 예산이 없어 비교하지 못했다.**
- meta-harness 판정 원칙(기본값=무승부, 확실한 우위만 promote)에 따라 **본체는 baseline 유지**(변경 없음).
- **재개 조건**: OpenRouter 크레딧 약 $40~50 확보 시, v1 실행부터 이어서 Round 1~3 완주 가능.

---

## 1. 산출물 — 질문·평가기준 세트

위치: `workspace_seed/skills/ai_research_report/eval/`

### 1.1 대표 질의 (2026년 기준)

| ID | 성격 | 파일 |
|----|------|------|
| Q1 (primary) | 2026년 최근 AI/LLM 기술 동향 (모델별 강점·용도 차이 포함) | `queries/q1_primary.txt` |
| Q2 | 2026년 사용자 실태 + LLM 모델별 현황 (회귀 확인용) | `queries/q2_user_usage.txt` |
| Q3 | 짧은 범위 엣지(과확장 방지 확인용) | `queries/q3_edge_scoped.txt` |
| Q1-lite | 예산 절감용 스코프 축소 질의(짧은 브리프) | `queries/q1_lite.txt` |

> 기준 연도: 오늘은 2026-07. 모든 질의에서 "최근/최신"은 2026년(특히 최근 6개월)을 의미하도록 정의.
> (초기 2025년 기준 질의는 사용자 피드백으로 2026년 기준으로 재편했다.)

### 1.2 평가 루브릭 (7항목)

각 항목 0/1/2 점, 가중 합산(만점 20)은 참고용이며 판정은 항목별 질적 판단.

| # | 평가기준 | 가중 |
|---|----------|------|
| R1 | 출처 실재성·신뢰도 (허위 인용 방지, 1~2순위 위주) | ×2 |
| R2 | 최신성·발행일 (2026 우선, 발행일 명시) | ×1 |
| R3 | **LLM 모델별 현황** (점유율 + 용도별 강점 차이) — 핵심 요구 | ×2 |
| R4 | 구조·목차 준수 (핵심요약 맨 앞, 표 활용) | ×1 |
| R5 | 정량·정성 균형·교차검증 (≥3 출처, 수치 충돌 설명) | ×1 |
| R6 | 분석 깊이·사실/해석 분리 | ×2 |
| R7 | 실행 효율 (참고 지표) | ×1 |

판정 원칙: 기본값 **무승부**. 루브릭상 명백·결정적 우위일 때만 승리 → promote.
소폭 차이·재현 안 됨·회귀 혼재는 무승부 → baseline 유지.

---

## 2. 방법론 — meta-harness 자기개선 루프

`workspace_seed/skills/meta-harness/`의 CLI로 다음을 반복한다:

1. 본체를 격리 복사한 `baseline` 생성 → 대표 질의로 헤드리스 실행(실제 모델+웹검색), 실행기록·산출물 캡처
2. 루브릭에 비추어 baseline 약점 진단 → 개선 지점(노브: SYSTEM_PROMPT / 도구코드 / 스킬)에 매핑
3. `v1` fork 후 **최소 수정**(find/replace) → 같은 질의로 실행
4. baseline vs v1 **비교**(정량지표 참고 + 산출물 질적 판정)
5. **확실한 우위일 때만** 본체에 promote, 애매하면 baseline 유지
6. 필요 시 v2, v3로 반복 (최대 3회)

격리 원칙: 모든 작업은 레포 밖 임시 홈에서 수행, 커넥터(Notion/Slack/이메일) off로 실제 발송 차단.

---

## 3. 실행 경과 (사실 기록)

| 단계 | 결과 |
|------|------|
| 환경 점검(doctor) | 통과 (deepagents 0.6.12, 키 존재, git clean) — 단 `uv run` 필수 |
| 질의 2025→2026 재정의 | 사용자 피드백 반영, 세트 재편·커밋 |
| baseline 실행 #1 (2025 실태 질의) | 완료(434s, 보고서 28KB) — 이후 2026 재정의로 폐기 |
| baseline 실행 #2 (2026 기술동향, timeout 600) | **타임아웃 실패** (단일 스텝 행, 부분 캡처 없음, ~$19.57 소모) |
| baseline 실행 #3 (2026 lite, timeout 300/recursion 30) | **정상 완료** (92.7s, tool 7, 130K토큰, report.md 생성) |
| v1 (R3 개선안) | 소스 수정 적용 완료, **실행 예산 부족으로 미실행** |

### 3.1 baseline(lite) 진단 — 루브릭 대비

- R1 출처: 양호 (OpenAI/Anthropic/Google 공식·벤치 매체, URL 실재, "확인 필요" 표기)
- R2 최신성: 우수 (2026 상반기 자료 위주, 발행월 표기)
- R3 모델별 강점·용도: **우수** — GPT=에이전틱 코딩, Claude=코드정확도·초장문(1M)·서브에이전트,
  Gemini=멀티모달·저비용 고속, Llama=오픈웨이트·초장문. 벤치마크 수치·용도 구분 명확.
- R4 구조: 양호 (핵심요약→모델별 표→기술변화→한계→출처)
- R5 교차검증: 양호 (벤더 벤치 vs 독립 하네스 순위 차이 명시)
- R6 분석 깊이: 양호 (단일 지표로 우열 단정 불가 등 해석 제시)
- R7 효율: 우수 (92초, 검색 5회로 제한 준수)

→ baseline은 lite 질의에서 이미 R3를 잘 충족한다. (질의 자체가 용도 차이를 요구하므로)

---

## 4. Round 1 개선안 (적용, 검증 미완)

- **가설**: 전체 질의(q1_primary)에서 baseline은 점유율 서술은 강하나 "모델별 용도 차이"가
  얕아질 수 있다 → 스킬 분석 단계에 이를 필수화하면 R3(가중 ×2)가 개선된다.
- **변경(최소 수정)**: `ai_research_report/SKILL.md` 5. 분석 단계에 아래를 추가.
  - LLM 모델별 현황은 (a) 점유율(이용자수·트래픽·기업지출 등 지표별 순위 상이 명시)과
    (b) 각 모델이 어떤 용도에서 앞서는지 강점·용도별 차이를 정량·정성 근거로 나눠 제시.
- **상태**: v1 변형본에 적용 완료. **baseline vs v1 실행 비교는 예산 소진으로 미수행.**
- **판정**: ⚠️ **미판정(비교 불가)**. promote 결정 불가 → 기본원칙에 따라 **baseline 유지**.

Round 2·3은 착수하지 못했다(예산).

---

## 5. 비용 분석 (측정치)

sonnet-5(`anthropic/claude-sonnet-5`)를 OpenRouter로 큰 컨텍스트에 호출하는 구조상 실행 비용이 높다.

| 실행 유형 | 실측 비용 | 비고 |
|-----------|-----------|------|
| lite 실행 | ~$6.83 | 92초, 130K 토큰인데도 높음(컨텍스트 누적 재전송) |
| full 실행 | ~$6~7 | 434초 정상 완료 기준 |
| 행(hang) 실행 | ~$19.57 | 결과물 없이 소모 |

- 총 예산 $280 중 이번 작업 진입 시점 잔여 $26.45 → 현재 **$0.06**.
- 루프 완주(baseline + 3 variant ≈ 4실행 + 행 대비 마진)에는 **약 $40~50** 권장.
- 비용 억제 옵션: recursion_limit 하향, timeout 하향, 질의 스코프 축소(lite), 또는
  `.env`의 직접 Anthropic 키로 모델 설정 전환(하네스 수정 필요).

---

## 6. 재개 방법 (다음 단계)

1. OpenRouter 크레딧 충전(권장 $40~50) 또는 직접 Anthropic 키로 전환.
2. v1부터 이어서 실행:
   ```bash
   uv run python workspace_seed/skills/meta-harness/metaharness.py \
     run --variant v1 --query-file workspace_seed/skills/ai_research_report/eval/queries/q1_lite.txt \
     --timeout 300 --recursion-limit 30
   uv run python workspace_seed/skills/meta-harness/metaharness.py compare --a baseline --b v1
   ```
3. 루브릭으로 판정 → 확실한 우위면 `promote --variant v1 --yes`, 아니면 v2 가설로 반복.
4. Round 3까지 마친 뒤 본 보고서의 4~5절을 실제 비교 결과로 갱신.

> 참고: 전체 보고서(q1_primary)는 실행이 무거워 timeout 900s 이상 권장. lite 질의는 저비용 대안.

---

## 7. 부록 — 변경/산출 파일

- `workspace_seed/skills/ai_research_report/eval/eval_set.md` — 질의·루브릭·연동법
- `workspace_seed/skills/ai_research_report/eval/queries/*.txt` — 대표 질의 4종
- `workspace_seed/skills/ai_research_report/SKILL.md` — (본체는 무변경, v1 변형본에만 R3 개선 적용)
- Notion: 고도화 로그 페이지(방법론·루브릭·Round 1 가설·baseline 결과 기록)

**정리**: 측정·판정 인프라(질문·평가기준 세트)와 baseline 근거는 확보했고, 개선안(v1)도 준비됐다.
남은 것은 예산 확보 후의 A/B 실행·판정뿐이다. 근거 없는 우위를 본체에 반영하지 않는다는 원칙에 따라,
현재 본체는 baseline 그대로 유지한다.
