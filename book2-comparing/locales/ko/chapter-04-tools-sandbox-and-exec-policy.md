# 제4장 tool, sandbox, policy language: model이 너무 빨리 실행하지 못하게 막는 주체

![tool governance 비교 그림](diagrams/diag-03-tool-governance-comparison-ko.png)

## 4.1 정말 위험한 순간은 실행을 시작할 때다

model이 틀린 말을 하면 시간을 낭비하지만 잘못된 command를 실행하면 directory, repository, process, workflow를 함께 망가뜨릴 수 있다. AI coding system을 실제로 구분하는 기준은 tool을 호출하기 전에 누가 최종 해석 권한을 갖는가다. Claude Code와 Codex는 모두 이 문제를 진지하게 다루지만 방식은 다르다. Claude Code는 runtime scheduling discipline 안에 tool을 넣는다. `toolOrchestration.ts`, `toolExecution.ts`, `StreamingToolExecutor.ts`, `useCanUseTool.tsx`, Bash 전용 prompt, allow/deny/ask semantics를 통해 실행 가능 여부, 실행 방법, concurrency, 사용자 거부, interrupt, result를 context에 되돌리는 방법을 다룬다. 즉 tool call은 model이 외부 세계에 동작을 요청하는 실행 interface이며, 그 호출 전체를 runtime에서 통제한다. Codex는 tool 자체를 typed interface로 만든다. `tools/src/lib.rs`가 tool constructor를 export하고, `local_tool.rs`가 `exec_command`, `shell`, `shell_command`, `request_permissions` 등의 schema를 정의한다. Codex에서 tool은 먼저 표준화된 API이고, 그다음에 execution unit이다.

## 4.2 Claude Code: runtime orchestration과 위험 동작 제약에 집중한다

Claude Code의 tool system에는 현장 dispatch의 성격이 강하다. concurrency는 schema와 `isConcurrencySafe()`에 따라 결정하고, context modification은 replay order가 안정적이어야 하며, streaming execution은 interrupt, synthetic result, UI feedback까지 처리해야 한다. tool call을 한 번의 동작이 아니라 "결과가 뒤따르는 process"로 보는 것이다. model 옆에 현장 감독자를 붙여 어떤 tool을 먼저 실행할지, 무엇을 병렬로 처리할지, 무엇을 순서대로 실행할지, 완료 결과를 어떻게 기록할지, 도중에 멈추면 어떻게 할지를 관리하는 모습과 같다. Bash처럼 위험한 tool을 장황할 만큼 세밀하게 다루는 태도는 성숙한 engineering이 위험한 interface를 대하는 방식이다.

## 4.3 Codex: tool schema, approval parameter, policy engine에 집중한다

Codex는 위험한 action을 통제하는 규칙을 공식적인 interface constraint로 만든다. `local_tool.rs`에서 `exec_command`는 `cmd`, `workdir`, `shell`, `tty`, `yield_time_ms`, `max_output_tokens`, `login`, approval 관련 field를 명시적으로 가진다. 단일 command string만 받지 않는다. `shell` / `shell_command`의 description은 `workdir` 설정을 직접 요구하고 `cd`를 함부로 쓰지 말라고 경고한다. 올바른 사용법이 tool definition 안에 들어 있다. approval과 permission escalation은 명시적 parameter로 분리되고, `request_permissions`는 별도 tool이며, `execpolicy`는 독립 crate다. `Policy`, `Rule`, `Evaluation`, `Decision`, parser라는 이름은 실행 boundary가 몇 개의 `if/else`가 아니라 작은 policy language가 되었음을 뜻한다. 이는 과장된 표현이 아니다. schema는 required field를 명시하고 `additional_properties`를 닫는다. `execpolicy/src/lib.rs`는 parser와 `PolicyParser`뿐 아니라 `blocking_append_allow_prefix_rule`, `blocking_append_network_rule` 같은 수정 helper도 export한다. Codex는 policy를 검사할 뿐 아니라 고치는 공식 진입점까지 마련한다.

## 4.4 runtime approval과 policy language 비교

Claude Code는 runtime approval chain에 가깝고 Codex는 명시적인 policy language와 parameterized approval에 가깝다. Claude Code의 ask/allow/deny는 call site와 긴밀하게 결합되어 context, tool type, user action, session state에 따라 결정된다. 민감하게 대응할 수 있다는 장점이 있지만 rule이 runtime logic에 숨기 쉽다. Codex의 exec policy는 rule을 밖으로 분리해 독립적으로 parse하고 evaluate할 수 있게 한다. readability와 portability가 더 높아 팀 governance에 적합하지만, system이 무거워지고 policy design을 지속적으로 관리해야 한다. 직설적으로 말하면 앞쪽은 "당직 관리자가 현장에서 결정"하고, 뒤쪽은 "회사가 먼저 제도를 작성한 뒤 이번 작업이 규정을 지키는지 판단"한다.

