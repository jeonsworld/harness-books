# 제3장 Query Loop: agent 시스템의 심장박동

## 3.1 agent 시스템의 성숙도를 보려면 먼저 loop가 있는지 확인하라

코드를 작성하는 model을 강화된 질의응답 API로 보는 것은 가장 흔한 실수다. 시스템이 tool을 호출하고, 여러 turn에 걸쳐 실행하고, interrupt를 처리하고, 상태를 저장하고, context를 compact하기 시작하면 “한 번 묻고 한 번 답하는” 방식은 더 이상 통하지 않는다. Claude Code는 agent가 지속적이고 상태를 가진 실행 과정에 의존한다는 사실을 구조적으로 분명히 인정한다.

`src/query.ts:219`의 `query()`는 껍데기일 뿐이고, 진짜 중요한 것은 `src/query.ts:241`의 `queryLoop()`다. 이 함수는 반복 사이의 상태를 유지하고, 먼저 사전 governance를 수행한 다음 streaming 단계로 들어간다. model이 응답한 뒤에는 tool 실행, recovery, compact, 다음 turn 계속, 종료 가운데 어느 경로로 갈지 결정한다.

![Claude Code query loop 핵심 흐름](diagrams/diag-ch03-01-query-loop-core-ko.png)

핵심 용어는 lifecycle이다. 어떤 시스템을 agent라고 부를 수 있는지는 말을 잘하는지가 아니라, 여러 turn이 지난 뒤에도 자신이 무엇을 하고 있는지 아는지에 달려 있다.

## 3.2 상태는 핵심 업무다

많은 시스템은 설계 초기에 상태를 짐으로 여기고, stateless한 구조가 더 우아하다고 생각하는 경향이 있다. agent 시스템에서는 이런 선호가 별 의미가 없다. 실제 workflow에 들어가는 순간 상태는 자연스럽게 생긴다. 상태를 무시한다고 상태가 사라지는 것이 아니라, 관리하기 더 어려운 형태로 되돌아올 뿐이다.

Claude Code의 태도는 명확하다. `src/query.ts:203`부터 `:217`까지를 보면 query loop의 mutable state가 분명하게 정의되어 있다.

- `messages`
- `toolUseContext`
- `autoCompactTracking`
- `maxOutputTokensRecoveryCount`
- `hasAttemptedReactiveCompact`
- `pendingToolUseSummary`
- `stopHookActive`
- `turnCount`
- `transition`

`src/query.ts:268`에 이르면 이 상태들은 query loop가 시작될 때 하나의 `State` object로 조립되고, 이후 각 continue branch에서 한 덩어리로 갱신된다.

Claude Code는 recovery, compact, budget, hook, turn count를 제각각인 local variable에 흩어 놓지 않는다. 이 모두가 “이번 turn이 끝난 뒤 다음 turn을 어떻게 이어 갈 것인가”를 결정하는 기반이라고 인정한다. Script는 이 단계가 끝났는지만 신경 쓰면 되지만, agent 시스템은 이 단계가 실패한 뒤에도 다음 단계가 앞서 남은 상태를 이어받을 수 있는지까지 살펴야 한다.

### 골격: queryLoop() (skeleton)

```
// skeleton: queryLoop()  (src/query.ts:203–1305)
state = { messages, toolUseContext, autoCompactTracking,
          maxOutputTokensRecoveryCount, hasAttemptedReactiveCompact,
          pendingToolUseSummary, stopHookActive, turnCount, transition }

while not done(state):
    govern_input(state)                 // prefetch / snip / microcompact / collapse / autocompact
    events = stream_model(state)
    for e in events:
        if e.is(tool_use):  schedule(e, state.toolUseContext)
        if e.is(api_error): return surface(e)
    if interrupted:
        drain_tools_with_synthetic_results(state); break
    state = advance(state, recover_if_needed(state))

assert state.turnCount_{t+1} >= state.turnCount_t            # 상태는 단조 증가한다
assert every emitted tool_use has a matching tool_result     # 실행 장부는 닫혀야 한다
assert hasAttemptedReactiveCompact ⇒ no further compact      # self-loop를 막는다
```

## 3.3 Query loop의 첫 번째 책임은 입력 governance다

agent 시스템을 밖에서 보면 핵심 동작이 “model 호출”이라고 생각하기 쉽다. 그러나 engineering 관점에서 더 중요한 것은 종종 model 호출 전에 이어지는 긴 정리 과정이다. Claude Code는 `queryLoop()` 안에서 이를 분명히 보여 준다.

