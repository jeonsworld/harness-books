# 제1장 Claude Code와 Codex를 함께 비교해야 하는 이유

## 1.1 두 system 모두 model을 신뢰하지 않기 때문이다

Claude Code와 Codex를 "코드를 작성하는 assistant" 두 개로만 보면 비교는 지루해진다. 누가 더 많은 tool을 지원하는지, 누구의 terminal 경험이 더 편한지, 누구의 configuration이 더 세밀한지를 따지는 데 그칠 뿐이다. 물론 이런 항목도 유용하지만, 두 system이 왜 지금과 같은 모습이 되었는지는 설명하지 못한다.

정말 비교할 가치가 있는 지점은 두 system 모두 제품 홍보에는 달갑지 않은 한 가지 사실을 인정한다는 데 있다. model을 곧바로 executor로 삼을 수는 없다. model은 잘못 판단하고 context를 잊으며, 자신 있는 어조와 올바른 결론을 혼동한다. 이런 model이 shell, filesystem, 여러 turn에 걸친 state에 연결되면 문제는 더 이상 "답이 맞았는가"가 아니라 "model이 벌인 일을 나중에 누가 수습하는가"가 된다.

Claude Code는 이 점에서 incident review를 여러 번 거친 system처럼 보인다. `query.ts`, `toolOrchestration.ts`, `compact.ts`, Bash 관련 prompt를 살펴보면 failure, inflation, interrupt, 잘못된 동작에 대한 상상력이 풍부하다. system이 언제나 여러 failure path를 가정한다면, 단순히 비관적이어서가 아니라 낙관론이 남긴 뒤처리를 많이 겪었기 때문인 경우가 많다.

Codex는 다른 방식으로 솔직하다. model을 신뢰하지 않는다는 판단을 명시적인 module boundary로 구현한다. `core/src/lib.rs`에는 `instructions`, `skills`, `sandboxing`, `exec_policy`, `rollout`, `state_db_bridge`, `thread_manager` 같은 기관이 분명히 나뉘어 있다. 질서를 model이 알아서 이해하리라 기대하지 말고, system이 책임을 분리해야 한다는 선언과 같다.

따라서 두 system을 비교하는 목적은 누가 command를 더 잘 호출하는지를 보는 데 있지 않다. model의 불확실성을 제약하고 통제하는 서로 다른 두 경로를 보는 데 있다.

## 1.2 Claude Code는 runtime을 우선하는 통제 경로를 대표한다

Claude Code의 핵심은 main loop 주변에 많이 모여 있다. 우연이 아니다. 문제의식 자체가 "session을 어떻게 계속 이어 갈 것인가"를 강하게 중심에 두기 때문이다. system은 답한 뒤에도 계속 존재해야 하고, 실행한 뒤에도 질서를 유지해야 한다. 이런 압력은 architecture를 자연스럽게 runtime orchestration 쪽으로 이끈다.

따라서 핵심 용어도 다음과 같다.

- query loop
- compact
- tool orchestration
- interrupt
- permission ask/allow/deny
- forked agent lifecycle

이 용어들은 브랜드 문구라기보다 당직표에 가깝다. 하지만 system이 실제로 일해야 하는 순간에는 비전보다 당직표가 더 중요할 때가 많다.

Claude Code의 강점도 여기서 선명해진다. 계속되는 작업에서 생기는 지저분한 문제에 특히 민감하다. message inflation, output truncation, tool result reinjection, context trimming, subagent state isolation, 독립된 verification stage, hook lifecycle 마무리가 그런 문제다. 이것들은 깔끔한 interface definition만으로 해결할 수 없으며 runtime에서 반복해서 부딪치며 다듬어야 한다.

## 1.3 Codex는 명시적인 control plane을 우선하는 통제 경로를 대표한다

Codex의 성격은 조금 다르다. 물론 runtime도 있지만, 더 두드러지는 점은 control layer를 가능한 한 명시적인 구조로 만든다는 것이다. control plane은 instruction, permission, policy의 우선순위를 정하는 통제 계층이다.

