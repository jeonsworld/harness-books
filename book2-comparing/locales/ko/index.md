# 들어가며

![표지: Claude Code와 Codex의 Harness 설계 철학](assets/cover-wxb-ko.svg)

> "사람은 세상에 태어나 시련을 견디며 살아간다."\
> Harness를 만드는 일도 마찬가지다. 다만 누군가는 그 시련을 control flow에 기록하고, 누군가는 제도 계층에 기록한다.

이 글은 기능표도 제품 평가도 아니다. 비교하려는 것은 두 시스템이 model의 불확실성을 어떻게 인정하고, 그것을 지속 가능한 작업 질서로 제약하고 통제하는지다. 단순히 "누가 더 많은 tool을 지원하는가"를 보려는 것이 아니다. 여기서 Harness는 model, tools(terminal이나 filesystem처럼 외부 세계에 동작을 수행하는 interface), state(작업 진행과 지속성 정보), permissions(실행 권한과 승인 경계), context(다음 행동에 필요한 작업 맥락)를 묶어 AI coding agent(코드 작성과 tool 실행을 결합한 agent)의 행동을 제약하고 지속시키는 실행 구조를 뜻한다.

이 책은 세 가지 판단을 전제로 한다.

- Claude Code와 Codex를 비교할 때 핵심은 model이 아니라 Harness다.
- Harness는 여러 기능을 모아 놓은 묶음이 아니라 권한을 배분하는 방식이다.
- engineering system의 차이는 흔히 용어가 아니라 질서가 어느 계층에 놓이는지에서 생긴다.

이 비교를 처음 접한다면 다음 순서로 읽기를 권한다.

1. 먼저 [서문](preface.md)을 읽고, 비교 대상이 model이 아니라 Harness의 질서 설계임을 확인한다.
2. 이어서 제1장부터 제6장까지 읽으며 control plane(행동 규칙과 권한의 우선순위를 정하는 통제 계층), 연속성, tool governance, local governance, multi-agent(역할을 나눈 여러 agent의 협업) 검증이라는 다섯 비교 축을 따라간다.
3. 그다음 [제7장 다른 길 끝에서 만나는가, 각자의 갈래로 나아가는가](chapter-07-convergence-and-divergence.md)를 읽고 앞선 비교를 하나의 결론으로 모은다.
4. 마지막으로 [제8장 직접 만든다면: 누구에게서 무엇부터 배울 것인가](chapter-08-how-to-choose-or-build.md)를 읽고 비교를 실행 가능한 선택 경로로 바꾼다.

전체 결론부터 보고 싶다면 바로 [제7장](chapter-07-convergence-and-divergence.md)으로 가도 된다.
