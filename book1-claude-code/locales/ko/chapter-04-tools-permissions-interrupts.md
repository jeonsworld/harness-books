# 제4장 Tool, Permission, Interrupt: agent는 왜 현실 세계에 직접 손대면 안 되는가

## 4.1 model이 tool을 호출하는 순간 문제의 성격이 달라진다

text만 출력하는 model이 틀리면 주로 의사소통 비용이 늘어난다. 그러나 tool을 호출하기 시작하면 문제의 성격 자체가 달라진다. tool은 의견이 아니라 행동이고, 행동은 현실 세계에 닿는다. model이 설명을 잘못 쓰면 영향은 이해의 차원에 머물지만, 실행하면 안 되는 명령을 실행하면 파일이 삭제되고 process가 종료되며 Git history가 망가진다. 역량이 커질수록 결과의 무게도 커진다.

따라서 tool 시스템에서 가장 중요한 질문은 하나다. 누가 이 tool들을 제약하는가. Claude Code의 답은 tool을 관리되는 실행 interface로 만들어 model이 현실 세계에 직접 손을 뻗지 못하게 하는 것이다.

## 4.2 tool orchestration은 행동 규칙을 정하는 헌법의 일부다

Claude Code의 `src/services/tools/toolOrchestration.ts:19`에 있는 `runTools()`는 먼저 매우 대표적인 작업을 한다. 일련의 `tool_use`를 바로 실행하지 않고 concurrency safety에 따라 batch로 나눈다.

`src/services/tools/toolOrchestration.ts:91`의 `partitionToolCalls()`에서 시스템은 먼저 tool의 `inputSchema`를 읽고, `isConcurrencySafe()`를 호출해 해당 호출을 병렬 실행해도 되는지 판단한다. 안전하면 병렬 batch에 넣고, 안전하지 않으면 직렬 실행 단위로 분리한다.

겉으로는 성능 최적화처럼 보이지만 실제로는 일관성을 위한 설계에 더 가깝다. tool 시스템이 concurrency를 허용하는 순간 오래된 질문에 답해야 한다. context 변경은 누가 결정하며 어떤 순서로 적용되는가. Claude Code는 병렬 경로에서도 가장 먼저 끝난 tool이 context를 먼저 바꾸게 두지 않는다. `toolOrchestration.ts:31`부터 `:63`까지를 보면 `contextModifier`를 먼저 보관한 뒤 원래 block 순서대로 재생한다. 실행은 병렬이어도 의미상 context의 변화 순서는 결정적으로 유지된다.

이는 전형적인 engineering의 보수성이다. Concurrency는 처리량을 높일 수 있지만 인과관계를 망가뜨려서는 안 된다는 전제가 깔려 있다. 더 빨리 실행되기만 하고 context 일관성을 보장하지 못하는 tool은 시스템에 또 다른 무작위성을 만들어 낸다.

성숙한 agent 시스템은 concurrency를 맹신하지 않는다. 해롭지 않음을 입증해야 하는 예외로 다루지, 기본적으로 주어지는 자유로 여기지 않는다. Claude Code는 이 지점에서 문제가 퍼지는 속도까지 충분히 고려한다.

## 4.3 tool 하나를 실행하기까지 실제 실행 전에 많은 일이 벌어진다

많은 사람은 `tool_use`가 나타나면 자연스럽게 다음 단계에서 실행된다고 생각한다. Claude Code 구현은 신뢰할 수 있는 시스템이 그렇게 성급하게 움직이지 않는다는 사실을 보여 준다.

`src/services/tools/toolExecution.ts:30` 이후에서 `runToolUse()`가 의존하는 실행 logic에는 이미 permission, hook, telemetry, synthetic error materialization이 연결되어 있다. 세부 사항을 하나하나 따라가지 않고 전체 구조만 봐도 Claude Code에서 tool 실행은 다음을 포함하는 완전한 과정임을 알 수 있다.

- 사전 검증
- 실행 중 event
- 실행 후 보정
- 실패 보상

이는 여기서 tool의 지위가 일반 library function과 다르다는 뜻이다. Library function은 program 내부에 속한다고 가정하고 호출자가 결과를 책임진다. 반면 tool은 model과 외부 세계 사이의 interface이므로, 시스템은 호출자가 안정적인 판단을 내린다고 가정할 수 없다. 다시 말해 tool 실행 주위에 여러 겹의 보호층이 필요한 이유는 호출자 자체가 가장 불안정한 변수이기 때문이다.

