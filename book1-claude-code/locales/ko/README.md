# Harness Engineering: Claude Code 설계 가이드

![표지: Harness Engineering: Claude Code 설계 가이드](assets/cover-wxb-ko.svg)

부제: source 수준의 runtime 설계에서 추출한, 제어 가능한 AI coding system의 engineering 원칙

> 이 책이 묻는 것은 "model이 코드를 작성할 수 있는가"가 아니다. 코드를 작성하는 model이 terminal, repository, 팀 workflow에 들어간 뒤에도 engineering system을 잘못된 방향으로 끌고 가지 않게 하려면 무엇이 필요한지를 묻는다.

이 책은 source code 주석을 엮은 모음집도, 제품 기능 소개서도 아니다. Claude Code가 불안정한 model을 지속 가능한 engineering 질서 안에 가두는 방식을 다룬다. control plane, query loop, tool permission, context governance, recovery path, multi-agent verification, 팀 제도가 하나의 완결된 골격을 이루는 과정에 초점을 맞춘다.

이 책은 세 가지 전제에서 출발한다.

- 중심은 model의 능력이 아니라 Harness가 제약과 실행을 조직하는 방식에 있다
- 중심은 함수를 한 줄씩 설명하는 데 있지 않고, runtime 구조가 왜 이런 형태여야 하는지를 이해하는 데 있다
- 중심은 개인의 요령이 아니라, 이 구조를 팀이 재사용할 수 있는 제도로 바꾸는 데 있다

권장 독서 순서는 다음과 같다.

1. [서문: Harness, terminal과 engineering 제약](preface.md)
2. [제1장 Harness Engineering이 필요한 이유](chapter-01-why-harness-engineering.md)
3. [제2장 Prompt는 인격이 아니라 control plane이다](chapter-02-prompt-is-control-plane.md)
4. [제3장 Query Loop: agent 시스템의 심장박동](chapter-03-query-loop-heartbeat.md)
5. [제4장 Tool, Permission, Interrupt: agent는 왜 현실 세계에 직접 손대면 안 되는가](chapter-04-tools-permissions-interrupts.md)
6. [제5장 Context Governance: Memory, CLAUDE.md, Compact는 예산 제도다](chapter-05-context-memory-compact.md)
7. [제6장 오류와 recovery: 실패 뒤에도 계속 작업하는 agent 시스템](chapter-06-errors-and-recovery.md)
8. [제7장 multi-agent와 verification: 분업과 검증으로 불안정성 관리하기](chapter-07-multi-agent-and-verification.md)
9. [제8장 팀 도입: 영리한 tool을 지속 가능한 workflow로 바꾸기](chapter-08-team-landing-practices.md)
10. [제9장 Harness Engineering의 열 가지 원칙](chapter-09-ten-principles.md)
11. [부록 A Checklist: 원칙을 실행 가능한 제약으로 바꾸기](appendix-a-checklists.md)
12. [부록 B Diagram: runtime 골격 그리기](appendix-b-diagram-notes.md)
13. [부록 C Source map: 각 장의 근거가 되는 파일](appendix-c-source-map.md)

먼저 전체 결론부터 보고 싶다면 [제9장](chapter-09-ten-principles.md)으로 바로 넘어가도 좋다.