정식으로 model stream에 들어가기 전에 시스템은 다음 작업을 먼저 수행한다.

- 관련 memory prefetch 시작, `src/query.ts:297`
- skill(실행 semantics를 가진 재사용 가능한 workflow module) discovery prefetch, `src/query.ts:323`
- compact boundary 이후의 유효한 message 자르기, `src/query.ts:365`
- tool result budget 적용, `src/query.ts:369`
- history snip 수행, `src/query.ts:396`
- microcompact 수행, `src/query.ts:412`
- context collapse 수행, `src/query.ts:428`
- 마지막으로 autocompact 시도, `src/query.ts:453`

이 순서 자체가 하나의 architecture 선언이다. Claude Code가 “context governance”를 “model reasoning”보다 앞에 둔다는 뜻이다. 혼란을 질서로 바꾸는 책임을 model에 넘기지 않고 runtime이 먼저 정리한 뒤, 더 깨끗한 입력을 model에 전달한다.

이는 매우 중요하다. 많은 시스템이 정반대로 작동하기 때문이다. 대량의 context를 먼저 밀어 넣고 무엇이 중요하고 중요하지 않은지는 model이 알아서 판단하기를 기대한다. 편해 보이지만 실제로는 runtime이 져야 할 책임을 확률 분포에 떠넘기는 방식이다.

Claude Code의 방식은 전통적인 engineering 절차에 더 가깝다. 먼저 작업 현장을 정리하고 나서 실행한다. 세련되어 보이려 하지는 않지만 대체로 더 안정적이다.

## 3.4 model 호출은 loop의 한 단계일 뿐, loop 자체가 아니다

앞선 governance 작업을 모두 마친 뒤에야 Claude Code는 model 호출 단계로 들어간다. 이 단계는 `src/query.ts:652` 이후에 나타난다. 여기서 따로 짚어야 할 세부 사항이 하나 있다. 시스템은 완성된 결과 하나를 동기적으로 받는 대신 `for await`으로 model 출력을 streaming 방식으로 소비한다.

이는 Claude Code에서 model 출력이 단순한 “최종 답변”이 아니라 event stream이라는 뜻이다. Event에는 다음 항목이 포함될 수 있다.

- assistant text
- `tool_use` block
- usage update
- stop reason
- API error

이 점은 `src/query.ts:826` 이후에 특히 분명하다. 시스템은 assistant message를 저장하고 그 안에서 `tool_use` block을 추출하며, follow-up이 필요한지 결정한다. streaming이 진행되는 동안 tool을 `StreamingToolExecutor`에 보낼 수도 있다.

engineering 관점에서 보면 이는 근본적인 변화다. model 출력을 event stream으로 다루는 순간 architecture는 단순한 “request-response”가 아니라 “구동-조정-피드백” 과정에 가까워진다. streaming의 의미도 단지 몇 글자를 더 일찍 보여 주는 데 있지 않다. model 출력이 완전히 끝나기 전부터 runtime이 다음 실행을 배치할 수 있게 해 준다.

그래서 model 호출 자체가 아니라 query loop가 agent 시스템의 심장박동이다. model 호출은 한 번의 심장박동 안에서 일어나는 한 번의 수축일 뿐이다. 시스템을 계속 움직이는 것은 입력을 받는 방법, stream을 소비하는 방법, tool을 조정하는 방법, 실패에서 recovery하는 방법, 다음 turn으로 넘어갈 시점을 함께 관리하는 전체 loop다.

## 3.5 심장박동은 interrupt를 처리해야 한다. 그렇지 않으면 관성에 불과하다

진짜 심장박동은 계속 뛸 수 있을 뿐 아니라 필요할 때 멈출 수도 있어야 한다. 멈추지 못한다면 시스템에 남는 것은 관성뿐이다.

Claude Code의 interrupt 처리는 매우 구체적이다. `src/query.ts:1011` 이후에서 시스템은 streaming abort를 먼저 처리한다. `streamingToolExecutor`가 활성화되어 있다면 남은 결과를 먼저 소비하고 synthetic `tool_result`를 생성해, 이미 발행된 `tool_use`에 짝이 되는 결과가 빠지지 않게 해야 한다. 그렇지 않으면 `yieldMissingToolResultBlocks()`로 interrupt 설명을 능동적으로 보충한다.

