# 서문: Harness, terminal과 engineering 제약

최근 몇 년 사이 사람들은 코드를 작성하는 model을 agent라고 부르기 좋아한다. 여기서 agent는 repository를 읽고 tool을 호출해 실제 작업을 수행하는 실행 주체다. 이 말에는 눈에 띄는 낙관이 담겨 있다. model이 repository를 읽고, tool을 호출하고, 그럴듯한 patch를 만들 수만 있다면 engineering 환경에서 독립적으로 행동할 수 있다는 듯하다. 그러나 engineering 환경에는 분명한 결과가 따른다. terminal, file system, Git history는 추상 공간이 아니며, 모든 변경은 흔적을 남긴다.

text만 출력하는 model이 틀리면 주로 이해 비용이 늘어난다. 명령을 실행하고, 파일을 쓰고, network에 접근하고, repository를 수정하는 model이 틀리면 실행 결과가 남는다. directory가 바뀌고, process가 중단되고, configuration이 손상되며, history를 추적하기 어려워진다. 이 단계에 이르면 핵심 문제는 model이 충분히 영리한지가 아니라 system이 충분한 제약을 제공하는지다.

이 책이 다루는 것이 바로 그 제약이다.

나는 이를 Harness Engineering이라고 부른다. 여기서 Harness는 model의 행동과 실행 경계를 지속적으로 제어하는 구조의 집합이다. engineering 환경에서 model이 어디까지 행동할 수 있는지를 제한한다. AI coding agent, 곧 코드 작성과 tool 실행을 결합한 agent에게 제약 없는 능력은 blast radius(사고 영향 범위)만 넓힌다.

이 책은 Claude Code source code를 한 줄씩 해설하는 책도 아니다. source code는 물론 중요하지만, directory를 따라가며 함수를 하나씩 설명하기만 하면 주석 모음집이 되기 쉽다. 그런 글은 함수가 무엇을 하는지는 알려 주지만, system이 왜 지금과 같은 구조여야 하는지는 답하지 못할 수 있다. Claude Code 같은 system을 이해하려면 `queryLoop()`, `compactConversation()`, `runTools()`가 존재한다는 사실만으로는 부족하다. 더 중요한 질문은 이것이다. 왜 "코드를 작성하는" system에는 결국 prompt(model에게 전달할 지시와 context를 구성한 입력)의 계층화, permission 판정, state machine, compact, recovery branch, subagent(역할을 나눠 맡는 별도 agent)의 lifecycle(시작부터 종료와 cleanup까지의 상태 흐름), verification 단계, 팀 제도가 필요한가?

답은 복잡하지 않다. model 자체가 불안정하기 때문이다.

이 판단이 반갑지는 않을 수 있다. 그러나 engineering system은 낙관적인 서사에 기대어 유지될 수 없다. 핵심 component가 본질적으로 불안정하다면 system은 그 사실을 중심으로 설계되어야 한다. 그렇지 않으면 문제는 incident retrospective에서 한꺼번에 드러난다.

Claude Code를 연구할 가치가 있는 이유는 구현 전반에 분명한 engineering 절제가 있기 때문이다.

- model이 계속 올바를 것이라고 가정하지 않으므로 query loop(입력, model 호출, tool 실행, recovery를 반복하는 주 실행 loop)로 state를 관리한다
- tool call(외부 동작 요청)이 본래 안전하다고 가정하지 않으므로 permission과 scheduling으로 tool을 제약한다
- context, 즉 model이 현재 작업을 판단하는 데 쓰는 정보가 많을수록 좋다고 가정하지 않으므로 memory, `CLAUDE.md`, compact, session memory를 도입한다
- error를 드문 사건으로 취급하지 않으므로 `prompt too long`, `max output tokens`, interrupt(진행 중 실행에 들어오는 중단 신호), hook(특정 lifecycle 시점에 실행되는 확장 동작) loop를 위한 recovery path를 설계한다
- multi-agent를 곧바로 더 강한 능력과 동일시하지 않으므로 synthesis와 verification을 분리해 system의 자기 보증을 막는다

