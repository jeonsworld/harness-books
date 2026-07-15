# 제6장 오류와 recovery: 실패 뒤에도 계속 작업하는 agent 시스템

## 6.1 engineering 세계에서 가장 믿을 수 없는 말은 “정상적인 상황에서는”이다

많은 설계 문서는 “정상적인 상황”만 설명한다. 주 경로가 보기 좋으면 error는 무대에서 사라질 것처럼 쓴다. agent 시스템이 실제 runtime에 들어가면 이런 설명은 금세 허점을 드러낸다. model 출력은 잘리고, request는 너무 길어지고, hook은 loop를 만들고, tool은 중단되며, fallback이 발생하고, recovery logic 자체도 실패한다.

agent 시스템의 성숙도는 순조로울 때 얼마나 사람처럼 보이는지가 아니라, 장애가 났을 때 얼마나 시스템처럼 행동하는지로 판단해야 한다. Claude Code는 자신이 실패하지 않을 것처럼 가장하지 않는다. source code는 error가 주 경로에 속하며 recovery는 미리 설계해야 하는 runtime mechanism이라는 냉정한 판단을 반복해서 보여 준다.

## 6.2 `prompt too long`은 결국 돌아오는 주기다

긴 session을 다루는 agent에게 `prompt too long`은 언젠가 찾아오는 계절 변화와 같다. 이를 우발적인 exception으로 취급하면 production 환경에서 반드시 대가를 치른다.

Claude Code의 `query.ts`는 이를 우발적인 exception으로 처리하지 않는다. `src/query.ts`에서 시스템은 이런 error를 즉시 사용자에게 그대로 내보내지 않고 “잠시 보류”하기도 한다. streaming 단계의 `withheld` logic은 다음 recoverable error를 식별한다.

- prompt too long
- media size error
- max output tokens

뜻은 분명하다. 어떤 error는 먼저 recovery 시스템에 맡겨 처리해 본 뒤 사용자에게 보여 줄지 결정해야 한다. 사용자가 실제로 궁금한 것은 보통 error 이름이 아니라 시스템이 작업을 계속할 수 있는지다.

`prompt too long` branch에서 Claude Code는 먼저 더 저렴하고 보수적인 recovery path를 시도한다. context collapse가 활성화되어 있다면 `recoverFromOverflow()`를 먼저 호출해 staged collapse를 반영한다. 그래도 부족하면 `reactiveCompact.tryReactiveCompact()`로 넘어간다. recovery는 계층적으로 진행된다. 이미 알고 있는 backlog를 먼저 비운 뒤 더 무거운 전체 compact를 수행하며, 처음부터 세계 전체를 다시 만들지는 않는다.

이 순서에는 engineering다운 현실 감각이 담겨 있다. 좋은 recovery 시스템은 모든 error에 가장 무거운 망치를 휘두르지 않는다. 먼저 세밀한 context를 최대한 지키고, 필요할 때만 더 거친 summary로 올라간다.

## 6.3 reactive compact는 recovery가 스스로 무한 loop에 빠지면 안 된다는 사실을 보여 준다

많은 시스템은 recovery를 구현할 때 어리석지만 흔한 실수를 한다. error가 recoverable하다는 이유로 계속 retry하다가 우발적 error를 resource 재난으로 키운다.

Claude Code는 이를 매우 경계한다. `query.ts`의 두 부분에서 이런 태도가 드러난다.

첫 번째는 `hasAttemptedReactiveCompact`다. reactive compact를 이미 시도했다면 같은 종류의 문제가 다시 생겨도 모르는 척 처음부터 반복하지 않는다. compact 뒤에도 해결되지 않았다면 계속 compact하는 것은 같은 실패를 자세만 바꿔 다시 연기할 가능성이 크다는 사실을 엔지니어가 알고 있기 때문이다.

두 번째는 stop hook의 무한 loop guard다. source code의 comment는 매우 직접적이다. `prompt too long` 뒤에도 stop hook이 개입하면 다음과 같은 death spiral이 생길 수 있다.

error -> hook blocking -> retry -> error -> hook blocking

문학적인 표현은 아니지만 많은 문학보다 정직하다. 시스템에서 가장 위험한 error는 failure branch와 recovery branch가 서로 물고 늘어져 끝없이 자신을 복제하는 경우라는 사실을 인정하기 때문이다.

