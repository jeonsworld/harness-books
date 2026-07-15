# 제8장 직접 만든다면: 누구에게서 무엇부터 배울 것인가

## 8.1 비교의 최종 용도는 시행착오를 줄이는 데 있다

비교 글의 가장 따분한 결말은 독자를 다시 소비자의 자세로 돌려보내는 것이다. 둘 중 하나를 고르라는 식이다. engineering system은 헤드폰이 아니므로 비교 순위만 보고 구매할 수 없다. 정말 유용한 질문은 이것이다. 자체 Harness를 만들거나 기존 agent를 refactoring하려면, 누구의 어떤 부분부터 배워야 하는가? Claude Code와 Codex가 보여 주는 것은 두 가지 출발법이지, 두 개의 완성된 정답이 아니다. Claude Code는 runtime 문제를 지나치게 우아하게 생각하지 말라고 경고한다. 실제로 system을 무너뜨리는 것은 query loop 안의 궂은일이다. tool result 장부를 마감하고, 불어나는 context를 관리하고, interrupt 이후의 상태를 복구하고, subagent를 정리하고, verification의 독립성을 지키고, 실패 처리가 악순환에 빠지지 않게 해야 한다. 이를 가볍게 여기면 보기에는 똑똑하지만 운영자는 죽을 맛인 system이 된다. Codex는 control layer를 암묵적인 합의 덩어리로 만들지 말라고 경고한다. instruction source, tool schema, approval policy, thread state, hook event, skill asset은 일찍 명시할수록 관리하기 쉽다. runtime의 임기응변으로 제도를 대신하려는 system은 결국 말로 한 약속만 엮어 만든 가건물처럼 된다.

## 8.2 흔히 볼 수 있는 세 가지 팀과 세 가지 출발 방향

### 첫 번째: agent prototype은 있지만 긴 session이 자주 통제를 벗어나는 팀

이런 팀은 대개 Claude Code부터 배워야 한다.

문제는 대부분 "control plane의 정의가 불명확하다"는 데 있지 않다. system이 오래 버티지 못하는 데 있다. 흔한 증상은 다음과 같다.

- context가 갈수록 어지러워진다
- tool call chain이 끊어진다
- interrupt 뒤의 state를 설명하기 어렵다
- subagent가 일을 마쳐도 아무도 정리하지 않는다
- verification이 말뿐인 절차로 변한다

이때 가장 먼저 보완할 것은 더 많은 설정 항목이 아니라 main loop의 규율이다. runtime heartbeat, 즉 system의 실행을 계속 이어 가는 핵심 박동부터 안정시킨 뒤 제도의 미학을 논해야 한다.

### 두 번째: rule은 많지만 출처가 흩어져 있고 permission 경계가 불분명한 팀

이런 팀은 대개 Codex부터 배워야 한다.

현장에서 살아남지 못하는 것이 문제가 아니다. system이 갈수록 관리하기 어려워지는 것이 문제다. 흔한 증상은 다음과 같다.

- local rule이 곳곳에 흩어져 있다
- 어떤 제약이 prompt에 있고 어떤 제약이 tool에 있는지 아무도 명확히 설명하지 못한다
- approval logic이 code에 섞여 있어 설명하기 어렵다
- 여러 extension 기능을 연결할수록 경계가 흐려진다

이때 가장 필요한 것은 명시적인 control layer다. instruction, tool, policy, thread의 개념부터 명확히 정의하고, 그 안에서 runtime이 작동하게 해야 한다.

### 세 번째: 아직 완성된 system이 없고 처음부터 시작하는 팀

이런 팀이 가장 위험하다. 양쪽의 장점을 한꺼번에 부러워하다가 실패한 절충안을 만들기 가장 쉽기 때문이다.

더 안정적인 길은 대개 다음과 같다.

- 주된 모순 하나를 먼저 선택한다
- 그 모순을 중심으로 주요 골격을 설계한다
- 반대편은 당장 필요한 최소 수준만 보완한다

첫 단계의 주된 위험이 "model이 제멋대로 움직인다"는 것이라면 Claude Code식 runtime discipline부터 만든다.