### 골격: 두 risk gate (skeleton)

```
// 골격: Claude Code runtime approval  (source: src/hooks/useCanUseTool.tsx, StreamingToolExecutor.ts)
decision = hasPermissionsToUseTool(tool, input, ctx)  // allow | deny | ask
match decision:
    allow: schedule_with_concurrency_check(tool)       // isConcurrencySafe()
    deny:  reject(reason)                              // sticky
    ask:   route_to(coordinator | swarm | interactive)
interrupt_semantics = tool.interruptBehavior ∈ {cancel, block}

// 골격: Codex exec-policy 평가  (source: execpolicy/src/lib.rs, local_tool.rs)
policy = PolicyParser.parse(source)
for rule in policy.rules:
    eval = rule.evaluate(exec_command { cmd, workdir, shell, tty,
                                         yield_time_ms, max_output_tokens, login })
    if eval.matches: return Decision::{Allow | Deny | RequestPermissions}
return Decision::default
```

### approval decision tree

```
tool_call
  ├─ schema validation failure       → deny (additional_properties=false로 잘못된 parameter 차단)
  ├─ 위험 prefix가 deny rule과 일치 → deny
  ├─ network/escalation이 ask rule과 일치 → request_permissions (명시적 tool)
  ├─ 일치 없음 & sandbox에서 허용 가능 → allow (workdir/sandbox mode로 범위 제한)
  └─ 일치 없음 & 보수적인 sandbox    → ask
```

### timeout과 parameter threshold

- **`yield_time_ms`**: 의미: 단일 exec가 block할 수 있는 millisecond 상한; source reference: `local_tool.rs (exec_command)`.
- **`max_output_tokens`**: 의미: context에 포함할 tool output의 token 상한; source reference: `local_tool.rs`.
- **`additional_properties=false`**: 의미: model이 잘못된 parameter를 넣지 못하게 차단; source reference: `local_tool.rs (schema)`.
- **Bash subcommand cap**: 의미: 단일 Bash call에서 허용할 복합 subcommand 상한; source reference: `bashPermissions.ts`.

## 4.5 sandbox와 approval은 product를 정의한다

sandbox, approval, permission은 security accessory가 아니다. coding agent에서는 product 자체를 정의한다. system이 model에게 user directory에서 임의의 command를 직접 실행하도록 허용하면 risk를 사용자에게 떠넘긴다. 반대로 sandbox mode, network access, approval policy, additional directories, state DB 위치, MCP tool approvals를 명시적으로 표현할 수 있어야 capability와 behavior boundary를 함께 제공할 수 있다. 여기서 sandbox는 실행 범위를 격리하는 경계이고 approval policy는 실행 허용 여부를 판정하는 policy다. Codex는 turn 단위 조건을 `thread.ts`에 드러내고 thread semantics로 다룬다. Claude Code는 boundary를 tool execution, interrupt, permission hook, Bash constraint 같은 runtime 현장에 둔다. 하나는 "실행하면서 감시"하고, 다른 하나는 "execution contract를 먼저 제시한 뒤 실행"한다.

## 4.6 MCP, extension tool, boundary의 이동

두 system 모두 외부 capability를 연결할 수 있지만 차이는 남는다. Claude Code는 skill / hook / permission / tool prompt를 상황별 governance chain으로 엮어 local rule이 현장을 따라 main loop에 들어가게 한다. Codex는 외부 capability를 하나의 tool system에 포함한다. `tools/src/lib.rs`의 MCP resource, dynamic tool, tool discovery는 extension도 임시 관례가 아니라 schema로 정의되고 rule의 통제를 받는 tool object여야 한다는 태도를 보여 준다. ecosystem이 커지면 "확장된 capability가 전체 rule을 어떻게 따를 것인가"가 중심을 잡는 무게추가 된다. boundary의 이동을 먼저 설계한 system만 extension 체계가 잡동사니 창고로 변하는 일을 피할 수 있다.

## 4.7 이 장의 결론

이 장은 단호한 한 문장으로 압축할 수 있다.

> Claude Code의 tool governance는 runtime orchestration과 현장 approval에 더 많이 의존하고, Codex의 tool governance는 schema, parameterized permission, 독립 policy system에 더 많이 의존한다.

앞쪽은 경험 많은 현장 감독자와 같다.

뒤쪽은 제도 담당 부서와 법무 부서를 둔 시공사와 같다.

둘 다 command를 실행할 수 있다는 사실만 보면 정말 중요한 차이를 놓친다. 중요한 것은 tool이 움직이기 전에 누가 최종 질서를 소유하는가다.

다음 장에서는 더 현장에 가까운 계층인 skills, hooks, local rule file, 팀 제도를 살펴본다. technical system이 팀에 들어가려면 결국 현장 규칙을 지키는 법을 배워야 한다.
