# 제7장 multi-agent와 verification: 분업과 검증으로 불안정성 관리하기

## 7.1 single-agent가 일정 수준을 넘으면 문제는 “할 수 있는가”에서 “어떻게 나눌 것인가”로 바뀐다

single-agent의 작은 모순은 인내심으로 가릴 수 있지만 task가 커지면 research, implementation, verification이 하나의 context chain에서 budget과 attention, 서사의 중심을 두고 경쟁한다. multi-agent는 자연스러운 답처럼 보이지만 비용이 작지 않다. 제약 없는 병렬 실행은 single-agent의 혼란을 여러 벌로 복사할 뿐이다. 진짜 어려운 일은 각 agent의 불안정성을 격리하면서 결과를 다시 하나로 조직하는 것이다.

Claude Code source code는 이 문제를 냉정하게 본다. subagent를 “말하는 창 하나를 더 여는 것”으로 취급하지 않고, cache boundary, state boundary, verification 책임, cleanup 책임을 명확히 해야 하는 관리된 실행 과정으로 본다.

## 7.2 forked agent의 첫 번째 원칙은 cache-safe다

`src/utils/forkedAgent.ts`의 시작 부분에는 Claude Code가 subagent를 실제로 어떻게 이해하는지 잘 보여 주는 comment가 있다. forked agent utility의 책임은 다음과 같다.

1. parent agent와 cache-critical parameter를 공유해 prompt cache hit를 보장한다.
2. 전체 query loop의 usage를 추적한다.
3. metric을 기록한다.
4. mutable state를 격리해 main loop를 방해하지 않는다.

네 항목 가운데 가장 먼저 나오는 것이 “cache-critical parameter 공유”다. 우연이 아니다. Claude Code에서 fork는 runtime 수준의 통제된 분기라는 뜻이다. 분기라면 어떤 parameter가 parent request와 같아야 하는지 매우 중요하다. 그렇지 않으면 prompt cache 공유가 깨지고 비용과 latency가 즉시 나빠진다.

`CacheSafeParams`에는 다음 요소가 명확하게 나열되어 있다.

- `systemPrompt`
- `userContext`
- `systemContext`
- `toolUseContext`
- `forkContextMessages`

`maxOutputTokens`를 함부로 바꾸지 말라는 주의도 따로 있다. thinking config도 영향을 받고, thinking config는 다시 cache key의 일부가 되기 때문이다.

이 설계는 multi-agent가 우선 runtime 경제성의 문제임을 보여 준다. child agent가 매번 parent context를 처음부터 다시 token으로 태운다면 병렬로 효율을 높이는 듯 보여도 실제로는 낭비를 병렬화할 뿐이다. Claude Code가 이 지점에서 먼저 해결하는 문제는 cache를 망가뜨리지 않고 fork하는 방법이다.

### 골격: forkAgent() (skeleton)

```
// 골격: forkAgent()  (소스: src/utils/forkedAgent.ts, src/utils/createSubagentContext.ts)
params = CacheSafeParams {
    systemPrompt, userContext, systemContext,
    toolUseContext, forkContextMessages        // parent와 같아야 prompt cache hit를 유지한다
}
ctx = createSubagentContext(parent):
    readFileState  := clone(parent.readFileState)              // 기본값은 격리다
    abortController := new ChildAbortController(parent)        // child controller를 parent에 연결한다
    getAppState    := wrap(parent.getAppState, suppress_prompt)
    setAppState    := noop                                     // 기본값은 read-only다
    nestedMemoryAttachmentTriggers := new Set()
    loadedNestedMemoryPaths         := new Set()
if opt_in.shareAbortController:  ctx.abortController := parent.abortController
if opt_in.shareSetAppState:      ctx.setAppState      := parent.setAppState
hooks.fire(SubagentStart, { agent_id, agent_type })
track_usage(parent, child)
defer hooks.fire(SubagentStop,  { agent_transcript_path })     // lifecycle은 반드시 닫혀야 한다
```

### invariant

```
assert child.CacheSafeParams == parent.CacheSafeParams         # fork가 prompt cache를 깨뜨리지 않는다
assert child.mutable_state isolated unless opt_in.share_*       # 공유는 반드시 명시해야 한다
assert parent.abort ⇒ propagate(child.abort)                    # parent가 종료되면 child도 종료된다
assert SubagentStart fired ⇒ SubagentStop fired eventually      # lifecycle을 닫는다
assert verification_worker ≠ implementation_worker              # verification과 implementation 역할을 분리한다
```

## 7.3 state isolation은 subagent가 먼저 오염을 줄여야 함을 보여 준다