따라서 Claude Code는 `prompt too long`을 recovery할 수 없으면 error를 즉시 surface하고 stop hook을 건너뛴다. 이 상황에서 형식적인 절차를 계속 밟으면 실패에 의식만 더할 뿐이다.

## 6.4 `max_output_tokens` 처리는 recovery가 이어 쓰기를 우선해야 함을 보여 준다

대규모 model 제품에는 출력이 잘리면 먼저 정중하지만 쓸모없는 말을 덧붙이는 나쁜 습관이 있다. “죄송합니다. 방금 내용이 잘렸으니 요약하겠습니다.” 태도는 좋아 보이지만 작업에는 거의 도움이 되지 않는다.

`src/query.ts:1185` 이후에서 Claude Code는 훨씬 engineering system에 가까운 방식으로 처리한다. 먼저 비용이 낮은 recovery를 시도한다. 현재 보수적인 cap을 사용 중이라면 `maxOutputTokensOverride`를 더 높은 값으로 올리고 같은 request를 다시 실행한다. 여기서는 meta message를 넣거나 model이 인사부터 하게 하지 않는다. 먼저 원래 task를 끝낼 기회를 한 번 더 준다.

더 높은 cap으로도 부족하면 두 번째 recovery layer로 넘어간다. model에 meta user message를 하나 추가하며, 요지는 매우 실용적이다.

바로 이어서 작성하라. 사과하지 말고 recap하지 마라. 문장 중간에서 잘렸다면 그 문장부터 계속하고, 남은 작업은 더 작은 단위로 나눠라.

매우 시사적인 system instruction이다. Claude Code가 이해하는 recovery는 사회적인 매끄러움이 아니라 task 연속성을 최대한 보존하는 일이다. 긴 task에서는 이 차이가 크다. 출력이 잘릴 때마다 recap하면 budget을 더 소비하고 의미 drift도 커진다. 결국 시스템은 task 자체가 아니라 task를 수행했던 자신을 계속 회고하게 된다.

따라서 `max_output_tokens`의 좋은 recovery는 대체로 이어 쓰기다. Claude Code는 정중한 설명을 덧붙이기보다 task 연속성을 먼저 보장한다.

## 6.5 autocompact의 circuit breaker는 recovery 시스템 자체도 governance가 필요함을 보여 준다

앞에서 “한 번의 error를 어떻게 recovery할 것인가”를 다뤘다면 `src/services/compact/autoCompact.ts`는 다른 차원의 문제를 다룬다. recovery mechanism 자체가 계속 실패하면 어떻게 할 것인가.

source code의 답은 간단하고 정확하다. 계속 시도하지 마라.

`AutoCompactTrackingState`에는 `consecutiveFailures`가 따로 있다. 실패 횟수가 threshold를 넘으면 `shouldAutoCompact`가 “원칙상 compact할 때”라고 판단해도 시스템은 바로 건너뛴다. source code comment에는 실제로 많은 session이 연속적인 autocompact failure에 막대한 API call을 낭비했다는 과거 data까지 나온다. 그래서 circuit breaker가 필요하다.

circuit breaker의 본질은 현재 상황에서 이 recovery 수단이 더는 효과가 없음을 인정하는 것이다. 성숙한 시스템은 성공할 때 metric을 기록할 뿐 아니라 반복해서 실패할 때 멈출 줄도 알아야 한다. 멈추지 못하는 recovery 시스템은 brake 없는 자동차와 같다. 이론상 둘 다 시스템이라고 부를 수는 있지만 실제로 운행해서는 안 된다.

Harness Engineering 관점에서는 단단한 원칙 하나를 끌어낼 수 있다. 모든 자동 recovery mechanism은 횟수를 셀 수 있고, 시도 수를 제한할 수 있으며, circuit breaker로 중단할 수 있어야 한다. 그렇지 않으면 recovery가 fuse가 아니라 새로운 발화점이 된다.

### circuit breaker invariant

```
assert withheld_error ∈ {prompt_too_long, media_size, max_output_tokens}  # recoverable 집합이 명확하다
assert hasAttemptedReactiveCompact ⇒ skip further reactive compact        # self-loop를 만들지 않는다
assert consecutiveFailures < MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES          # circuit breaker가 작동한다
assert compact aborted by user => not summary_success                      # abort를 성공으로 기록하지 않는다
assert every withheld recoverable_error surfaces iff recovery exhausted    # 보류한 error에는 반드시 출구가 있다
```