여기에는 기본적인 engineering 원칙이 있다. 시스템이 외부에 어떤 실행을 약속했다면 interrupt가 들어와도 장부를 마감해야 한다. 사용자가 중간에 멈췄다는 이유로 앞서 발생한 `tool_use`가 없었던 일인 것처럼 다룰 수 없다. 외부 시스템, UI, transcript에는 일관된 인과관계가 필요하다. 결과가 “중단됨”이라 하더라도 완전한 형태로 중단되어야 한다.

agent 시스템이 여러 tool과 여러 turn을 다루기 시작하면 외부 세계가 요구하는 것은 “최종 답변이 있는가”에 그치지 않는다. “남은 실행 흔적을 설명할 수 있는가”까지 요구한다. 설명할 수 없는 실행 흔적은 결국 운영 문제나 audit 문제, 혹은 팀의 누구도 설명하지 못하는 장기적 위험이 된다.

따라서 interrupt 처리는 runtime의 기본 책임이다. 시작한 동작에는 마무리가 필요하며, 그 마무리가 “완료하지 못함”이어도 마찬가지다.

## 3.6 심장박동은 recovery도 처리해야 한다. 그렇지 않으면 취약한 반복 작업일 뿐이다

interrupt가 외부 세계에서 들어온 돌발 상황이라면 recovery는 시스템 내부에 미리 남겨 둔 여유다. recovery 능력이 없는 loop는 겉으로 아무리 깔끔해도 결국 같은 문제를 드러낸다. 운이 좋기를 설계라고 착각했다는 점이다.

Claude Code의 recovery는 단순한 retry가 아니라 단계적으로 진행된다. 대표적인 사례가 `prompt too long`과 `max_output_tokens`다.

`src/query.ts:1065` 이후에서 시스템은 마지막 assistant message가 보류된 `prompt too long`인지 먼저 확인한다. 그렇다면 context collapse가 대기 중인 collapse를 먼저 반영하도록 시도한다. 이 과정은 `:1086`부터 `:1116`까지다. 그래도 부족하면 `:1119`부터 `:1166`까지의 reactive compact로 들어간다. 즉, 비용과 파괴성이 낮은 방법부터 높은 방법까지 차례로 recovery를 시도한다.

`max_output_tokens`도 같은 방식으로 처리한다. `src/query.ts:1185` 이후에서 시스템은 먼저 token cap을 높인다. 그래도 충분하지 않으면 잘린 지점부터 작업을 계속하라는 meta message를 model에 추가한다. 먼저 사과하거나, 먼저 요약하거나, 보기 좋은 빈말을 쓰게 하지 않는다.

이 부분은 Claude Code의 설계 태도를 잘 보여 준다. recovery를 model 실패 뒤에 덧붙이는 예의 바른 동작이 아니라 runtime 주 경로의 일부로 본다. recovery의 목적은 시스템에 작업을 계속할 기회를 주는 것이다. 실제 engineering에서는 겉으로 매끄러워 보이는 것보다 작업을 이어 갈 수 있는지가 대체로 더 중요하다.

## 3.7 Stop condition이 하나뿐이면 실패와 완료를 혼동한다

일반적인 질의응답 시스템의 stop condition은 간단하다. 답변이 있으면 끝난다. agent 시스템은 이렇게 안일할 수 없다. 한 session에서 “현재 turn이 끝났다”는 말은 “task를 완료했다”는 뜻도, “시스템이 성공했다”는 뜻도 아니다.

Claude Code의 query loop는 적어도 다음 상황을 구분한다.

- Streaming이 정상 완료됐지만 `tool_use`가 있어 follow-up이 필요한 경우
- `tool_use`가 없어 stop hook과 후속 판단으로 들어가는 경우
- 사용자가 interrupt한 경우
- `prompt too long` recovery가 시작된 경우
- `max_output_tokens` recovery가 시작된 경우
- stop hook의 block 때문에 loop에 다시 들어가는 경우
- API error를 그대로 반환하는 경우

이 흐름은 `src/query.ts:1062`부터 `:1305`까지 이어진다. 특히 `:1267`부터 `:1305`까지의 stop hook 부분에서는 “compact 뒤에도 여전히 너무 길고, hook에 막힌 뒤 다시 compact를 반복하는” 무한 loop를 별도로 방지한다.

이 대목은 주의 깊게 볼 필요가 있다. 많은 시스템에는 “실패하면 retry한다”는 소박한 생각 하나뿐이다. Claude Code는 retry 자체도 governance가 필요한 행동이라고 인정한다. 시스템은 왜 retry하는지, 이미 무엇을 시도했는지, 어떤 보호 상태를 reset하면 안 되는지, 어떤 상황이 무한 loop로 이어지는지 알아야 한다. 이러한 판단이 “계속 시도하는 시스템”과 “더는 시도하면 안 될 때를 아는 시스템”을 구분한다.

