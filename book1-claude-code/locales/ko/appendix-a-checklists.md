# 부록 A Checklist: 원칙을 실행 가능한 제약으로 바꾸기

앞의 여러 장에서는 계속 원칙을 이야기했다. 원칙을 checklist로 구체화하지 못하면, 결국 옳은 말처럼 들리지만 현장에서는 지킬 수 없는 판단만 남기 쉽다. 이 부록은 말하기는 쉽지만 꾸준히 지키기는 어려운 판단을 바로 가져다 쓸 수 있는 checklist로 압축한다.

이 checklist가 system을 저절로 개선해 주는 것은 아니다. 다만 가장 흔하고 지루한 실수가 되풀이되는 일을 막아 준다. engineering의 많은 진전은 영감뿐 아니라 피할 수 있는 실수를 반복하지 않는 데서 나온다.

## A.1 Agent runtime 설계 checklist

AI coding agent가 실제 engineering workflow에 들어가려면 적어도 다음 질문에 분명히 답할 수 있어야 한다.

- 각 turn을 독립된 질의응답으로 취급하지 않고 명시적인 query loop를 두었는가
- recovery, budget, compact, hook, turn count 등을 분명히 기록하는 cross-turn state object가 있는가
- model output을 최종 문장이 아니라 event stream으로 처리하는가
- interrupt가 발생했을 때 끝나지 않은 tool result를 채워 execution ledger를 닫을 수 있는가
- 완료, 실패, recovery, 계속 진행을 서로 다른 종료 의미로 구분하는가
- context가 넘친 뒤 임시방편으로 대응하는 대신 long session을 위한 context budget을 설계했는가

이 질문 가운데 두세 가지에 분명히 답하지 못한다면, 그 system은 아직 "demo를 할 수 있는" 단계에 머물 가능성이 크다. "engineering workflow를 실행할 수 있는" 단계까지는 거리가 있다.

## A.2 Prompt 설계 checklist

system prompt는 길기만 해서는 안 된다. 계층과 책임도 분명해야 한다.

적어도 다음 항목을 확인한다.

- identity 설명, 행동 규칙, tool 제약, output discipline을 구분해 구성했는가
- default, project, custom, append, agent 전용 prompt처럼 prompt source의 우선순위가 명확한가
- 위험한 작업, 권한을 벗어난 작업, verification discipline을 막연한 암시가 아니라 명시적인 규칙으로 적었는가
- prompt가 runtime에서 강제해야 할 책임까지 떠맡지 않게 했는가
- bug를 고칠 때마다 prompt에 긴급 문구를 덧붙이는 대신 팀이 안정적으로 유지보수할 수 있는가

실용적인 판별법이 하나 있다. prompt의 특정 구간을 지웠을 때 system 행동이 구조적으로 달라지는가? 그렇다면 그 구간은 실제 control plane이다. 거의 달라지지 않는다면 장식일 가능성이 있다.

## A.3 Tool과 permission 설계 checklist

model이 현실 세계에 손댈 수 있는 system이라면 먼저 다음을 물어야 한다.

- tool call이 model에서 직접 실행되지 않고 통합 orchestration을 거치는가
- concurrency를 기본 허용하지 않고 안전하다는 명시적인 증명을 요구하는가
- `allow / deny / ask` 같은 permission 의미 분기가 있는가
- high-risk tool을 일반 tool과 똑같이 다루지 않고 별도 기준으로 관리하는가
- interrupt, fallback, sibling failure에 명시적인 종료 의미를 부여할 수 있는가
- tool 실행의 인과관계를 기록해 고립된 `tool_use`가 생기지 않게 하는가

Bash와 ReadTool을 거의 같은 방식으로 관리한다면, 대개 risk를 충분히 이해하지 못했다는 뜻이다.

## A.4 Context governance checklist

long-session agent는 언젠가 context 한계와 마주친다. 일찍 관리할수록 비용이 적게 든다.

적어도 다음 항목을 확인한다.

- 장기 규칙, persistent memory, session continuity, 임시 대화를 계층화했는가
- index형 file이 계속 커지지 않도록 entrypoint file과 body file을 명확히 구분했는가
- memory, session memory, skill attachment에 token budget을 두었는가
- window를 가득 채운 뒤 수습하지 않고 compact output space를 미리 확보했는가
- compact 뒤에 plan, skill, 주요 file, tool state 같은 작업 의미를 복원하는가
- compact 자체가 실패할 때를 위한 recovery strategy도 준비했는가

context governance가 잘된 system은 다소 아껴 쓰는 것처럼 보일 때가 많다. 그런 절약은 대개 단점이 아니라 강점이다.

## A.5 Error recovery 설계 checklist

error recovery가 가장 경계해야 할 두 가지는 설계 자체가 없는 경우와 dead loop로 설계된 경우다.

적어도 다음 항목을 확인한다.

- recoverable error를 곧바로 사용자에게 노출하기 전에 recovery branch로 보내는가
- recovery path를 낮은 파괴성에서 높은 파괴성 순서로 계층화했는가
- reactive compact, stop hook, retry가 서로 물고 늘어지는 일을 막는 guard가 있는가
- `max_output_tokens` 뒤에 recap보다 continuation을 우선하는가
- 자동 recovery에 count, retry cap, circuit breaker가 있는가
- interrupt도 의미 있는 마무리가 필요한 failure state로 취급하는가

멈출 줄 모르는 recovery system은 recovery를 전혀 못 하는 system만큼 위험하다. 단지 더 부지런히 위험할 뿐이다.

## A.6 Multi-agent 설계 checklist

multi-agent의 핵심은 불확실성을 조직하는 데 있다. 다음 항목을 확인한다.