설계 철학의 관점에서 이 차이는 중요하다. tool을 “model 역량의 연장선”으로 정의해서는 안 된다. “runtime이 대신 위험을 관리해야 하는 외부 역량”으로 정의해야 한다. 이를 받아들이면 permission, hook, interrupt, synthetic result 같은 구조는 부담이 아니라 기본 상식에 가까워진다.

## 4.4 permission이 capability보다 먼저다. Claude Code는 model에 당연한 권한이 있다고 보지 않는다

Claude Code의 permission 진입점은 `src/hooks/useCanUseTool.tsx:27` 이후에 있다. `CanUseToolFn`의 존재 자체가 한 가지 사실을 말해 준다. tool 실행 허용 여부는 model이 스스로 결정하지 않으며 permission 판단 chain을 거쳐야 한다.

`useCanUseTool()`에서 시스템은 model이 tool을 요청했다는 이유만으로 실행하지 않는다. 먼저 `hasPermissionsToUseTool(...)`을 호출해 permission을 판단한다. 위치는 `useCanUseTool.tsx:37`이다. 반환 결과는 `allow`, `deny`, `ask`로 나뉜다. 평범해 보이지만 매우 중요한 구분이다. 성숙한 permission 시스템에는 “가능”과 “불가능” 외에도 세 번째 상태가 필요하다. 시스템 스스로도 사용자를 대신해 결정해서는 안 되는 상태다.

`useCanUseTool.tsx:64` 이후에서 이 chain은 다시 여러 경로로 갈라진다.

- `deny`: 즉시 거부
- `ask`: coordinator, swarm worker, classifier 또는 interactive approval 경로로 이동
- `allow`: 그때 비로소 실행 허용

이는 Claude Code가 흔하지만 위험한 생각을 구조적으로 부정한다는 뜻이다. model이 사용자의 의도를 이해했다고 해서 사용자를 대신해 실행할 권한까지 얻는 것은 아니다. 의도를 이해하는 것과 authorization은 다르고, 지속적인 authorization과는 더더욱 다르다. 시스템은 “할 수 있다”와 “해도 된다”를 분리해야 한다.

이 관점에서 permission 시스템은 agent의 역할을 명확히 한다. Claude Code는 model이 행동을 제안하도록 허용하지만 실제로 풀어 줄지는 runtime, 규칙, 사용자가 결정한다. capability 판단과 authorization 판단을 의도적으로 분리한 것이다.

### 골격: permission 판단 chain (skeleton)

```
// skeleton: useCanUseTool()  (src/hooks/useCanUseTool.tsx:27)
decision = hasPermissionsToUseTool(tool, input, ctx)
match decision:
    case allow:  return exec(tool, input)
    case deny:   return reject(reason)
    case ask:    return route_to(coordinator | swarm_worker | classifier | interactive_prompt)

assert decision ∈ {allow, deny, ask}                    # 세 가지 상태를 유지하고 boolean으로 줄이지 않는다
assert ask never auto-escalates to allow                # authorization 없이 승격하지 않는다
assert deny is sticky for this tool_use_id              # 같은 요청을 allow로 바꿔 retry하지 않는다
```

![Claude Code permission 판단 계층](diagrams/diag-ch04-01-permission-decision-layers-ko.png)

## 4.5 permission 결과 자체도 runtime semantics다

`src/utils/permissions/PermissionResult.ts:23` 이후에서 시스템은 `allow`, `deny`, `ask`라는 permission 행동을 설명하는 전용 함수까지 둔다. 이 세부 사항은 중요하다. Claude Code에서 permission은 내부 boolean 값에 그치지 않고 독립된 의미를 지닌 runtime object다.

permission 시스템은 “왜 이 단계가 계속되지 않았는가”를 명확히 표현할 수 있어야 한다. agent가 “확인이 필요하다”고 말할 때 시스템은 책임의 경계를 선언한다. 이 경계가 분명해야 이후의 거부, 허용, cache 규칙, 임시 authorization, 영구 authorization을 배치할 자리가 생긴다.

더 직접적으로 말하면, “이 단계는 할 수 있는가, 할 수 없는가, 물어봐야 하는가”를 구분하지 못하는 agent 시스템은 terminal에 손대서는 안 된다. terminal은 시스템이 생략한 의미를 대신 채워 주지 않고 그저 실행할 뿐이다.