이 구조를 모두 합쳐야 비로소 agent가 된다. model은 agent 안에서 가장 말을 잘하면서도 가장 불안정한 component일 뿐이다.

그래서 이 책은 처음부터 끝까지 한 가지 입장을 유지한다.

> Prompt는 말하는 방식을 정하고, Harness는 행동하는 방식을 정한다.

여기서 Harness는 부속 tool layer도 아니고, model의 능력을 향한 감정적인 방어막도 아니다. model을 engineering 환경에 투입하기 위한 전제 조건이다. 이 제약이 없으면 위험은 결국 사용자, 팀, 미래의 maintainer에게 전가된다.

한 가지 경계도 미리 밝혀 둔다. 이 책은 Claude Code source code를 첨부하지 않으며, source의 긴 구절을 문단째 옮기지도 않는다. 이유는 단순하다. 저작권의 경계를 지키기 위해서다. 우리가 할 수 있는 일은 합리적인 인용과 engineering 분석의 범위 안에서 source 구조로부터 설계 원칙, runtime mechanism, 방법론적 판단을 끌어내는 것이지, 저작권으로 보호되는 구현 text를 다시 출판하는 것이 아니다.

이 책은 두 가지 일을 하려 한다.

첫째, Claude Code source를 바탕으로 system reliability를 실제로 좌우하는 구조를 설명한다. `compact`가 있다는 식의 나열이 아니라, context governance가 왜 main path여야 하는지, multi-agent가 왜 역할 분리를 해결하는지, 팀 제도가 왜 lifecycle checkpoint에 연결되어야 하는지를 밝히는 데 초점을 둔다.

둘째, 이 구현 판단에서 더 일반적인 engineering 원칙을 끌어낸다. 구체적인 code version과 function name, 제품 형태는 바뀔 수 있다. 그러나 불안정한 model을 실제 workflow에 연결하려는 시도가 계속되는 한 몇몇 원칙은 여전히 유효하다. 예를 들면 다음과 같다.

- error path는 main path로 설계해야 한다
- verification은 완료의 정의에 포함되어야 한다
- permission은 부가 기능이 아니라 system의 기관이다
- context는 자원이지 쓰레기통이 아니다
- multi-agent는 머릿수 전략이 아니라 역할 분리에 의존해야 한다
- 팀 제도가 개인의 요령보다 중요하다

이 판단이 맞다면 Claude Code는 하나의 참조 표본으로 보는 편이 적절하다. 그 가치는 똑같은 CLI를 복제하는 방법을 가르치는 데 있지 않다. 실제 engineering 환경을 마주한 AI agent가 결국 더 엄격한 제약 구조로 나아가는 과정을 보여 주는 데 있다.

더 직접적으로 말하면, 이 책은 model을 "engineer처럼 보이는" 환상으로 포장하는 방법을 다루지 않는다. model에 engineer 수준의 안정성이 없다는 전제에서도 실행 가능한 engineering system을 구성하는 방법을 다룬다.

이런 작업은 대개 눈에 띄지 않는다. rollback, approval, permission, verification, compact, orphan process cleanup은 화려하지 않다. 하지만 system이 오랫동안 안정적으로 작동하는지는 흔히 바로 이런 부분에 달려 있다. "사람처럼 자연스러운" agent 경험을 지나치게 추구하면, system은 사람과 비슷한 실수 방식만 물려받고 그 결과를 책임질 능력은 갖지 못하기 쉽다.

그렇다면 제약에서 시작하자.

이어지는 아홉 장에서는 이 Harness 구조가 어떻게 형성되는지, 왜 이런 구성이 필요한지, 팀이 어떻게 개인의 경험을 재사용 가능한 engineering 제도로 바꾸는지를 살펴본다.

@wquguru\
2026.04.01\
Claude Code source 유출이 있었던 만우절

더 나은 읽기 경험을 원한다면 [jeonsworld.github.io/harness-books/ko/book1-claude-code](https://jeonsworld.github.io/harness-books/ko/book1-claude-code/)에서 online edition을 읽을 수 있다.