forked agent의 두 번째 핵심은 `createSubagentContext()`에 있다. source code는 기본 동작을 매우 직접적으로 설명한다. 기본적으로 모든 mutable state를 격리해 parent를 방해하지 않는다.

기본적으로 다음 작업을 수행한다.

- `readFileState`를 먼저 clone한다.
- `abortController`는 직접 공유하지 않고 child controller를 만든다.
- `getAppState`를 감싸 subagent가 permission prompt를 띄우지 않게 한다.
- `setAppState`는 기본적으로 no-op이다.
- `nestedMemoryAttachmentTriggers`, `loadedNestedMemoryPaths` 같은 set을 새로 만든다.

`shareSetAppState`, `shareSetResponseLength`, `shareAbortController` 같은 callback은 명확하게 opt-in한 경우에만 공유한다.

이 설계는 multi-agent를 만들 때 많은 사람이 놓치는 사실을 드러낸다. subagent의 가장 큰 가치는 자신의 국지적인 혼란이 main thread를 오염시키지 않게 할 수 있다는 점이다. research 중의 오판, 임시로 읽은 file state, 일회성 reasoning branch, 진행 중인 tool decision을 모두 main context에 바로 써 버리면 더 빠르게 더러워질 뿐이다.

Claude Code의 태도는 명확하다. 공유에는 명시적인 동의가 필요하고, 격리는 기본 윤리다. chat toy보다 database transaction 설계에 가까운 윤리다. “모두 같은 편이니 상태를 마음대로 섞어도 된다”고 가정하지 않고, “mutable state라면 먼저 격리하고 무엇을 공유할지 나중에 결정한다”고 가정한다.

## 7.4 coordinator pattern은 synthesis가 희소한 역량임을 보여 준다

`src/coordinator/coordinatorMode.ts`를 보면 Claude Code가 coordinator에게 요구하는 역할은 절제되어 있다. coordinator의 업무는 다음과 같다.

- 사용자가 목표를 달성하도록 돕는다.
- worker에게 research, implementation, verification을 지시한다.
- 결과를 synthesis하고 사용자와 소통한다.
- 직접 답할 수 있는 질문에는 직접 답하고 delegation을 남용하지 않는다.

가장 중요한 문장은 prompt의 5절에 있다. **Always synthesize**. worker가 research 결과를 보고하면 coordinator는 먼저 이해한 뒤 구체적인 prompt를 작성해야 한다. “based on your findings”라고 말하며 이해하는 일까지 다시 worker에게 외주 주어서는 안 된다.

이 문장은 multi-agent의 핵심 약점을 거의 그대로 짚는다. 희소한 역량은 병렬 output이 아니라 누군가 worker의 국지적인 지식을 명확하고 실행 가능하며 검증 가능한 다음 단계로 다시 압축하는 능력이다. 이 계층이 없으면 multi-agent는 곧 정중한 task 전달기로 퇴화한다. Claude Code의 prompt 설계는 research와 synthesis를 분리하고, coordinator에게 결과에 대한 책임을 지우며, 후속 prompt에 구체적인 file, 위치, 변경을 담도록 요구한다. research는 분산할 수 있지만 이해는 다시 한곳으로 모아야 한다.

## 7.5 verification을 독립된 단계로 두지 않으면 “implementation 완료”가 곧 “문제 해결”인 척한다

`coordinatorMode.ts`에는 그대로 옮겨 적을 만한 부분이 또 있다. 일반적인 task를 다음 단계로 나눈다.

- Research
- Synthesis
- Implementation
- Verification

그리고 verification의 목적은 code가 존재함을 확인하는 데 그치지 않고 code가 실제로 유효함을 증명하는 것이라고 강조한다. source code는 거의 가차 없이 다음을 요구한다.

- feature를 활성화한 상태로 test를 실행한다.
- error를 관련 없는 문제로 치부하지 말고 조사한다.
- 의심하는 태도를 유지한다.
- 독립적으로 test하고 형식적으로 승인하지 않는다.

이는 Claude Code가 verification을 implementation worker가 곁다리로 하는 동작이 아니라 두 번째 quality gate로 본다는 뜻이다. prompt는 “implementation의 자기 검증 + 독립 QA로서의 verification”을 명확하게 계층화한다.