### recovery path failure matrix

- **PTL → collapse**: 다음 단계: `recoverFromOverflow()`; 사전 상태: `stagedCollapse > 0`; Trigger: `prompt_too_long`; Threshold: 없음.
- **PTL → compact**: 다음 단계: `tryReactiveCompact()`; 사전 상태: `stagedCollapse = 0`; Trigger: `prompt_too_long`; Threshold: turn마다 한 번.
- **PTL → surface**: 사전 상태: `hasAttemptedReactiveCompact`; Trigger: `prompt_too_long`; 다음 단계: 즉시 surface하고 stop hook 건너뛰기; Threshold: 없음.
- **compact PTL**: 다음 단계: `truncateHeadForPTLRetry()`; 사전 상태: compact 입력이 너무 김; Trigger: 내부 `prompt_too_long`; Threshold: 초기 API round를 묶어서 제거.
- **MOT → cap↑**: 다음 단계: `maxOutputTokensOverride` 높이기; 사전 상태: cap < MAX; Trigger: `max_output_tokens`; Threshold: cap ∈ {보수적, 최대}.
- **MOT → 이어 쓰기**: 다음 단계: meta user msg를 추가하고 이어 쓰기; 사전 상태: cap = MAX; Trigger: `max_output_tokens`; Threshold: recap과 사과 금지.
- **autocompact 연속 실패**: 사전 상태: `consecutiveFailures` ≥ threshold; Trigger: 다시 trigger; 다음 단계: compact를 건너뛰고 surface; Threshold: `threshold = 3`.
- **user abort**: 다음 단계: 남은 결과 소비 + synthetic `tool_result`; 사전 상태: streaming 중 `tool_use`가 미완료; Trigger: Esc; Threshold: 실행 장부를 반드시 닫음.

## 6.6 compact 자체도 실패하므로 “수정 동작”에도 recovery 전략이 필요하다

`compactConversation()`에는 매우 현실적인 순간이 있다. compact request 자체도 `prompt too long`에 걸릴 수 있음을 인정한다.

조금은 블랙 코미디처럼 보인다. context를 줄이기 위해 summary request를 보냈는데 context가 너무 길어서 summary request마저 실패한다. 이런 상황은 한계가 너무 직접적으로 드러나기에 많은 사람이 좋아하지 않는다. 하지만 engineering system이 먼저 해결해야 할 문제는 겉모습을 온전하게 유지하는 것이 아니라 계속 작동하는 것이다.

Claude Code는 `compact.ts`에 `truncateHeadForPTLRetry()`를 도입해 처리한다. compact 입력이 너무 길면 오래된 API round를 앞부분부터 묶어서 제거한 뒤 compact를 retry한다. 사용자가 “compact조차 할 수 없는” 상태에 갇히지 않게 한다.

trade-off는 명확하다. 이 fallback은 손실을 일으키고 history를 버릴 수도 있지만, 사용자가 완전히 막히지 않게 하는 일을 우선한다. source code comment는 이를 last-resort escape hatch라고 솔직하게 표현한다.

이 선택의 가치는 현실적인 제약을 외면하지 않는 데 있다. 시스템이 질식하기 직전이라면 먼저 다시 숨 쉬게 한 뒤 정보 보존 수준을 논의해야 한다. 보기 좋은 판단은 아니지만 매우 실용적이다.

![Claude Code recovery 판단 경로](diagrams/diag-ch06-01-recovery-decision-paths-ko.png)

![Claude Code compact fallback](diagrams/diag-ch06-02-compact-fallbacks-ko.png)

## 6.7 abort semantics는 interrupt도 error recovery의 일부임을 보여 준다

많은 사람이 abort를 사용자 경험의 문제로만 분류하고 error recovery 논의에는 넣지 않는다. runtime 관점에서 interrupt는 올바르게 회수해야 하는 failure state다.

Claude Code는 두 계층에서 이를 처리한다. `query.ts`에서는 streaming interrupt가 먼저 `StreamingToolExecutor.getRemainingResults()`를 소비하고, 미완료 상태로 남은 `tool_use`를 위해 synthetic `tool_result`를 만든다. `compact.ts`는 compact의 abort controller를 forked agent에 전달하고 `APIUserAbortError`를 처리해 “Esc로 취소된 compact”가 성공한 summary로 잘못 집계되지 않게 한다.