`instructions/src/fragment.rs`와 `user_instructions.rs`에서 user instruction과 skill instruction은 명확한 marker가 붙은 contextual fragment로 prompt에 들어가며, 임의로 이어 붙지 않는다. `AGENTS.md`의 내용은 경계가 뚜렷한 user message로 감싸지고, skill도 `<skill>` fragment로 주입된다. instruction fragment는 출처와 경계가 표시된 instruction 단위다. 이는 Codex가 control plane을 문서 행정에 가까울 만큼 꼼꼼히 다룬다는 뜻이다. 유연성을 거부하지는 않지만, 유연성 때문에 boundary가 사라지는 것은 허용하지 않는다.

`tools/src/lib.rs`와 `local_tool.rs`도 같은 특징을 잘 보여 준다. tool은 runtime object의 집합에 그치지 않고 schema로 구성된 결과다. `exec_command`, `shell`, `write_stdin`, `request_permissions`, `spawn_agent`, `wait_agent` 같은 tool은 system 안에서 먼저 interface definition이고, 그다음에 실행 동작이다.

`execpolicy/src/lib.rs`를 보면 approval과 실행 제약을 별도 crate로 만들고 `Policy`, `Rule`, `Evaluation`, `Decision`, parser 같은 개념을 둔다. 이는 꽤 드문 방식이다. 많은 system도 permission policy를 갖고 있지만 runtime 곳곳에 흩어진 경우가 많다. Codex는 이를 해석 가능한 policy language 쪽으로 한 단계 더 밀어붙인다.

## 1.4 두 system은 같은 질문에 답하지만 시작점이 다르다

더 높은 관점에서 보면 두 system은 모두 같은 질문에 답한다.

말하고 tool을 호출할 수 있지만 본질적으로 불안정한 model이 engineering 환경에서 받아들일 수 있는 행동을 하게 하려면 어떻게 해야 하는가?

Claude Code의 시작점은 다음 질문에 더 가깝다.

"model은 이미 loop 안에 있다. 이번 turn이 다음 turn을 망치지 않게 하려면 어떻게 해야 하는가?"

Codex의 시작점은 다음 질문에 더 가깝다.

"model은 많은 control information을 접한다. 이 정보를 명시적이고 조합 가능하며 policy로 다룰 수 있는 구조로 만들려면 어떻게 해야 하는가?"

앞쪽은 흐름을 강조하고 뒤쪽은 계층을 강조한다. Claude Code는 질서를 runtime heartbeat, 즉 실행을 계속 이어 가는 박동에 두고, Codex는 typed substrate, 즉 type으로 구조화된 기반에 둔다. 둘 다 model을 쉽게 믿지 않지만 그 불신을 서로 다른 위치에 배치한다.

## 1.5 이 차이를 팀이 진지하게 살펴야 하는 이유

팀이 앞으로 어떤 작업 방식을 갖게 되는지는 흔히 질서를 처음 어디에 두었는지에 달려 있기 때문이다.

runtime 연속성을 먼저 강조하면 팀은 자연스럽게 다음 항목에 더 주목한다.

- error recovery
- interrupt response
- state pollution
- tool orchestration
- 긴 session의 reliability

명시적인 control plane을 먼저 강조하면 팀은 자연스럽게 다음 항목에 더 주목한다.

- instruction boundary
- configuration hierarchy
- tool schema
- policy language
- thread state와 persistence

어느 방향도 틀리지 않았다. 문제는 둘을 구분 없이 섞어 runtime discipline도 명확한 control layer도 갖추지 못한 채, demo는 가능하지만 유지하기 어려운 영리한 묘기만 남기는 것이다.

## 1.6 이 책의 기본 판단

이 장에서 책 전체의 입장을 먼저 분명히 밝힌다.

> Claude Code와 Codex는 기능이 더 많은 쪽을 가리는 두 제품이 아니라, 서로 다른 두 Harness 설계 철학을 대표한다.

두 system이 같은 목적지로 향하는 이유는 model을 신뢰할 수 없으며 실제로 신뢰할 수 있는 것은 제약 구조뿐이라는 사실을 모두 알기 때문이다.

두 system의 경로가 갈라지는 이유는 하나는 현장 경험 속에서 빚어진 runtime system에 더 가깝고, 다른 하나는 type, policy, thread model로 빚어진 control system에 더 가깝기 때문이다.

이제 다음 장부터 이 판단을 축별로 나누어 살펴본다.
