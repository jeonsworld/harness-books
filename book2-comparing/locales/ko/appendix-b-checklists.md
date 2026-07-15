# 부록 B Checklist: Harness가 Claude Code, Codex, 미완성 prototype 중 어디에 가까운지 판단하는 법

비교를 checklist로 만들 수 없다면, 결국 말은 그럴듯하지만 적용하기 어려운 판단만 남기 쉽다. 이 부록은 앞의 여러 장을 팀이 바로 논의할 수 있는 checklist로 압축한다.

## B.1 Control plane checklist (invariants)

- **검증 조건:** 모든 instruction에 `{source, type, precedence}`가 있어 fragment를 식별할 수 있다.
- **검증 조건:** prompt에서 control plane과 output style을 명확히 구분한다. 문체는 질서가 아니다.
- **검증 조건:** local rule의 scope(`CLAUDE.md` / `AGENTS.md`)를 명시한다.
- **검증 조건:** team rule 변경을 구두 합의가 아닌 diff로 추적할 수 있다.

이 질문에 답하지 못한다면 control plane은 아직 "governance가 가능한 수준"이 아니라 "일단 쓸 수 있는 수준"에 머물러 있다.

## B.2 Continuity checklist (invariants)

- **검증 조건:** `continuity sovereignty`가 `{main loop, thread+rollout+state}` 중 어디에 있는지 명시해 책임 소재를 분명히 한다.
- **검증 조건:** interrupt가 발생하면 synthetic fallback을 포함한 `tool_result`로 실행 원장을 닫는다.
- **검증 조건:** long session에 compact, truncation, recovery를 모두 둔다.
- **검증 조건:** `thread.id`, session index, persisted state를 first-class concept로 취급한다.

긴 session이 주로 model 스스로 "기억하는 것"에 의존한다면 나머지 평가는 더 볼 필요도 없다.

## B.3 Tool과 approval checklist (invariants)

- **검증 조건:** `additional_properties=false`를 적용하고, tool을 schema로 type 지정한 interface로 정의한다.
- **검증 조건:** approval policy를 code의 if/else 안에 묻지 않고 독립적으로 평가할 수 있다.
- **검증 조건:** Bash 같은 high-risk tool을 다른 tool과 똑같이 다루지 않고 전용 governance를 적용한다.
- **검증 조건:** `{workdir, network, sandbox, approval}`을 명시적으로 표현할 수 있다.

system이 "우리도 permission control이 있다"고만 답할 수 있다면 permission system을 설계했다고 보기 어렵다.

## B.4 Local governance checklist (invariants)

- **검증 조건:** local rule을 `{directory, team, task type}`에 따라 계층화할 수 있다.
- **검증 조건:** skill은 version과 source가 있는 실행 가능한 workflow 재사용 단위이며, 단순히 긴 prompt가 아니다.
- **검증 조건:** hook이 pre, post, session_start, stop 같은 명시적 lifecycle event에 연결된다.
- **검증 조건:** `{skill, rule, hook}`에 `{version, source, trigger boundary}`가 있다.

## B.5 Multi-agent와 verification checklist (invariants)

- **검증 조건:** multi-agent의 첫 목적은 역할 분리이며 parallelism은 부수 효과다. 그렇지 않으면 혼란을 병렬화할 뿐이다.
- **검증 조건:** implementer와 다른 independent verifier가 있다.
- **검증 조건:** delegation은 runtime magic이 아니라 명시적 tool 또는 state event다.
- **검증 조건:** child agent의 `{failure, timeout, cancel}`에 지정된 `cleanup owner`가 있다.

## B.6 어느 유형의 system에 더 가까운가

Claude Code에 더 가깝다는 신호:

- query loop, tool orchestration, interrupt, compact, recovery를 가장 중시한다
- rule을 실제 session에 빠르게 투입하는 데 능숙하다
- agent가 복잡한 task 안에서 어떻게 계속 실행되는지에 더 관심이 있다

Codex에 더 가깝다는 신호:

- instruction fragment, tool schema, approval policy, thread, rollout, state를 가장 중시한다
- local rule을 구조화된 asset으로 만드는 데 능숙하다
- 조직 안에서 agent를 어떻게 장기적으로 governance할지에 더 관심이 있다

미완성 prototype에 더 가깝다는 신호:

- 양쪽의 용어는 모두 말할 수 있지만 누가 질서를 책임지는지 설명하지 못한다
- capability 진입점은 많지만 명확한 recovery path가 없다
- rule text는 많지만 scope와 precedence가 없다
- multi-agent는 있지만 역할 분리와 종료를 책임지는 mechanism이 없다

## B.7 마지막 여섯 가지 질문

시간이 부족하다면 다음 여섯 가지만 묻는다.

- 최종 control 권한은 누가 소유하는가, model인가 Harness인가
- continuity는 주로 loop에 있는가, 아니면 thread와 state에 있는가
- tool이 실행되기 전 마지막 위험한 동작을 누가 막는가
- local rule은 system에 어떻게 들어오고 어떻게 계층화되는가
- verification은 누가 책임지고 어떻게 독립성을 유지하는가
- 문제가 생긴 뒤 팀은 어떤 evidence로 실행 경로를 추적하는가

이 여섯 가지를 묻고 나면 system이 어느 계열에 속하는지 대체로 드러난다.

## B.8 Threshold와 event ordering 빠른 참조

- **`MAX_ENTRYPOINT_LINES`**: 값: `200`; 역할: entry file line 상한; 근거: 첫 번째 책 ch5 / `memdir/memdir.ts`
- **`MAX_SECTION_LENGTH`**: 값: `2_000`; 역할: session memory의 section별 상한; 근거: `SessionMemory/prompts.ts`
- **`MAX_TOTAL_SESSION_MEMORY_TOKENS`**: 값: `12_000`; 역할: session memory 전체 budget; 근거: `SessionMemory/prompts.ts`
- **`AUTOCOMPACT_BUFFER_TOKENS`**: 값: `13_000`; 역할: autocompact warning buffer; 근거: `compact/autoCompact.ts`
- **`MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES`**: 값: `3`; 역할: circuit breaker threshold; 근거: `compact/autoCompact.ts`
- **`yield-time_ms`**: 값: per-tool; 역할: exec 한 번이 block할 수 있는 최대 ms; 근거: `local_tool.rs`
- **`wait_agent.timeout`**: 값: min/default/max; 역할: child agent 대기 window; 근거: `agent_tool.rs`
- **`Bash subcommand cap`**: 값: implicit; 역할: 한 번의 call에 허용되는 복합 subcommand 상한; 근거: `bashPermissions.ts`

event ordering:

- session_start → user_prompt_submit → pre_tool_use → tool exec → post_tool_use → stop
- spawn_agent → send_input* → wait_agent → close_agent (descendant까지 cascade 종료)
- PTL → collapse → reactive compact → 여전히 PTL이면 error 전달 (더 반복하지 않음)