첫 단계의 주된 위험이 "팀의 제도적 질서가 무너진다"는 것이라면 Codex식의 명시적인 control layer부터 만든다.

가장 위험한 선택은 양쪽을 한 번에 모두 배우려다가 안정적인 main loop도, 명확한 control plane도 갖추지 못하는 것이다.

### 세 가지 팀을 위한 단계별 builder checklist

```
# 유형 하나: prototype은 있지만 긴 session이 통제를 벗어남(Claude Code부터 학습)
- [ ] Week 1: loop state 집합 {messages, toolUseContext, compactTracking, turnCount}을 명확히 정의
- [ ] Week 1: 모든 tool_use를 마감하거나 synthetic result로 보완하고 abort path를 연결
- [ ] Week 2: context governance의 memory / collapse / autocompact threshold 세 가지를 표로 고정
- [ ] Week 2: verification을 구현과 분리(verifier ≠ implementer)
- [ ] Week 3: subagent lifecycle의 SubagentStart/Stop event를 관측 가능하게 구성
Gate: 24h 연속 session 동안 token circuit breaker가 발동하지 않고, orphan subagent와 tool_result leak이 없어야 함

# 유형 둘: rule은 많지만 출처가 흩어지고 경계가 불분명함(Codex부터 학습)
- [ ] Week 1: 모든 instruction을 fragment로 만들고 marker, source, precedence를 명시
- [ ] Week 1: tool을 schema로 만들고 additional_properties=false 적용
- [ ] Week 2: approval policy를 rule로 분리하고 deny/ask/allow를 각각 평가 가능하게 구성
- [ ] Week 2: thread.id / rollout을 만들고 turn 단위 {approvalPolicy, sandboxMode}를 명시적으로 전달
- [ ] Week 3: hook event를 pre/post/session_start/stop으로 나누고 skill asset을 fingerprint로 설치
Gate: 모든 rule 변경은 runtime code 수정 없이 PR diff만으로 확인할 수 있어야 함

# 유형 셋: 처음부터 시작함(주된 모순 하나를 먼저 선택)
- [ ] Week 1: 주된 모순을 "model이 제멋대로 움직임" 또는 "팀의 질서가 무너짐"으로 선언
- [ ] Week 1: 최소 permission model 정의(고위험 action의 deny/ask 목록)
- [ ] Week 2: 주된 모순에 해당하는 골격을 세움(loop 또는 fragment+thread 중 하나 선택)
- [ ] Week 3: 반대편은 최소한만 보완(recovery path 또는 기본 hook)
- [ ] Week 4: skill/tool 1–2개를 도입해 전체 loop가 닫히는지 검증
Gate: 새 구성원이 원저자의 구두 설명 없이 checklist를 따라 작업을 진행할 수 있어야 함
```

## 8.3 Claude Code에서 배울 것과 Codex에서 배울 것

Claude Code에서는 query loop의 state mental model, compact와 context governance, tool orchestration과 interrupt 처리, subagent lifecycle과 verification의 독립성, failure path를 main path처럼 설계하는 태도를 우선 배워야 한다. Codex에서는 instruction fragment, tool schema, approval/policy의 명시적 표현, thread/rollout/state를 위한 infrastructure, hook event와 skill asset 관리를 우선 배워야 한다. 이는 무작정 절충하라는 말이 아니다. 무엇을 배우는지 알아야 한다는 뜻이다. 다른 system이 이미 만들었다는 이유가 아니라, 그 부분이 우리 약점을 정확히 보완한다는 이유로 배워야 한다.

<p>첫 번째 책에서 내린 context governance의 판단을 바탕으로 외부 Harness를 보면, 흔하지만 대가가 큰 길 하나가 선명하게 보인다. 이 방식은 context를 서로 다른 수명과 책임, 진입 비용을 지닌 단위로 나누지 않는다. 대신 bootstrap file, skill 설명, identity 설정, workspace text를 최대한 prompt에 넣고, 한계를 넘으면 truncation, compact, recovery chain으로 수습한다. 이런 system에도 memory, skill, compact, 상한 제어가 있을 수 있지만, governance의 중심축은 여전히 "먼저 주입하고, 나중에 수습한다"이다. text를 쌓는 방식으로 context를 구성하면 token 낭비는 첫 번째 비용일 뿐이다. 더 큰 문제는 의미 신호가 희석된다는 점이다. model이 더 많은 것을 보더라도, 다음 단계에서 어떤 작업 의미를 붙잡아야 하는지는 오히려 불분명할 수 있다.</p>

