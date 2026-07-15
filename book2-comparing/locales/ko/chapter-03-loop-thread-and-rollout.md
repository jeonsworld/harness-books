# 제3장 심장박동은 어디에 있는가: query loop와 thread, rollout, state 비교

![연속성 비교 그림](diagrams/diag-02-continuity-comparison-ko.png)

## 3.1 agent system의 핵심은 연속성이다

agent system을 "여러 turn의 chat"으로 보는 것은 database를 "참을성 좋은 수첩"으로 보는 것과 같다. 실제 architecture의 난점을 가린다. agent system에서 정말 어려운 문제는 연속성, 즉 이전 turn의 작업과 state를 끊기지 않게 이어 가는 능력이다. 지난 turn의 작업을 이번 turn에서 어떻게 이어 갈지, tool result를 어떻게 되돌려 넣을지, interrupt 뒤에 어떻게 마무리할지, 너무 길어진 context를 어떻게 정리할지, failure 때 retry할지 사실대로 보고할지를 결정해야 한다. 이런 판단이 system을 단순히 tool call을 지원하는 질의응답 interface가 아니라 agent로 만든다. 이 지점에서 드러나는 Claude Code와 Codex의 차이는 어떤 기능 대조보다 의미가 크다.

## 3.2 Claude Code: 연속성을 main loop에 담는다

Claude Code의 중심축은 `query()`와 `queryLoop()` 주변에 있다. 현재 message sequence, tool use context, compact tracking, output token recovery count, pending summary, turn count, transition 같은 핵심 문제를 loop state에 담는다. "agent가 어떻게 계속 살아 있는가"라는 질문에 runtime 방식으로 답하는 셈이다. 연속성은 주로 query loop, 즉 매 turn model과 tool을 반복 실행하는 runtime heartbeat가 유지한다. system의 골격은 강한 외부 state model로 실행을 구동하기보다 스스로 계속 보정하는 session engine에 가깝다. 장점은 현실적이다. tool return order, output truncation, prompt too long, history snip, microcompact, 사용자 개입 같은 실제 문제는 모두 loop 안에서 생긴다. Claude Code는 이를 피하지 않고 loop 내부의 정상적인 state로 다룬다. 이 설계에는 engineering 현장의 거친 질감이 있다. 우아하지는 않아도 대개 더 안정적이다.

## 3.3 Codex: 연속성을 thread, rollout, state bridge로 나눈다

Codex는 장부에 더 가깝다. `core/src/lib.rs`에서 연속성은 `codex_thread`, `thread_manager`, `rollout`, `state_db_bridge`, `state`, `message_history`로 분산된다. 여기서 thread는 지속되는 대화 단위이고 rollout은 기록 가능한 실행 전개다.

![Codex thread, turn, state 상세 그림](diagrams/diag-06-codex-thread-state-detail-ko.png)

`sdk/typescript/src/thread.ts`에서 thread는 외부 개발자가 직접 다루는 first-class 개념이다. `Thread`는 `id`를 가지며 `runStreamed()` 또는 `run()`을 실행하고, `thread.started`가 thread ID를 되돌려 준다. approval policy, working directory, sandbox mode, network access, additional directories 같은 turn 단위 조건도 긴밀하게 결합된 명시적 parameter다. state의 책임 소재는 매우 구체적이다. `runStreamedInternal()`은 먼저 `normalizeInput()`으로 text와 image를 분리하고, `createOutputSchemaFile()`로 schema file을 준비한 다음 `threadId`, `approvalPolicy`, `sandboxMode`, `workingDirectory`, `networkAccessEnabled`, `additionalDirectories`를 함께 `_exec.run()`에 보낸다. `thread.started` event를 받으면 object가 `_id`를 갱신한다. thread는 바깥을 감싼 wrapper가 아니라 turn 단위 실행 semantics가 실제로 통과하는 계층이다. 연속성은 더 이상 "loop가 계속 돈다"는 뜻만이 아니다. "하나의 thread가 명시적인 state 구조에 계속 기록되고 제약된다"는 뜻이다. rollout은 각 turn의 실행 전개를 기록하는 단위로, Codex가 replay, index, persistence, session 밖에서의 visibility를 중시한다는 사실을 특히 잘 보여 준다. 그래서 system은 현장 대화 관리자보다 실행 기록기에 더 가깝다.

## 3.4 차이는 state의 책임 소재에 있다

Claude Code에도 state가 있고 Codex에도 loop가 있다. 차이는 존재 여부가 아니라 책임 소재다. Claude Code는 state의 책임을 query loop에 더 많이 둔다. "session을 어떻게 이어 갈 것인가"를 runtime의 핵심 문제로 보고 많은 일을 loop 안에서 직접 해결한다. Codex는 state의 책임을 thread와 rollout 구조에 더 명확히 둔다. 연속성은 내부 control flow의 부산물이 아니라 thread와 state infrastructure가 맡는 명시적 사실이어야 한다. 그래서 TypeScript SDK의 `Thread`는 이미 제품 개념이며, 개발자는 이를 중심으로 agent turn을 직접 사고한다. 반면 Claude Code의 query loop는 engine room에 더 가깝다. 중요하지만 반드시 사용자 mental model의 중심일 필요는 없다.

### 불변 조건: 연속성의 책임 소재 (invariants)