## 4.6 StreamingToolExecutor는 interrupt가 first-class semantics임을 보여 준다

tool이 병렬로 streaming 실행되기 시작하면 interrupt 처리는 곧바로 복잡해진다. 이제 시스템이 마주하는 것은 하나의 동작이 아니라 queued, executing, completed, yielded 같은 여러 상태가 있는 queue다.

Claude Code는 `src/services/tools/StreamingToolExecutor.ts:34` 이후에서 이 구조를 독립된 streaming tool executor로 명확히 구현했다. 여기서 가장 주목할 부분은 interrupt와 discard를 처리하는 방식이다.

`StreamingToolExecutor.ts:64`부터 `:70`까지에서 시스템은 streaming fallback이 발생하면 현재 tool 집합 전체를 discard할 수 있다. `:153`부터 `:205`까지에서는 다음과 같은 서로 다른 원인에 맞춰 synthetic error message를 만든다.

- sibling error
- user interrupted
- streaming fallback

`:210` 이후에서는 interrupt 원인을 따로 판단해 다음을 구분한다.

- 다른 병렬 tool의 error 때문에 취소된 경우
- 사용자 interrupt 때문에 취소된 경우
- fallback 때문에 현재 batch를 포기한 경우

더 자세히 보면 `:233` 이후에 tool별 `interruptBehavior`가 있다. 사용자가 끼어들 때 실행을 `cancel`할지, 아니면 `block`할지를 결정한다.

이 설계는 큰 의미가 있다. Claude Code는 interrupt를 “실행 실패의 특수한 사례”로 이해하지 않고, 실행 자체만큼 중요한 semantics로 다룬다. 시스템은 tool이 시작될 수 있는지만 아는 것이 아니라, 도중에 멈추면 어떻게 마무리하고 결과를 어떻게 보충하며 새 message의 삽입을 허용할지도 알아야 한다.

이것이 Harness Engineering의 기본 특징이다. 시작뿐 아니라 멈춤도 설계한다. 멈추는 semantics가 없는 실행 시스템은 결국 사용자가 외부에서 강제로 끊는 방식에 기대어 미완성 설계를 보충하게 된다.

### Concurrency와 interrupt의 failure matrix

| Event 순서 | 사전 상태 | Trigger | 다음 단계 |
|---|---|---|---|
| 병렬 batch 안에서 tool 하나 실패 | sibling이 여전히 executing | sibling error | 다른 tool은 계속 실행하고 block 순서대로 `contextModifier`를 재생 |
| 사용자 개입 + `interruptBehavior=cancel` | tool이 아직 완료되지 않음 | user interrupt | 실행을 취소하고 `user interrupted` synthetic result 생성 |
| 사용자 개입 + `interruptBehavior=block` | tool이 아직 완료되지 않음 | user interrupt | tool이 자연스럽게 끝날 때까지 계속하고 새 message를 block |
| streaming fallback | batch가 queued/executing | fallback | batch 전체를 discard하고 순서대로 fallback synthetic result를 yield |
| abort 시 pending `tool_use`가 있음 | 어떤 상태든 가능 | abort signal | synthetic `tool_result`를 보충해 실행 장부 마감 |
| Bash 복합 명령의 subcommand가 상한 초과 | classifier가 거부 | safety check | `deny`, `ask` 경로로 보내지 않음 |

![Claude Code tool 실행 lifecycle](diagrams/diag-ch04-02-tool-execution-lifecycle-ko.png)

## 4.7 Bash가 언제나 다른 tool보다 더 의심스러운 이유

Claude Code의 tool 세계에서 Bash는 일반 tool이 아니라 위험 증폭기에 가깝다. 이유는 간단하다. 너무 범용적이기 때문이다. file read tool은 적어도 내친김에 process를 종료하지 않고, grep tool은 몰래 code를 push하지 않는다. 하지만 Bash는 거의 모든 일을 할 수 있다.

Claude Code가 Bash를 불신하는 태도는 구현에 매우 구체적으로 드러난다.

첫 번째 층은 prompt다. `src/tools/BashTool/prompt.ts:42` 이후에서 git, PR, 위험한 명령, hook, force push, interactive flag에 관해 많은 명시적 규칙을 둔다. 그 prompt는 장황해 보이지만 절제되어 있다. 결과가 큰 지점에서는 시스템도 장황함을 두려워하지 않는다.

