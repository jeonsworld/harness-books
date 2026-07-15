# 제1장 Harness Engineering이 필요한 이유

## 1.1 핵심 문제는 model이 제멋대로 행동하지 않게 하는 것이다

말을 하는 확률 분포가 shell, Git, network, local file에 접근할 수 있게 되는 순간, 문제는 "답변이 충분히 좋지 않다"에서 "실행이 실제 피해를 일으켰다"로 바뀐다. Harness Engineering은 이렇게 불안정한 핵심 component를 관리 가능한 system으로 제약하는 제도화된 control plane을 설계하는 일이다. 이 분야가 다루는 현실은 하나다. model은 본래 신뢰할 수 있는 존재가 아니다.

이 판단이 편하지는 않지만 대개 유용하다. 이를 무시하면 문제는 결국 log와 incident report에 모습을 드러낸다.

## 1.2 Claude Code의 첫 번째 Harness: 제약된 대화 system

겉으로만 보면 Claude Code는 사용자와 대화하면서 code도 고칠 수 있는 CLI처럼 보인다. 그러나 구현을 살펴보면 처음부터 자신을 "bare model interface"로 설계하지 않았다. context boundary, runtime state, 행동 규칙을 가진 대화 system으로 설계했다.

이는 system prompt를 구성하는 방식에서 바로 드러난다.

- `src/constants/prompts.ts:175`부터 system은 identity와 최상위 mission을 정의한다.
- `src/constants/prompts.ts:186`부터 tool, permission, system reminder, context compression에 관한 system-level 설명을 더한다.
- `src/constants/prompts.ts:199`부터는 권한을 벗어난 변경을 하지 말고, 완료하지 않은 verification을 완료했다고 말하지 않으며, 편의를 위해 불필요한 abstraction을 만들지 않는 등의 engineering 제약을 추가한다.

여기서 잠시 멈춰 볼 필요가 있다. prompt를 이야기할 때 많은 사람은 아직도 "어떤 assistant인가"라는 수사적 차원에 머문다. Claude Code는 prompt를 runtime control structure 안에 둔다. 이 text들은 실행 경계, 실패 시 행동, 보고 책임을 규정한다.

더 중요한 점은 이 prompt가 section 단위로 조립된다는 사실이다. `src/constants/prompts.ts:444`의 `getSystemPrompt()`에서는 static part와 dynamic part를 명확히 나누고, memory, language, output style, MCP instructions, scratchpad 등을 section별로 주입한다. `src/utils/systemPrompt.ts:28`에서는 default prompt, custom prompt, agent prompt, append prompt를 명시적인 우선순위 규칙으로 구성한다.

여기에는 단순한 engineering 사실이 담겨 있다. 실제로 쓸 수 있는 agent system은 하나의 "만능 prompt"에 모든 문제를 맡길 수 없다. control을 layer로 나누고, 각 layer의 책임도 분리해야 한다. 그렇지 않으면 새 reminder와 prohibition이 금세 충돌하고 system 행동은 예측하기 어려워진다.

### Control plane의 세 가지 강제 제약 (invariants)

```
assert prompt.layers ⊇ {default, project, custom, agent, append}    # identity ≠ runtime
assert ∀ tool_call t: scheduler.decides_concurrency(t) before exec(t) # tool은 scheduling을 거친다
assert on recoverable_error: route ∈ {recover, terminate_clean}      # error는 main path에서 처리한다
```

이 세 제약 중 하나라도 우회되는 순간, 뒤에서 다룰 query loop, tool, context, recovery mechanism은 모두 의심스러워진다.

## 1.3 두 번째 Harness: agent는 지속적인 query loop에 의존한다

prompt가 agent가 어떤 존재여야 하는지를 규정한다면, query loop는 agent가 실제로 어떻게 작동하는지를 규정한다.

Claude Code의 핵심은 단 한 번의 API call에 있지 않다. `src/query.ts:219`부터 시작하는 `query()`, 특히 `src/query.ts:241`부터 시작하는 `queryLoop()`에 있다. 이 구현의 핵심은 agent system이 state를 가진 multi-turn 실행에 의존한다는 사실을 명시적으로 인정한다는 점이다.