### Stop condition matrix (failure matrix)

- **stream 정상 종료 + `tool_use`**: 사전 상태: 완료되지 않은 tool_use가 있음; Trigger: stop reason; 다음 단계: follow-up 후 tool 실행.
- **stream 정상 종료, `tool_use` 없음**: 사전 상태: pending tool 없음; Trigger: stop reason; 다음 단계: stop hook 진입.
- **사용자 interrupt**: 사전 상태: 어떤 상태든 가능; Trigger: abort signal; 다음 단계: remaining result를 소비하고 synthetic tool_result를 yield.
- **`prompt_too_long`**: 사전 상태: compact를 시도하지 않음; Trigger: recoverable error; 다음 단계: collapse / reactive compact 실행.
- **`max_output_tokens`**: 사전 상태: cap이 최댓값 미만; Trigger: stop reason; 다음 단계: `maxOutputTokensOverride`를 높여 다시 실행.
- **`max_output_tokens`**: 사전 상태: cap이 최댓값; Trigger: stop reason; 다음 단계: meta user msg를 추가하고 계속 작성.
- **stop hook block + PTL 재발**: 사전 상태: `hasAttemptedReactiveCompact`; Trigger: double failure; 다음 단계: stop hook을 건너뛰고 error를 surface.
- **API error**: 사전 상태: —; Trigger: api_error; 다음 단계: retry 없이 즉시 반환.

## 3.8 QueryEngine은 이 구조가 conversation lifecycle에 속한다는 사실을 보여 준다

`queryLoop()`만으로 설명이 부족하다면 `QueryEngine`의 존재가 이를 더 직접적으로 증명한다.

`src/QueryEngine.ts:176`부터 source code에는 다음과 같이 명시되어 있다.

> QueryEngine owns the query lifecycle and session state for a conversation.

![Claude Code QueryEngine turn 흐름](diagrams/diag-ch03-02-queryengine-turn-flow-ko.png)

![Claude Code QueryEngine 상태 전달](diagrams/diag-ch03-03-queryengine-state-carryover-ko.png)

이 문장은 이 장의 요점을 분명하게 말해 준다. `QueryEngine`이 관리하는 것은 한 번의 호출이 아니라 conversation의 query lifecycle이다. `src/QueryEngine.ts:180`은 한 `QueryEngine`이 하나의 conversation에 대응하고, `submitMessage()`를 호출할 때마다 같은 conversation 안에서 새 turn이 시작되며 상태가 계속 보존된다고 설명한다.

`src/QueryEngine.ts:675` 이후에서 `QueryEngine`은 준비된 `messages`, `systemPrompt`, `userContext`, `systemContext`, `toolUseContext`를 `query()`에 함께 넘긴다. 그런 다음 assistant, user, compact boundary message를 transcript에 다시 기록한다.

이는 query loop가 conversation 시스템의 진짜 실행 중심이라는 뜻이다. 바깥의 UI, SDK, session persistence가 모두 이 loop를 중심으로 돈다. Claude Code의 설계를 이해하려면 어떤 tool이 있는지 나열하거나 prompt에 무엇이 쓰였는지만 봐서는 안 된다. 결국 이 loop가 앞서 정의된 제약을 어떻게 연속적인 행동으로 바꾸는지 살펴야 한다.

## 3.9 source code에서 끌어낼 수 있는 세 번째 원칙

이 장은 마지막에 한 문장으로 정리할 수 있다.

> agent 시스템의 핵심 역량은 recovery 가능한 실행 loop를 유지하는 것이다.

앞 절의 skeleton, invariant, stop condition matrix가 이미 근거를 차례로 보여 주었다. 마지막에는 한 가지만 남긴다. 성숙한 agent의 “심장박동”은 여러 turn에 걸친 상태, 입력 governance, streaming 소비, interrupt 장부, 그리고 {완료, 실패, recovery, 계속}의 구분을 동시에 관리할 수 있어야 한다. 이런 구조가 없는 시스템도 멋진 demo를 만들 수는 있지만, runtime이라기보다 일회성 공연에 가깝다.

다음 장에서는 이 심장박동이 외부 세계와 가장 직접적으로 만나는 지점인 tool, permission, interrupt를 다룬다. 이번 장이 loop가 필요한 이유를 설명했다면, 다음 장은 loop가 tool을 갖는 순간 왜 절제를 배워야 하는지 설명한다.