- fork할 때 cache-safe parameter의 일관성을 지켜 prompt cache를 공유할 수 있게 하는가
- child agent의 mutable state를 기본적으로 격리하는가
- research, implementation, verification, synthesis 역할을 구분하는가
- coordinator가 worker 결과를 전달하기만 하지 않고 실제로 종합하는가
- verification이 implementation과 독립되어 있는가
- agent lifecycle을 관측하고, interrupt하고, 정리할 수 있는가
- parent abort를 child agent에 전파해 orphan task가 남지 않게 하는가

multi-agent system이라고 하면서 모든 agent가 비슷한 일을 하고 synthesis와 verification을 책임지는 agent도 없다면, 대개 혼란을 병렬로 확장한 것에 불과하다.

## A.7 팀 도입 checklist

팀에 도입할 때 가장 흔한 오판은 개인의 숙련도를 제도의 성숙도로 착각하는 것이다.

도입 전에 다음 항목을 확인하는 편이 좋다.

- 계층화된 `CLAUDE.md`가 있고, 팀이 무엇을 적고 무엇을 적지 않아야 하는지 아는가
- skill을 대량으로 만들기 전에 verification의 정의부터 통일했는가
- 결과의 심각도와 환경 민감도에 따라 approval 경계를 나누었는가
- 핵심 제도를 static document에 모두 밀어 넣지 않고 적절한 hook 시점에 연결했는가
- transcript, task output, hook event 같은 회고 근거를 보존하는가
- stale memory, 오래된 규칙, 무효화된 skill을 관리하는 maintenance mechanism이 있는가

팀이 agent system을 지속 가능하게 사용할 수 있는 이유는 대개 몇몇 전문가에게 의존해서가 아니다. 보통의 구성원도 제도 안에서 올바르게 사용할 수 있기 때문이다.

## A.8 Review 질문 목록

AI coding agent 설계를 review할 때는 다음 질문을 곧바로 던질 수 있다.

- 어떤 행동을 prompt가 제약하고, 어떤 행동을 runtime이 강제하는가?
- model이 tool을 잘못 사용하면 누가, 어느 계층에서 막는가?
- context는 언제 compact하며, 그 뒤에 작업 의미를 어떻게 복원하는가?
- prompt too long과 max output tokens는 각각 어떻게 recovery하는가?
- interrupt 뒤에 transcript와 tool result의 일관성을 어떻게 보장하는가?
- multi-agent에서 누가 synthesis를 맡고 누가 verification을 맡는가?
- failure recovery에 circuit breaker와 anti-loop mechanism이 있는가?
- agent가 무엇을 왜 했는지 팀이 어떻게 audit하는가?

이 질문에 계속 "나중에 추가할 수 있다"고 답한다면, 그 설계는 아직 runtime을 제대로 다룬 것이 아니라 낙관적인 scenario만 그렸을 가능성이 크다.

## A.9 마지막 checklist

앞의 내용이 모두 너무 길게 느껴진다면 이것만 기억하자. capability보다 permission을 먼저 설계하고, autonomy보다 rollback을 먼저 설계하며, delivery보다 verification을 먼저 수행한다. long dialogue보다 context budget을, multi-agent보다 lifecycle을, 팀의 숙련을 기대하기보다 제도를 먼저 마련한다. 이 여섯 가지를 지킨다고 바로 뛰어난 system이 되는 것은 아니지만, 지키지 못했다면 아직 사고가 나지 않았을 가능성이 크다.

## A.10 구현 seed (pseudocode stub)

앞의 여러 장에서 다룬 골격을 바로 가져다 쓸 수 있는 출발점으로 압축했다. 구체적인 형태는 해당 장에서 확인할 수 있으며, 여기에는 최소한의 뼈대만 남긴다.

### A.10.1 queryLoop (골격, 제3장)

```
state = { messages, toolUseContext, autoCompactTracking, turnCount, transition, ... }
while not done(state):
    govern_input(state)                 // memory / snip / collapse / autocompact 입력 관리
    events = stream_model(state)
    for e in events:
        if e.is(tool_use): schedule(e, state.toolUseContext)
        if e.is(api_error): return surface(e)
    if interrupted: drain_tools_with_synthetic_results(state); break
    state = advance(state, recover_if_needed(state))
assert state.turnCount monotonic ∧ every tool_use has tool_result
```

### A.10.2 permission decision (골격, 제4장)

```
decision = hasPermissionsToUseTool(tool, input, ctx)
match decision:
    allow: exec(tool, input)
    deny:  reject(reason)
    ask:   route_to(coordinator | worker | classifier | interactive)
assert decision ∈ {allow, deny, ask}        # 세 값의 의미를 하나로 축소하지 않는다
assert ask never auto-escalates to allow    # 권한을 넘어 자동 승격하지 않는다
```

### A.10.3 forkAgent (골격, 제7장)

```
params = CacheSafeParams { systemPrompt, userContext, systemContext, toolUseContext, forkContextMessages }
ctx    = createSubagentContext(parent)       // mutable state는 기본적으로 격리
hooks.fire(SubagentStart, { agent_id, agent_type })
defer hooks.fire(SubagentStop, { agent_transcript_path })
assert parent.abort ⇒ propagate(child.abort)
```

### A.10.4 recoverFromError (골격, 제6장)

```
on recoverable_error(e):
    if e.is(prompt_too_long):
        if stagedCollapse > 0: recoverFromOverflow()
        elif not hasAttemptedReactiveCompact: tryReactiveCompact()
        else: surface(e); skip_stop_hooks()
    if e.is(max_output_tokens):
        if cap < MAX: raise(maxOutputTokensOverride); retry()
        else: append(meta_continue_msg); retry()
assert consecutiveFailures < MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES
```