`src/query.ts:268`에서 system은 `messages`, `toolUseContext`, `autoCompactTracking`, `maxOutputTokensRecoveryCount`, `hasAttemptedReactiveCompact`, `pendingToolUseSummary`, `turnCount`, `transition` 등을 하나의 cross-iteration state에 넣는다. 대화 system을 이렇게 설계한다는 것은 이전 turn에서 해결하지 못한 문제가 다음 turn으로 넘어오며, system이 그 상태에서 계속 처리할 수 있어야 한다는 사실을 공식적으로 받아들이는 것이다.

이것이 Harness 사고방식의 핵심이다. 진짜 문제는 system이 연속된 여러 turn에서도 일관된 행동을 유지할 수 있느냐다.

- budget 개념이 있는가
- recovery 개념이 있는가
- context가 팽창했을 때 스스로 복구할 mechanism이 있는가
- tool call 실패 뒤에도 task를 계속 진행할 수 있는가

이 구조가 없다면 agent는 불안정한 실행자에 불과하다.

`src/query.ts:365` 이후 이 loop는 매 model call 전에 message slicing, tool result budget, history snip, microcompact, context collapse, autocompact도 처리한다. 구현 세부 사항은 많지만 모두 한 방향을 가리킨다. Claude Code는 model을 호출하기 전에 control을 가능한 한 runtime 쪽으로 되돌려 놓는다.

그래서 Harness Engineering을 prompt engineering의 부속 분야로 볼 수 없다. 전자는 state machine을 다루고, 후자는 wording을 다룬다. wording도 중요하지만 system 행동의 최종 책임이 누구에게 있는지는 state machine이 결정한다.

## 1.4 세 번째 Harness: tool call은 scheduling 규칙을 따라야 한다

model이 text만 출력할 수 있다면 기껏해야 가끔 지나치게 자신만만하다는 인상을 줄 뿐이다. 하지만 tool을 호출할 수 있게 되는 순간 system의 위험은 수사적 위험에서 실행 위험으로 바뀐다. 이때 가장 중요한 질문은 누가 tool의 실행 방식을 정하느냐다.

Claude Code의 답은 명확하다. runtime이 tool의 속성에 따라 병렬로 실행할지 직렬로 실행할지를 결정한다.

`src/services/tools/toolOrchestration.ts:19`의 `runTools()`에서 tool call은 먼저 `partitionToolCalls()`를 거쳐 group으로 나뉜다. `src/services/tools/toolOrchestration.ts:91`에서는 tool schema를 읽고 `isConcurrencySafe()`를 호출해 병렬 실행에 적합한 tool인지 판단한다. 병렬로 실행할 수 있는 call은 하나의 batch로 묶고, 그렇지 않은 call은 순서대로 하나씩 실행한다. 병렬 경로에서는 context modifier를 먼저 buffer한 뒤 원래 block 순서대로 replay한다. `src/services/tools/toolOrchestration.ts:31`부터 `:63`까지에서 이를 확인할 수 있다.

이 설계는 Claude Code가 tool을 model 능력의 자연스러운 연장선으로 보지 않는다는 사실을 잘 보여 준다. tool은 scheduling discipline이 필요한 managed execution unit이다. scheduling discipline이 없는 tool system은 model의 불안정성을 외부 세계로 확대할 뿐이다.

제약 없는 concurrency는 blast radius를 넓힌다. Claude Code는 이 지점에서 보수적인 전략을 택한다. file, terminal, permission boundary에 닿는 환경에서는 이런 보수성이 대체로 더 신뢰할 만하다.

## 1.5 네 번째 Harness: 가장 위험한 tool에는 가장 촘촘한 규칙이 필요하다

모든 tool 가운데 Bash를 가장 경계해야 한다. Bash에는 사실상 domain boundary가 거의 없다. file, process, network, Git repository에 직접 접근할 수 있고 redirection, pipeline 같은 복잡한 shell semantics까지 가진다. Bash를 지나치게 신뢰하는 system은 대개 매우 구체적인 결과를 마주한다.

Claude Code가 Bash를 대하는 태도는 `src/tools/BashTool/prompt.ts:42` 이후에서 분명히 드러난다. 특히 Git과 PR을 둘러싼 긴 운영 규칙이 있다. git config를 함부로 바꾸지 말고, hook을 건너뛰지 않으며, 무심코 `git add .`를 실행하지 않는다. pre-commit 실패 뒤에 `--amend`를 사용해 이전 commit까지 끌어들이지 않고, 명시적인 요청 없이는 commit하지 않으며, push를 기본 행동으로 삼지 않는다.