<p>세 가지 길을 한 문장씩 정리하면 이렇다. Claude Code는 context를 working memory로 다룬다. 무엇을 보존하고 무엇을 압축할지를 먼저 생각한다. Codex는 context를 구조화된 단위로 다룬다. source type, scope, state 인계를 먼저 생각한다. OpenClaw 계열은 context를 prompt container로 다룬다. 한계에 닿기 전까지 무엇을 더 넣을 수 있는지 먼저 생각한다. 세 번째 길을 택한 팀이 처음에는 "정보가 더 충분하다"고 느끼다가, 긴 session의 복잡한 multi-agent task에서 두 문제를 동시에 호소하는 이유가 여기에 있다. token은 빠르게 소모되고, context가 커져도 품질은 안정적으로 높아지지 않는다. 이 방식은 얼마나 많이 넣을 수 있는지를 해결할 뿐, 작업을 계속하려면 무엇을 보존해야 하는지는 해결하지 못한다.</p>

![context governance 세 경로 비교](diagrams/diag-05-context-governance-three-paths-ko.png)

## 8.4 위험한 오해 하나: 명시성과 유연성은 본래 대립하지 않는다

system을 만드는 사람은 종종 게으른 이분법에 빠진다. 명시적인 control layer라고 하면 system이 무겁고 느리고 경직될 것이라 생각하고, runtime 유연성이라고 하면 일단 경험으로 운영한 뒤 구조는 나중에 만들면 된다고 생각한다. 둘 다 현명하지 않다. 명시적이라고 반드시 경직되는 것은 아니고, 유연하다고 반드시 혼란스러운 것도 아니다. 진짜 질문은 "무엇을 반드시 명시하고, 무엇을 현장 판단에 맡길 것인가"를 분명히 정의했느냐다. Claude Code의 장점은 구조를 배척하는 데 있지 않다. 어떤 문제를 runtime에서 정면으로 다뤄야 하는지 안다는 데 있다. Codex의 장점도 유연성을 배척하는 데 있지 않다. 어떤 경계를 미리 명확히 하지 않으면 이후의 모든 유연성이 논쟁으로 변하는지 안다는 데 있다. 좋은 세 번째 Harness는 양쪽을 어설프게 평균 내지 않는다. 어떤 rule을 먼저 고정하고, 어떤 판단을 runtime에 맡기며, 어떤 state를 지속해서 보존하고, 어떤 경험을 session 안에만 임시로 둘지 명확히 구분한다.

## 8.5 뒤따르는 builder를 위한 구현 순서

Harness를 처음부터 만든다면 다음 순서를 권한다. (1) 고위험 action과 최소 permission model, (2) main loop 또는 thread lifecycle, (3) context governance와 recovery path, (4) skill, local rule, hook, (5) multi-agent, platform화, 복잡한 ecosystem. 멋져 보이는 순서는 아니지만, 대체로 사고가 발생하는 순서와 맞는다. engineering의 설계 순서는 demo에서 보기 좋은 정도가 아니라 사고가 나타나는 순서에 따라 정해야 한다.

## 8.6 이 장의 결론

이 장에서 남기고 싶은 말은 소박하다.

> Claude Code에서는 system을 현장에서 안정적으로 운영하는 법을, Codex에서는 system이 조직 안에서 질서를 오래 유지하게 하는 법을 주로 배워야 한다.

전자만 배우면 경험은 강하지만 제도가 부족해지기 쉽다.

후자만 배우면 제도는 아름답지만 현장 대응력이 약해지기 쉽다.

정말 해야 할 일은 편을 고르는 것이 아니다. 팀의 주된 모순에 따라 어떤 뼈대를 먼저 키울지 결정하는 것이다.