```
// Claude Code (source: src/query.ts)
assert loop owns {messages, toolUseContext, compactTracking, turnCount}
assert every loop iteration recomputes "what matters now"
assert pending tool_use는 같은 loop iteration 안에서 닫히거나 synthetic 결과로 보완됨

// Codex (source: core/src/lib.rs, sdk/typescript/src/thread.ts)
assert thread.id is stable across runs; rollout records every turn
assert turn-level {approvalPolicy, sandboxMode, workingDirectory}가 exec.run() input에 명시됨
assert thread.started event가 모든 tool call보다 먼저 emitted
assert state_db_bridge persistence가 main loop 종료보다 먼저 완료됨
```

### interrupt와 pending tool_use의 failure matrix

- **사용자 interrupt + 실행 중인 tool**: 이전 state: 닫히지 않은 tool_use; trigger: 사용자 abort; Claude Code의 다음 동작: loop 안에서 tool_result를 synthesize하고 기록을 닫음; Codex의 다음 동작: thread 계층에서 abort하고 rollout interrupted event를 기록.
- **model output truncation**: 이전 state: max_output_tokens; trigger: 상한 도달; Claude Code의 다음 동작: cap을 높이거나 meta user msg를 추가해 계속 실행; Codex의 다음 동작: thread가 truncation을 기록하고 caller가 turn을 다시 시작.
- **prompt too long**: trigger: `prompt_too_long`; 이전 state: 비대해진 session; Claude Code의 다음 동작: loop 안에서 collapse / reactive compact / surface; Codex의 다음 동작: thread_manager가 history를 줄인 뒤 다음 turn 실행.
- **process restart**: Codex의 다음 동작: rollout + state_db_bridge가 thread.id 기준으로 replay; 이전 state: session 도중 crash; trigger: crash / kill; Claude Code의 다음 동작: 외부 PR / Git으로 재구성하며 loop state는 잃기 쉬움.
- **recovery failure**: 이전 state: 연속된 compact failure; trigger: circuit breaker threshold; Claude Code의 다음 동작: stop hook을 건너뛰고 failure를 사실대로 보고; Codex의 다음 동작: state bridge error를 반환하고 thread 기록을 보존.

## 3.5 recovery와 auditability에 미치는 영향

state를 두는 위치는 recovery와 auditability, 즉 실행 기록을 감사하고 추적할 수 있는 정도에 직접 영향을 준다. Claude Code의 recovery는 현장과 가깝다는 데 강점이 있다. reactive compact, token 상한 recovery, tool interrupt 처리 같은 여러 문제를 loop 안에서 찾아 고친다. 더 높은 state model로 옮긴 뒤 rollback을 고민할 필요가 없다. Codex의 recovery는 state를 추적할 수 있다는 데 강점이 있다. thread에는 ID가 있고 rollout에는 기록이 있으며 state bridge와 message history가 더 분명한 외부 구조를 제공한다. 그래서 system은 "지난 turn에 정확히 무슨 일이 있었는가"에 답하기 쉽다. `core/src/lib.rs`에는 이런 archive 중심의 사고가 선명하다. `CodexThread`뿐 아니라 `ThreadManager`, `RolloutRecorder`, `state_db_bridge`, `message_history`까지 명시적으로 export한다. system이 이런 기관을 root module의 출구 가까이에 둔 것은 연속성이 loop의 부산물이 아니라 infrastructure 자체임을 인정한다는 뜻이다. 간단히 말해 Claude Code는 현장의 긴급 대응팀과 같고, Codex는 archive system을 갖춘 dispatch center와 같다. 앞쪽은 실행을 계속 유지하는 데 강하고, 뒤쪽은 실행이 어떻게 유지되었는지 설명하는 데 강하다.

## 3.6 product와 팀 interface에 미치는 영향

책임이 loop에 있으면 팀은 runtime 문제를 중심으로 작업을 조직한다. 어떤 error에 recovery가 필요한지, 어떤 action을 interrupt해야 하는지, compact를 언제 trigger할지, tool result를 main conversation으로 어떻게 돌려보낼지를 다룬다. 책임이 thread와 state 구조에 있으면 팀은 interface와 governance를 중심으로 작업을 조직한다. thread lifecycle, rollout에 남길 event, state store의 위치, approval policy를 turn 단위 option으로 만드는 방법을 다룬다. 따라서 Claude Code는 먼저 agent가 일하게 만든 뒤 제도를 심는 쪽에 가깝고, Codex는 먼저 제도 interface를 세운 뒤 그 안에서 agent가 일하게 하는 쪽에 가깝다.

## 3.7 이 장의 결론

이 장의 결론은 명확하게 쓸 수 있다.

> Claude Code의 연속성은 query loop가 더 많이 담당하고, Codex의 연속성은 thread, rollout, state infrastructure가 더 많이 담당한다.

앞쪽은 runtime heartbeat를 강조한다.

뒤쪽은 persisted session substrate, 즉 기록으로 지속되는 session 기반을 강조한다.

이는 미학의 차이가 아니라 system 권한의 배분이다. 연속성을 소유하는 주체가 Harness의 중심을 정의한다.

다음 장에서는 가장 단단한 계층인 tool, sandbox, approval, exec policy를 살펴본다. 이 단계에 이르면 shell은 문체에 관심이 없으므로 낭만적인 설명도 대개 저절로 물러난다.