이 정도면 지나치게 세세하다고 느낄 수 있다. 하지만 고위험 interface에는 대개 고밀도 제약이 필요하다. Bash가 실제 workflow에 들어가는 순간 많은 규칙을 명시적으로 적어야 한다.

Harness Engineering의 중요한 원칙 가운데 하나는 고위험 능력을 고제약 능력으로 감싸는 것이다. 능력이 강할수록 control은 더 세밀해야 한다. 외부 세계는 model의 말투가 단호하다는 이유로 잘못된 실행을 용서하지 않는다.

## 1.6 다섯 번째 Harness: error는 main path의 일부다

많은 software system은 failure path를 예외로, success path를 본문으로 취급한다. agent system은 그렇게 할 수 없다. agent system의 failure는 우연히 생기는 사건이 아니라 구조적으로 늘 존재한다. model은 token limit를 넘고, `prompt too long`을 일으키고, `max_output_tokens`에 걸린다. tool denial, user interrupt, hook blockage, API retry 같은 다양한 중단도 마주한다. 이 모든 상황을 마지막에 몇 개의 `catch`로 대충 처리한다면 system은 겉으로만 동작할 뿐, 문제를 계속 뒤로 미루게 된다.

Claude Code의 query loop는 그렇게 처리하지 않는다. `src/query.ts:453` 이후의 autocompact 처리와 `src/query.ts:592` 이후 context limit 및 blocking logic에 관한 주석만 보아도, failure를 계속 발생하는 구조적 조건으로 다룬다는 사실을 알 수 있다.

이것이 Harness와 일반 assistant를 가르는 중요한 차이 가운데 하나다. 일반 assistant는 흔히 먼저 답하고 틀리면 사과하는 방식으로 설계된다. Harness는 먼저 제약하고 그다음 실행하는 방식을 강조한다. error가 나더라도 즉흥적으로 수습하지 않고 recovery path를 따라 처리한다.

사과할 줄 아는 system이 반드시 성숙한 것은 아니다. 언제 시작하지 말아야 하는지, 언제 retry해야 하는지, 언제 terminate해야 하는지, 언제 failure를 정확히 보고해야 하는지를 아는 system이 성숙에 더 가깝다.

## 1.7 source code에서 끌어낸 첫 번째 원칙

여기까지 이 장이 말하려는 것은 사실 하나다.

> agent system의 핵심 역량은 실행을 제약하는 것이다.

Claude Code source code의 몇몇 핵심 지점은 모두 같은 결론을 가리킨다.

- `constants/prompts.ts`는 prompt가 인격 장식이 아니라 control plane의 일부임을 보여 준다
- `utils/systemPrompt.ts`는 system 행동에 명확한 layer 우선순위가 필요함을 보여 준다
- `query.ts`는 agent runtime이 단발성 질의응답이 아니라 지속적인 loop state에 의존함을 보여 준다
- `services/tools/toolOrchestration.ts`는 tool call이 scheduling discipline을 따라야 함을 보여 준다
- `tools/BashTool/prompt.ts`는 고위험 tool에 고밀도 제약이 필요함을 보여 준다

이를 한데 놓고 보면 Harness Engineering은 신비한 개념이 아니다. 흔히 간과되는 몇 가지 engineering 상식을 끝까지 지킬 뿐이다.

- model은 실수한다
- tool은 error의 결과를 증폭한다
- context는 팽창한다
- state는 다음 turn을 오염시킨다
- 사용자는 interrupt한다
- failure는 반복된다

그러므로 system은 "영리함"으로 질서를 유지할 수 없다. 구조로 질서를 유지해야 한다. 구조는 영리함만큼 눈에 띄지 않지만 대개 더 신뢰할 만하다.

다음 장에서는 이 구조에서 가장 오해받기 쉬운 layer인 system prompt를 다룬다. 많은 사람이 이를 persona text로 여기지만, 이 책은 operating system의 제도적 규칙에 더 가깝다는 사실을 보여 줄 것이다. persona는 인상을 개선하지만 규칙은 machine을 제약한다.