두 번째 층은 permission과 safety 판단이다. `src/tools/BashTool/bashPermissions.ts:1` 이후의 긴 구간 전체가 shell semantics, command prefix, redirection, wrapper, 안전한 environment variable, classifier, rule matching을 처리한다. `bashPermissions.ts:95` 이후에서는 복합 명령 때문에 검사가 통제 불능이 되는 일을 막기 위해 subcommand 수에 별도 상한까지 둔다.

이는 Claude Code가 Bash를 특별 심사가 필요한 위험한 통로로 일관되게 본다는 뜻이다. 일반적인 명령 진입점으로 보지 않는다. 엔지니어는 여기서 단순한 사실을 인정한다. Bash는 강력하므로 예외로 다뤄야 한다.

본받을 만한 판단이다. 고위험 capability를 일반 capability처럼 다뤄서는 안 된다. capability가 범용적일수록 더 특별하게 관리해야 한다. Bash를 평범한 tool로 다루는 것은 대개 설계를 게을리한 결과다.

## 4.8 tool 시스템이 실제로 보호하는 대상에는 사용자뿐 아니라 시스템 자체도 포함된다

permission, scheduling, interrupt는 사용자를 보호하는 장치처럼 보이지만 동시에 시스템 자체도 보호한다. agent 시스템이 불완전한 `tool_result`, 순서가 뒤섞인 context 변경, 경계 없는 병렬 side effect, 모호한 interrupt semantics를 남기도록 허용하면 결국 가장 먼저 무너지는 것은 시스템의 일관성이다.

이 지점에서 `query.ts`와 tool 실행 계층은 서로 맞물린다. 앞 장에서 query loop가 interrupt 발생 시 synthetic `tool_result`를 보충한다고 설명했다. 이번 장에서는 `StreamingToolExecutor` 내부에도 `discarded`, `hasErrored`, `siblingAbortController`, `interruptBehavior` 같은 mechanism이 마련되어 있음을 확인했다. 양쪽은 함께 작동하면서 “무엇을 실행했고, 무엇을 끝내지 못했으며, 왜 멈췄는가”에 대해 추적 가능한 인과관계를 유지한다.

이 역시 Harness의 핵심 의미 가운데 하나다. 시스템의 질서를 지키는 것이다. 많은 제약은 겉으로 오작동을 막는 장치처럼 보이지만, 더 깊게 보면 시스템 스스로 설명할 수 없는 상태 조각의 더미로 변하는 것을 막는다.

## 4.9 source code에서 끌어낼 수 있는 네 번째 원칙

이 장은 마지막에 한 문장으로 정리할 수 있다.

> tool은 관리되는 실행 interface이며, permission은 agent 시스템의 기본 기관이다.

Claude Code source code의 여러 부분이 이 판단을 함께 뒷받침한다.

- `toolOrchestration.ts`는 tool을 먼저 batch로 나누고 실행한다. 충동보다 scheduling이 앞선다는 뜻이다.
- `toolExecution.ts`는 hook, permission, telemetry, synthetic error로 tool 실행을 감싼다. 실행은 아무 보호 장치도 없는 호출이 아니라는 뜻이다.
- `useCanUseTool.tsx`는 permission 결과를 `allow / deny / ask`로 나눈다. authorization을 독립된 semantics로 본다는 뜻이다.
- `StreamingToolExecutor.ts`는 interrupt, fallback, 병렬 error를 위한 별도 semantics를 둔다. 멈추는 일이 시작하는 일만큼 중요하다는 뜻이다.
- `BashTool/prompt.ts`와 `bashPermissions.ts`는 Bash에 특별히 강한 governance를 적용한다. 고위험 capability에는 더 촘촘한 제약이 필요하다는 뜻이다.

engineering 원칙으로 정리하면 다음과 같다. model이 행동을 제안한다고 authorization까지 얻는 것은 아니다. concurrency에서도 인과관계를 보존해야 한다. interrupt는 일반 exception이 아니라 first-class semantics다. Bash 같은 고위험 tool은 예외로 관리해야 한다. tool 시스템은 사용자와 runtime 모두를 보호한다.

다음 장에서는 이 시스템에 존재하는 또 하나의 흔한 착각을 다룬다. context는 많을수록 좋다는 생각이다. Claude Code 구현은 정반대를 보여 준다. 경험 많은 시스템은 context를 창고가 아니라 자원으로 다룬다. 이어서 memory, `CLAUDE.md`, compact가 어떻게 하나의 context governance 체계를 이루는지 살펴본다.
