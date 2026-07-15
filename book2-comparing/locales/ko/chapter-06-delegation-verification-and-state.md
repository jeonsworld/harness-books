# 제6장 delegation, verification, persistent state: system의 자기 평가를 누가 막는가

## 6.1 multi-agent의 진짜 문제는 책임이다

`multi-agent`라는 말을 들으면 효율 향상부터 떠올리기 쉽다. 회사가 인원을 늘린다는 말을 들었을 때와 비슷하다. 그러나 정말 까다로운 문제는 agent 수가 아니라, 늘어난 책임을 어떻게 나누느냐다. 같은 system이 실행하고 요약하고 검증한 뒤 자기 평가까지 쓴다면, 결론은 대개 안심이 되지만 믿기는 어렵다. "잘했습니다"라는 식이다. Claude Code는 explore, execute, synthesis(결과 종합), verification(독립 검증)을 분리하고, `verify`를 의례적인 마무리가 아니라 독립된 규율로 취급한다. 즉, 실행 agent 혼자서 "완료"를 선언하게 두지 않는다. Codex도 같은 길을 택한다. `tools/src/lib.rs`의 `create_spawn_agent_tool_v*`, `create_wait_agent_tool_v*`, `create_send_message_tool`, `create_close_agent_tool_v*`는 위임이 감춰진 runtime 마법이 아니라 정식 tool 기능임을 보여 준다.

## 6.2 Claude Code: multi-agent를 runtime 책임 분리에 활용한다

Claude Code의 multi-agent는 main loop와 task 진행을 중심으로 작동한다. primary agent가 모든 일을 직접 해서는 안 되며, 특히 구현과 검수를 함께 맡아서는 안 된다. 그래서 multi-agent는 탐색 외주화, 실행 분담, synthesis, 독립 verification에 주로 쓰인다. 이는 runtime orchestration에 강한 Claude Code의 특성과 잘 맞는다. 먼저 거대한 agent platform을 만들고 그 안에 task를 넣기보다, "이번 task를 어떻게 진행할 것인가"라는 governance framework 안에 multi-agent를 편입한다.

## 6.3 Codex: multi-agent를 명시적인 tool 기반 협업에 활용한다

Codex는 위임을 tool interface로 정의해 multi-agent를 정식 subsystem에 가깝게 만든다. 여기에는 두 가지 직접적인 효과가 있다. 첫째, 위임이 감춰진 runtime 동작이 아니라 명시적인 tool call이므로 기록하고 감사하고 조합하기 쉽다. 둘째, thread, state, approval system과 협업을 맞추기 쉽다. Codex에서는 thread, rollout, policy가 이미 first-class 요소, 즉 독립적으로 다뤄지는 핵심 개념이기 때문이다. `agent_tool.rs`에서 `spawn_agent`, `send_input`, `wait_agent`, `close_agent`는 각각 schema를 가진다. `send_input`은 즉시 끼어드는 `interrupt=true`와 기본값인 queue 전달을 구분하고, `wait_agent`에는 default/min/max timeout이 있으며, `close_agent`는 open descendants까지 함께 닫는다. 즉, 선점형 중단과 대기와 마무리가 모두 protocol field다. 반드시 더 민첩한 방식은 아니지만, platform 기능으로 만들고 오래 유지하기에는 유리하다.

## 6.4 persistent state가 verification을 의례에 그치지 않게 한다

verification이 형식에 그치는 주된 이유 중 하나는 state 인계가 부실하기 때문이다. 앞 단계에서 무엇을 왜 했는지, 어떤 tool을 썼고 어떤 file을 바꿨는지가 실행 agent의 머릿속에만 있다면, verification은 자료도 없이 진지한 척하는 연극이 되기 쉽다. Claude Code는 session state, tool result, recovery branch를 runtime 안에서 계속 볼 수 있게 하고, 이를 독립 verification 규율과 결합해 자기 미화를 줄인다. Codex는 thread, rollout, message history, state DB bridge를 통해 더 명확한 검증 자료를 제공한다. persistent state, 즉 session을 넘어 이어지는 상태가 있으면 "방금 정확히 무슨 일이 있었는가"에 답하기 쉬워진다. 두 방식은 충돌하지 않는다. Claude Code는 실행자가 현장에 지나치게 몰입하는 문제를 보완하고, Codex는 system 협업이 구조화된 증거를 남겨야 한다는 문제를 보완한다.

## 6.5 recovery와 마무리를 대하는 태도가 다르다

Claude Code는 task cleanup, parent-child abort propagation, subagent lifecycle hook을 중요하게 여긴다. 그 세계에서 multi-agent는 우선 살아 움직이는 runtime 현장의 일부이므로, 문제가 생기면 제때 정리할 수 있어야 한다. Codex는 agent lifecycle을 명시적인 state management와 invocation protocol 아래에 둔다. "subagent가 죽었는가"뿐 아니라 "그 위임 행위를 system event로 어떻게 남길 것인가"까지 신경 쓴다. 전자가 작업자가 철수한 뒤 현장에 구멍이 남을까 걱정하는 현장 총괄이라면, 후자는 모든 협업 행위가 기록 system에 들어갔는지 살피는 project infrastructure 담당자에 가깝다.

### 골격: Codex agent 위임 protocol

```
// 골격: agent_tool.rs spawn/wait/send/close
handle = spawn_agent { role, prompt, timeout, inherit_approval }
for msg in updates:
    send_input(handle, msg, interrupt ∈ {true, false})  // true=즉시 중단, false=queue에 추가
result = wait_agent(handle, timeout ∈ [min, default, max])
close_agent(handle, cascade=true)                        // open descendants도 함께 닫음
```

### orphan(관리 주체를 잃은 상태)과 timeout failure matrix

- **parent agent abort**: 이전 state: child agent 실행 중; trigger: parent.abort; 다음 단계: handle로 cascade abort 전파, rollout event 기록; threshold: —.
- **`wait_agent` timeout**: 이전 state: child agent가 응답하지 않음; trigger: timeout ≥ max; 다음 단계: handle을 닫고 timeout 결과 반환; threshold: `wait_agent.max`.
- **`send_input(interrupt=true)`**: 이전 state: child agent가 queue에서 대기 중; trigger: 선점형 중단; 다음 단계: queue를 버리고 새 입력 주입; threshold: —.
- **`close_agent`**: 이전 state: open descendants가 있음; trigger: 명시적 종료; 다음 단계: 모든 descendant를 cascade close; threshold: `cascade=true`.
- **child agent crash**: 이전 state: —; trigger: 비정상 종료; 다음 단계: error를 반환하고 thread 기록 유지; threshold: —.
- **handle leak**: 이전 state: task가 close 없이 종료됨; trigger: finalize; 다음 단계: 강제 close 후 evict; threshold: dangling handle 허용 안 함.

## 6.6 이 장의 결론

결론은 어렵지 않다.

> Claude Code의 multi-agent 설계는 runtime 책임 분리와 현장 마무리를 더 강조하고, Codex의 multi-agent 설계는 tool 기반 위임과 state 인계, 감사 가능한 협업을 더 강조한다.

두 system 모두 스스로에게 후한 점수를 매기는 일을 막으려 한다.

다만 Claude Code는 역할 분리와 verification 규율에 더 의존한다.

Codex는 명시적인 interface, thread state, 협업 기록에 더 의존한다.

다음 장에서는 앞선 여섯 장을 하나의 총평으로 압축하고, 책 제목의 질문에 직접 답한다. 서로 다른 길 끝에서 만나는가, 아니면 애초에 다른 종류인가?
