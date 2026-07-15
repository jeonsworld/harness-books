# Claude Code와 Codex의 Harness 설계 철학

![표지: Claude Code와 Codex의 Harness 설계 철학](assets/cover-wxb-ko.svg)

부제: 다른 길 끝에서 만나는가, 각자의 갈래로 나아가는가

> "사람은 세상을 살아가며 시련을 견뎌야 한다."
> Harness를 만드는 일도 그렇다. 차이는 누군가는 그 시련을 control flow에, 누군가는 제도 계층에 기록한다는 데 있다.

이 책은 기능표도 제품 평가도 아니다. 두 system이 model의 불안정성을 어떻게 인정하고, 그 불안정성을 지속 가능한 engineering 질서 안에서 제약하고 통제하는지 비교한다. 단순히 "어느 쪽이 더 많은 tool을 지원하는가"를 따지는 책이 아니다.

이 책은 세 가지 판단을 전제로 한다.

- Claude Code와 Codex를 비교할 때 중심에 놓아야 할 것은 model이 아니라 Harness다
- Harness는 model, tool, state, permission, context를 묶어 행동을 제약하고 지속시키는 권력 배분 구조이지, 기능을 모아 놓은 목록이 아니다
- engineering system의 차이는 용어보다 질서가 어느 계층에 놓이는지에서 드러나는 경우가 많다

권장 독서 순서는 다음과 같다.

1. [독서 지도: 첫 번째 책과 이 비교서를 함께 이해하는 법](chapter-00-reading-map.md)
2. [서문: 두 Harness를 같은 말의 부속품처럼 볼 필요는 없다](preface.md)
3. [제1장 Claude Code와 Codex를 함께 비교해야 하는 이유](chapter-01-why-this-comparison.md)
4. [제2장 두 control plane: prompt 조립과 instruction fragment](chapter-02-two-control-planes.md)
5. [제3장 심장박동은 어디에 있는가: query loop와 thread, rollout, state 비교](chapter-03-loop-thread-and-rollout.md)
6. [제4장 tool, sandbox, policy language: model이 너무 빨리 실행하지 못하게 막는 주체](chapter-04-tools-sandbox-and-exec-policy.md)
7. [제5장 skill, hook, local rule: system은 현장 규칙을 어떻게 지키는가](chapter-05-skills-hooks-and-local-governance.md)
8. [제6장 delegation, verification, persistent state: system의 자기 평가를 누가 막는가](chapter-06-delegation-verification-and-state.md)
9. [제7장 다른 길 끝에서 만나는가, 각자의 갈래로 나아가는가](chapter-07-convergence-and-divergence.md)
10. [제8장 직접 만든다면: 누구에게서 무엇부터 배울 것인가](chapter-08-how-to-choose-or-build.md)
11. [부록 A Source map: 이 비교가 주로 근거로 삼은 파일](appendix-a-source-map.md)
12. [부록 B Checklist: Harness가 Claude Code, Codex, 미완성 prototype 중 어디에 가까운지 판단하는 법](appendix-b-checklists.md)

전체 판단부터 보고 싶다면 [제7장](chapter-07-convergence-and-divergence.md)으로 바로 넘어가도 좋다.