interrupt는 단순히 “사용자가 더 보기 싫어졌다”는 뜻이 아니라 올바른 마무리가 필요한 state transition이다. exception만 처리하고 interrupt를 무시하는 error recovery는 의미상 반쯤 깨진 실행 흔적을 대량으로 남긴다. 당장은 아무도 확인하지 않아도 장기적으로는 모두 문제의 씨앗이 된다.

## 6.8 error 처리가 실제로 보호하는 것은 실행 서사의 일관성이다

Claude Code의 error와 recovery에 대한 이해에는 자주 간과되는 목표가 하나 있다. 실행 서사의 일관성을 지키는 것이다. 방금 무엇을 시도했고 왜 실패했으며 어떤 recovery path를 사용했고, 이제 계속할지 멈출지 다른 경로로 갈지를 시스템이 여전히 설명할 수 있어야 한다.

`query.ts`의 `transition.reason`, `maxOutputTokensRecoveryCount`, `hasAttemptedReactiveCompact`, compact boundary, synthetic error message는 이 서사가 끊어지지 않게 하는 anti-amnesia mechanism이다. 서사의 일관성이 없는 시스템은 겉으로 text를 계속 출력하면서도 내부에서는 무너진다. 오늘 사용자는 의미 없는 몇 문장을 보고, 내일 운영자는 hook retry와 compact retry의 인과관계를 풀지 못하며, 모레 팀은 시스템이 무엇을 겪었는지 설명하지 못한다. error recovery가 실제로 복구하는 것은 시스템이 자신의 행동을 설명하는 능력이다. 이 능력이 끊기면 engineering object는 불투명한 마술로 퇴화한다.

## 6.9 source code에서 끌어낼 수 있는 여섯 번째 원칙

이 장은 마지막에 한 문장으로 정리할 수 있다.

> agent 시스템의 신뢰성은 error 뒤에도 설명 가능하고, 경계가 있으며, 계속할 수 있는 실행 질서를 유지하는 데서 드러난다.

Claude Code source code의 여러 부분이 이 판단을 함께 뒷받침한다.

- `query.ts`는 recoverable error를 잠시 보류하고 recovery branch가 먼저 변환하도록 한다. error는 우선 복구를 시도해야 한다는 뜻이다.
- `prompt too long` recovery는 collapse drain 뒤에 reactive compact를 배치한다. 비용과 파괴성에 따라 recovery path를 계층화했다는 뜻이다.
- `hasAttemptedReactiveCompact`와 stop hook guard는 무한 loop를 명시적으로 막는다. recovery 자체도 governance가 필요하다는 뜻이다.
- `max_output_tokens`는 먼저 cap을 높이고 model에 바로 이어 쓰라고 요구한다. recovery의 목표가 정중한 동작을 덧붙이는 것이 아니라 task를 이어 가는 데 있다는 뜻이다.
- `autoCompact.ts`의 consecutive failure와 circuit breaker는 자동 recovery에 중단 장치가 필요함을 보여 준다.
- `compact.ts`는 compact 자체의 `prompt too long`에도 degradation path를 둔다. 수정 동작 자체에도 recovery 전략이 필요하다는 뜻이다.

engineering 원칙으로 정리하면 다음과 같다. recovery path는 하나의 무거운 수단이 아니라 여러 층으로 구성한다. recovery logic에는 self-loop guard가 필요하다. 자동 recovery는 횟수를 세고 circuit breaker로 멈출 수 있어야 한다. 출력이 잘리면 summary보다 이어 쓰기를 우선한다. interrupt도 의미상 마무리가 필요한 failure state다. 신뢰성은 error 뒤에도 시스템이 자신의 행동을 설명할 수 있는지로 증명된다.

다음 장에서는 더 까다로운 문제인 multi-agent와 verification으로 들어간다. 시스템이 “스스로 실패하고 스스로 recovery하는” 단계를 넘어 다른 agent에 task를 맡기고 결과를 다시 검증하기 시작하면 error와 recovery는 single-thread 질서가 아니라 조직 설계의 문제가 된다. 이제 마주하는 것은 하나의 model이 실수하는 문제가 아니라, 불안정한 여러 실행 주체가 서로를 어떻게 제약할 것인가다.