왜 중요할까. “code를 바꿨다”와 “그래서 code가 올바르다” 사이에는 넓은 강이 있고, model은 그 위에 종이 다리를 놓는 데 특히 능하다. 변경 사항과 설명, 그럴듯한 test output까지 보여 줄 수 있지만 어느 것도 feature가 실제 시스템에서 제대로 작동한다는 보장은 아니다. verification을 별도 단계로 두는 이유는 “code를 바꿀 수 있음”이 “결과를 전달할 수 있음”인 척하지 못하게 하기 위해서다. implementation은 변경에 집중하고 verification은 그 변경이 실제로 살아남을 자격이 있는지 의심한다.

## 7.6 hook과 task lifecycle은 subagent가 spawn되었다고 끝이 아님을 보여 준다

multi-agent 시스템에서 쉽게 놓치는 점이 하나 더 있다. spawn은 시작일 뿐이며 마무리도 똑같이 중요하다.

`src/utils/hooks/hooksConfigManager.ts`는 `SubagentStart`와 `SubagentStop` 두 hook을 정의한다. 전자는 subagent가 시작할 때 trigger되고 입력에 `agent_id`와 `agent_type`이 들어간다. 후자는 subagent가 끝나기 직전에 trigger되고 입력에 `agent_transcript_path`까지 포함한다. exit code 2를 사용하면 stderr를 subagent에 다시 전달해 계속 실행하게 할 수도 있다.

이는 Claude Code에서 subagent가 lifecycle node를 명시적으로 드러내는 system object라는 뜻이다. 시작을 관측할 수 있고, 종료 직전에 개입할 수 있으며, transcript path를 추적할 수 있다. 핵심은 “subagent 종료”도 관리해야 하는 event라는 점이다.

동시에 `src/tasks/LocalAgentTask/LocalAgentTask.tsx`의 `registerAsyncAgent()`는 다른 계층을 보여 준다. 모든 async agent는 cleanup handler를 등록하고 parent abort는 child abort controller로 자동 전파된다. task가 끝난 뒤에는 output을 evict하고, 상태를 갱신하고, cleanup 등록을 해제해야 한다.

이 mechanism은 chat panel보다 operating system에 가깝다. 다음과 같은 문제를 다룬다.

- 이 agent가 아직 실행 중인가
- parent task가 종료되면 함께 종료해야 하는가
- output file을 계속 보존해야 하는가
- cleanup callback이 leak되지는 않았는가

많은 multi-agent demo는 “agent 하나를 더 시작할 수 있다”에서 끝난다. Claude Code는 적어도 한 단계 더 나아간다. agent를 resource를 leak할 수 있고, 상태를 남기며, parent process가 끝난 뒤 orphan이 될 수 있는 runtime entity로 본다. 그래야 agent를 system component로 다루고 있다고 말할 수 있다.

### subagent lifecycle failure matrix

- **parent abort + child in-flight**: 다음 단계: `child.abort`를 전파하고 cleanup 대기; 사전 상태: child task가 미완료; Trigger: parent abort; Threshold: orphan 금지.
- **child crash**: Trigger: `SubagentStop` exit ≠ 0; 사전 상태: subagent가 비정상 종료; 다음 단계: output evict, stop hook 실행; Threshold: exit 2는 stderr를 되돌려 계속 실행 가능.
- **child timeout**: Trigger: registerAsyncAgent timeout; 사전 상태: child 실행 시간이 한도 초과; 다음 단계: child abort, synthetic result 작성; Threshold: —.
- **cache key drift**: 사전 상태: `CacheSafeParams` 변경; Trigger: fork; 다음 단계: fork 거부 또는 cache 재계산; Threshold: 완전히 일치해야 함.
- **shared state 미선언**: Trigger: child가 `setAppState`에 쓰기 시도; 사전 상태: opt-in 비활성; 다음 단계: no-op, parent를 오염시키지 않음; Threshold: 기본값은 격리.
- **stale memory 충돌**: 사전 상태: memory와 현재 상태가 다름; Trigger: 이전 record 읽기; 다음 단계: 현재 상태를 믿고 memory update/delete; Threshold: 먼저 verify해야 함.
- **cleanup leak**: 사전 상태: task 종료 뒤 handler가 남음; Trigger: finalize; 다음 단계: 강제 unregister + evict; Threshold: callback을 남기지 않음.

![Claude Code multi-agent runtime lifecycle](diagrams/diag-ch07-01-multi-agent-lifecycle-ko.png)

## 7.7 verification은 code뿐 아니라 memory와 조언에도 적용된다

multi-agent와 verification은 code change 뒤에만 일어나는 일이 아니다. Claude Code의 memory 체계에도 주목할 만한 원칙이 있다.

`src/memdir/memoryTypes.ts`는 memory records can become stale이라고 명시한다. memory를 근거로 사용자에게 조언하기 전에 current state를 먼저 verify해야 한다. memory와 현재 상태가 충돌하면 지금 관측한 실제 상태를 믿고 stale memory를 update하거나 delete해야 한다.

