# 제9장 Harness Engineering의 열 가지 원칙

기술서를 쓰다 보면 세부 사항을 잔뜩 설명한 뒤 판단을 내리기를 두려워하는 나쁜 습관에 빠진다. 복잡성을 충분히 보여 주면 결론을 내릴 책임에서 벗어날 수 있다고 생각한다. 그렇지 않다. 복잡성은 그대로 남아도 판단은 내려야 한다. 팀이 실제로 가져가 반복해서 사용하는 것은 특정 version의 함수명이 아니라 몇 가지 원칙인 경우가 많기 때문이다.

앞의 여덟 장은 결국 한 가지 사실을 향해 계속 다가갔다. model은 신뢰할 수 없지만 시스템은 여전히 신뢰할 수 있다. 단, 신뢰성을 model에 맡기지 말고 Harness에 구현해야 한다.

이 장에서는 세부 사항을 다시 펼치지 않는다. 앞의 논의를 열 가지 원칙으로 압축한다. 격언이나 구호가 아니라 Claude Code source code와 engineering 구조에서 끌어낸 실무 판단이다.

## 9.1 model을 동료가 아니라 불안정한 component로 다뤄라

동료에게는 책임을 안정적으로 맡길 수 있지만 model에는 그럴 수 없다. model이 동료처럼 말할 수는 있어도 동료 수준의 안정성, 책임감, 지속적인 판단력을 저절로 얻는 것은 아니다. 이 사실을 일찍 인정할수록 시스템은 permission, recovery, verification, rollback을 더 일찍 갖추기 시작한다.

## 9.2 prompt는 control plane의 일부다

system prompt는 행동 protocol을 정의한다. runtime, tool schema, memory, hook과 함께 control plane을 이룬다. prompt를 persona 설정으로만 다루면 말은 잘하지만 제약을 받지 않는 시스템이 만들어진다.

## 9.3 query loop가 agent 시스템의 심장박동이다

진짜 agent는 지속적인 실행 loop에 의존한다. 입력 governance, streaming 소비, tool scheduling, recovery branch, stop condition이 모두 이 심장박동에 속한다. query loop가 없는 시스템도 demo는 만들 수 있지만 runtime이라고 부르기는 어렵다.

## 9.4 tool은 관리되는 실행 interface다

model이 shell, filesystem, Git, network를 건드리기 시작하면 질문은 “말할 수 있는가”에서 “어떤 결과를 남길 수 있는가”로 바뀐다. 따라서 tool은 scheduling, authorization, interrupt, 실행 장부 마감의 대상이어야 한다. 위험한 tool일수록 일반 capability처럼 다뤄서는 안 된다.

## 9.5 context는 working memory다

context에 넣을 수 있다고 넣어야 하는 것은 아니다. 장기 규칙, persistent memory, session 연속성, 임시 대화는 계층별로 governance해야 한다. compact의 목표는 작업을 계속할 수 있는 semantics 기반을 지키는 것이다. 좋은 context management의 기준은 “더 많음”이 아니라 “governance 가능함”이다.

## 9.6 error path가 곧 주 경로다

`prompt too long`, `max output tokens`, interrupt, hook loop, compact 자체의 실패는 긴 session을 다루는 agent가 언젠가 마주할 일상적인 날씨다. recovery, circuit breaker, retry 제한, 무한 loop guard는 문제가 생긴 뒤 덧붙이는 patch가 아니라 설계할 때부터 존재해야 한다.

## 9.7 recovery의 목표는 작업을 계속하는 것이다

출력이 잘린 뒤 가장 좋은 동작은 대체로 이어 쓰기다. compact가 실패하면 먼저 시스템이 다시 숨 쉴 수 있게 해야 한다. engineering system의 진정한 예의는 사용자를 failure state에 가두지 않는 데 있다.

## 9.8 multi-agent의 의미는 불확실성을 나누는 데 있다

multi-agent는 research, implementation, verification, synthesis를 서로 다른 책임 container에 둔다. 상태를 격리하고 역할을 분리한 뒤 coordinator가 이해를 다시 한곳으로 모은다. 병렬 실행의 진짜 가치는 속도가 아니라 책임 boundary를 더 명확히 하는 데 있다.

## 9.9 verification은 독립적이어야 하며 시스템이 스스로 점수를 매기게 해서는 안 된다

implementation을 담당한 사람은 자신의 변경이 “이 정도면 괜찮다”고 믿는 경향이 있다. model은 더 그렇다. 중요한 task라면 verification을 독립된 단계로 두고 가능하면 역할도 분리해야 한다. 그렇지 않으면 “완료”는 곧 “작성을 끝냈고 내가 보기에는 문제없음”으로 퇴화한다.

## 9.10 개인 기법보다 팀 제도가 중요하다

숙련자는 경험으로 agent를 통제할 수 있지만 팀은 그 방식에 의존할 수 없다. 팀에는 다음 요소가 필요하다.

- 계층화된 `CLAUDE.md`
- 명확한 approval
- 실행 가능한 skill
- lifecycle hook
- 추적 가능한 transcript
- 통일된 verification 정의

개인의 경험을 제도로 바꿔야 agent 시스템이 개인의 묘기가 아니라 조직의 역량이 될 수 있다.

## 9.11 마지막 한 문장

책 전체를 다시 한 문장으로 줄여야 한다면 다음과 같다.

> Harness Engineering은 model 자체를 신뢰할 수 없다는 전제에서도 시스템이 engineering system다운 행동을 하게 만드는 방법을 다룬다.

Claude Code source code가 실제로 가르치는 것은 이런 절제다. 불안정성을 이미 알고 있는 전제로 두고 그 주위에 prompt, loop, tool, memory, compact, recovery, verification, team workflow를 설계한다. 바로 이 점 때문에 Claude Code는 설계 사례로 살펴볼 가치가 있다.

여기까지 오면 결론은 과정보다 단순하다. 어려운 일은 원칙을 말하는 것이 아니라 다음 사실을 받아들이는 것이다. 열정보다 Harness가 중요하고, 영리함보다 제도가 중요하며, 자신감보다 verification이 중요하다. 이 세 문장을 받아들인 팀은 이미 Harness Engineering의 문 앞에 서 있다.
