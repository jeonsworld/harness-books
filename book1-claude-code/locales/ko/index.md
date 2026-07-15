# 들어가며

![표지: Harness Engineering: Claude Code 설계 가이드](assets/cover-wxb-ko.svg)

> 이 책이 묻는 것은 "AI model이 코드를 작성할 수 있는가"가 아니다. 여기서 model은 입력을 바탕으로 코드를 생성하고 다음 행동을 판단하는 핵심 구성요소다. 이 model이 terminal, repository, 팀 workflow(반복 가능하도록 정리한 작업 흐름)에 들어간 뒤에도 engineering system을 잘못된 방향으로 끌고 가지 않게 하려면 무엇이 필요한지를 묻는다.

이 책은 source code 주석을 엮은 모음집도, 제품 기능 소개서도 아니다. Claude Code 같은 AI coding agent(코드 작성과 tool 실행을 결합한 agent)가 불안정한 model을 지속 가능한 engineering 질서 안에 가두는 방식을 다룬다. 그 골격은 control plane(행동 규칙과 우선순위를 정하는 제어 계층), 그 안의 prompt(model에 전달하는 행동 지시와 context 입력), query loop(입력, model 호출, tool 실행, recovery를 반복하는 주 실행 loop), tool(파일이나 terminal처럼 외부 세계에 동작을 수행하는 interface)의 permission(실행 권한 판정), context governance(작업 정보와 예산을 관리하는 체계), recovery path(실패 뒤 다시 일할 수 있는 상태로 돌아가는 경로), multi-agent verification(변경이 실제로 유효한지 독립적으로 증명하는 단계), 팀 제도로 이루어진다.

이 책은 세 가지 전제에서 출발한다.

- 중심은 model의 능력이 아니라 Harness(모델의 행동과 실행 경계를 지속적으로 제어하는 구조)가 제약과 실행을 조직하는 방식에 있다
- 중심은 함수를 한 줄씩 설명하는 데 있지 않고, runtime(실행 중 상태와 제어를 담당하는 환경) 구조가 왜 이런 형태여야 하는지를 이해하는 데 있다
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