이 문장을 multi-agent 장에서 보면 더 일반적인 사실을 알 수 있다. verification은 시간 drift와 context drift에 저항하기 위한 시스템의 기본 습관이다. 새로 작성한 code만 검증하고 오래된 memory, 가정, index는 검증하지 않는 시스템은 여전히 과거 정보에 끌려 잘못된 방향으로 간다.

이 관점에서 verify는 skill이면서 조직의 규율이다. 작업을 나눠 줄 수 있고, 정보를 저장할 수 있으며, 다른 agent가 먼저 달려가게 할 수도 있다. 하지만 사용자가 그 결과를 근거로 행동하기 전에는 누군가 현재 현실로 돌아와 정보가 여전히 사실인지 다시 확인해야 한다.

## 7.8 multi-agent가 실제로 해결하는 것은 불확실성의 분할이다

Claude Code의 multi-agent 설계는 단순한 목표를 중심으로 한다. 불확실성을 나누는 것이다. research worker는 local context에서 탐색하고, implementation worker는 변경에 집중하며, verification worker는 전문적으로 의심한다. coordinator는 그 사이에서 결과를 모으고 synthesis해 사용자와 소통한다.

이런 분할의 가장 큰 장점은 책임이 명확해 error의 위치를 찾을 수 있다는 점이다. research가 단서를 놓쳤는지, synthesis가 결과를 충분히 이해하지 못했는지, implementation이 잘못 작성했는지, verification이 허술했는지를 각각 지목할 수 있다. 반대로 모든 일을 한데 섞는 single-agent 방식은 문제가 생기면 전체를 다시 해야 한다. multi-agent의 진짜 가치는 병렬 실행이 아니라 서로 다른 종류의 불확실성을 서로 다른 container에 넣고 coordinator가 다시 조직하는 데 있다.

## 7.9 source code에서 끌어낼 수 있는 일곱 번째 원칙

이 장은 마지막에 한 문장으로 정리할 수 있다.

> multi-agent는 명확한 분업에 의존한다. research, implementation, verification, synthesis는 서로 다른 제약 container 안에서 수행하고, 마지막에는 coordinator가 결과를 다시 엮어 전달 가능한 결과로 만들어야 한다.

Claude Code source code의 여러 부분이 이 판단을 함께 뒷받침한다.

- `forkedAgent.ts`는 cache-safe parameter, usage tracking, state isolation을 가장 먼저 둔다. fork가 우선 runtime control 문제라는 뜻이다.
- `createSubagentContext()`는 mutable state를 기본적으로 격리하고 명시적인 opt-in이 있을 때만 공유한다. multi-agent는 협업보다 오염 방지를 먼저 생각한다는 뜻이다.
- `coordinatorMode.ts`는 coordinator가 research 결과를 전달하는 데 그치지 말고 반드시 synthesize해야 한다고 강조한다. 종합적인 이해를 외주 줄 수 없다는 뜻이다.
- 같은 file은 verification을 독립된 단계로 두고 변경이 유효함을 따로 증명하도록 요구한다. implementation과 verification의 역할을 분리해야 한다는 뜻이다.
- `hooksConfigManager.ts`는 `SubagentStart` / `SubagentStop` lifecycle hook을 제공한다. subagent가 black box thread가 아니라 관측 가능한 object라는 뜻이다.
- `LocalAgentTask.tsx`는 parent abort, cleanup, output eviction을 처리한다. agent lifecycle에는 resource 회수 mechanism이 필요하다는 뜻이다.

engineering 원칙으로 정리하면 다음과 같다. fork에서는 “persona 분업”보다 cache와 state boundary를 먼저 본다. subagent는 기본적으로 격리하며 공유는 명시해야 한다. research는 delegation할 수 있지만 synthesis는 외주 줄 수 없다. verification은 implementation과 분리해야 하며, 그렇지 않으면 시스템이 자기 확신에 보상하게 된다. agent lifecycle은 관측하고 interrupt하고 cleanup할 수 있어야 한다. 병렬 실행의 진짜 가치는 속도가 아니라 더 명확한 책임에 있다.

다음 장에서는 이 전체 mechanism이 팀에 적용될 때 개인 기법을 조직의 제도로 바꾸는 방법을 다룬다. `CLAUDE.md`, skill, approval, hook, memory를 “특정 숙련자만 잘 쓰는 것”에서 “팀이 안정적으로 재사용하는 engineering practice”로 전환하는 문제다.
