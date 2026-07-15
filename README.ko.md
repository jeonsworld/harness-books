# Harness Books

[English README](./README.md) · [中文 README](./README.zh-CN.md)

[![온라인으로 읽기](https://img.shields.io/badge/온라인으로_읽기-Harness_Books-16a34a?style=flat-square&logo=googlechrome&logoColor=white)](https://jeonsworld.github.io/harness-books/ko/)
[![AgentWay 소개](https://img.shields.io/badge/소개-AgentWay-22c55e?style=flat-square&logo=bookstack&logoColor=white)](https://agentway.dev)

Harness Engineering을 다룬 두 권의 책입니다. 코드를 작성하는 model이 terminal, repository, permission system, 팀 workflow 안에 들어간 뒤에도 system이 어떻게 행동의 경계를 지키고, 작업의 연속성을 유지하며, 결과에 책임질 수 있는지를 살펴봅니다.

<table>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="https://jeonsworld.github.io/harness-books/ko/book1-claude-code/">
        <img src="./book1-claude-code/assets/cover-wxb-ko.svg" alt="Harness Engineering: Claude Code 설계 가이드" width="280">
      </a>
      <br>
      <strong>Harness Engineering: Claude Code 설계 가이드</strong>
      <br>
      <a href="https://jeonsworld.github.io/harness-books/ko/book1-claude-code/">온라인으로 읽기</a> ·
      <a href="https://jeonsworld.github.io/harness-books/ko/book1-claude-code/exported/book1-claude-code-ko.pdf">PDF 다운로드</a>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="https://jeonsworld.github.io/harness-books/ko/book2-comparing/">
        <img src="./book2-comparing/assets/cover-wxb-ko.svg" alt="Claude Code와 Codex의 Harness 설계 철학" width="280">
      </a>
      <br>
      <strong>Claude Code와 Codex의 Harness 설계 철학</strong>
      <br>
      <a href="https://jeonsworld.github.io/harness-books/ko/book2-comparing/">온라인으로 읽기</a> ·
      <a href="https://jeonsworld.github.io/harness-books/ko/book2-comparing/exported/book2-comparing-ko.pdf">PDF 다운로드</a>
    </td>
  </tr>
</table>

이 책들은 source code를 한 줄씩 해설하는 데 머물지 않습니다. Harness가 제약과 실행을 어떻게 조직하고, 본질적으로 불안정한 model을 지속 가능한 engineering 질서 안에 어떻게 두는지를 설명합니다. prompt 계층, query loop, permission 판단, context governance, recovery, multi-agent verification, local rule, 팀 제도가 함께 하나의 control structure를 이룹니다.

## 핵심 주장

- Harness Engineering의 핵심은 제약 구조가 실행을 조직하는 방식이다.
- code-writing model이 실제 engineering environment에 들어오면 주요 문제는 답변 품질보다 행동의 결과다.
- prompt, tool, permission, state, recovery, verification, 제도는 system 주변의 부속품이 아니라 같은 control structure의 기관이다.
- agent system을 비교할 때는 기능 목록보다 질서가 어느 계층에 놓이는지를 봐야 한다.
- 개인의 경험을 재사용 가능한 rule로 만들지 못하는 팀은 agent를 안정적인 system으로 만들기 어렵다.

## 두 권이 다루는 문제

### Book 1: Claude Code 설계 가이드

첫 번째 책은 Claude Code를 관찰 대상으로 삼아 runtime 구조에 집중합니다. control plane, query loop, tool permission, context governance, recovery path, multi-agent verification, 팀 rule이 왜 하나의 system 안에서 함께 자라야 하는지를 설명합니다.

다음 질문이 중요하다면 Book 1부터 읽는 편이 좋습니다.

- Harness Engineering은 왜 규모가 커진 Prompt Engineering과 다른가
- prompt는 왜 대화 입력창이 아니라 control plane의 일부인가
- model의 실수는 왜 예외가 아니라 runtime의 상수로 다뤄야 하는가
- multi-agent 작업과 verification은 왜 하나의 모호한 mechanism으로 섞으면 안 되는가
- 팀은 개인의 경험을 어떻게 재사용 가능한 engineering 제도로 굳히는가

### Book 2: Claude Code와 Codex 비교

두 번째 책은 Claude Code와 Codex를 나란히 놓고 각 Harness가 질서를 어디에 배치하는지 비교합니다. 한쪽은 runtime discipline에서, 다른 쪽은 구조화된 control layer에서 출발합니다. 두 방식은 모두 작동할 수 있지만 authority와 state의 책임을 서로 다르게 나눕니다.

system 선택, architecture 판단, 직접 Harness를 만들 때 무엇부터 배울지가 더 중요하다면 Book 2부터 읽어도 좋습니다.

- Claude Code와 Codex의 control plane 설계는 어디서 가장 크게 갈라지는가
- query loop, thread, rollout, state의 역할은 어떻게 대응하는가
- permission, sandbox, policy language는 각각 어떤 governance 역할을 맡는가
- skill, hook, local rule은 조직의 습관을 어떻게 system에 기록하는가
- 직접 Harness를 만든다면 어느 system의 어떤 계층부터 배워야 하는가

## 권장 독서 경로

- 전체 frame부터 이해하려면 Book 1을 읽고 Book 2로 넘어간다.
- coding agent tool에 익숙하고 architecture 차이를 바로 보고 싶다면 Book 2부터 읽는다.
- 결론부터 보고 싶다면 Book 1 제9장과 Book 2 제7장을 읽는다.

<details>
<summary><strong>전체 목차</strong></summary>

### Book 1 — Harness Engineering: Claude Code 설계 가이드

- [들어가며](./book1-claude-code/locales/ko/index.md)
- [서문: Harness, terminal과 engineering 제약](./book1-claude-code/locales/ko/preface.md)
- [제1장 Harness Engineering이 필요한 이유](./book1-claude-code/locales/ko/chapter-01-why-harness-engineering.md)
- [제2장 Prompt는 인격이 아니라 control plane이다](./book1-claude-code/locales/ko/chapter-02-prompt-is-control-plane.md)
- [제3장 Query Loop: agent 시스템의 심장박동](./book1-claude-code/locales/ko/chapter-03-query-loop-heartbeat.md)
- [제4장 Tool, Permission, Interrupt: agent는 왜 현실 세계에 직접 손대면 안 되는가](./book1-claude-code/locales/ko/chapter-04-tools-permissions-interrupts.md)
- [제5장 Context Governance: Memory, CLAUDE.md, Compact는 예산 제도다](./book1-claude-code/locales/ko/chapter-05-context-memory-compact.md)
- [제6장 오류와 recovery: 실패 뒤에도 계속 작업하는 agent 시스템](./book1-claude-code/locales/ko/chapter-06-errors-and-recovery.md)
- [제7장 multi-agent와 verification: 분업과 검증으로 불안정성 관리하기](./book1-claude-code/locales/ko/chapter-07-multi-agent-and-verification.md)
- [제8장 팀 도입: 영리한 tool을 지속 가능한 workflow로 바꾸기](./book1-claude-code/locales/ko/chapter-08-team-landing-practices.md)
- [제9장 Harness Engineering의 열 가지 원칙](./book1-claude-code/locales/ko/chapter-09-ten-principles.md)
- [부록 A Checklist: 원칙을 실행 가능한 제약으로 바꾸기](./book1-claude-code/locales/ko/appendix-a-checklists.md)
- [부록 B Diagram: runtime 골격 그리기](./book1-claude-code/locales/ko/appendix-b-diagram-notes.md)
- [부록 C Source map: 각 장의 근거가 되는 파일](./book1-claude-code/locales/ko/appendix-c-source-map.md)

### Book 2 — Claude Code와 Codex의 Harness 설계 철학

- [들어가며](./book2-comparing/locales/ko/index.md)
- [독서 지도: 첫 번째 책과 이 비교서를 함께 이해하는 법](./book2-comparing/locales/ko/chapter-00-reading-map.md)
- [서문: 두 Harness를 같은 말의 부속품처럼 볼 필요는 없다](./book2-comparing/locales/ko/preface.md)
- [제1장 Claude Code와 Codex를 함께 비교해야 하는 이유](./book2-comparing/locales/ko/chapter-01-why-this-comparison.md)
- [제2장 두 control plane: prompt 조립과 instruction fragment](./book2-comparing/locales/ko/chapter-02-two-control-planes.md)
- [제3장 심장박동은 어디에 있는가: query loop와 thread, rollout, state 비교](./book2-comparing/locales/ko/chapter-03-loop-thread-and-rollout.md)
- [제4장 tool, sandbox, policy language: model이 너무 빨리 실행하지 못하게 막는 주체](./book2-comparing/locales/ko/chapter-04-tools-sandbox-and-exec-policy.md)
- [제5장 skill, hook, local rule: system은 현장 규칙을 어떻게 지키는가](./book2-comparing/locales/ko/chapter-05-skills-hooks-and-local-governance.md)
- [제6장 delegation, verification, persistent state: system의 자기 평가를 누가 막는가](./book2-comparing/locales/ko/chapter-06-delegation-verification-and-state.md)
- [제7장 다른 길 끝에서 만나는가, 각자의 갈래로 나아가는가](./book2-comparing/locales/ko/chapter-07-convergence-and-divergence.md)
- [제8장 직접 만든다면: 누구에게서 무엇부터 배울 것인가](./book2-comparing/locales/ko/chapter-08-how-to-choose-or-build.md)
- [부록 A Source map: 이 비교가 주로 근거로 삼은 파일](./book2-comparing/locales/ko/appendix-a-source-map.md)
- [부록 B Checklist: Harness가 Claude Code, Codex, 미완성 prototype 중 어디에 가까운지 판단하는 법](./book2-comparing/locales/ko/appendix-b-checklists.md)

</details>

## 더 연습하고 싶다면 AgentWay

<table>
<tr>
<td width="180" align="center" valign="middle">
  <a href="https://agentway.dev">
    <img src="assets/agentway-logo.svg" alt="AgentWay" width="150">
  </a>
</td>
<td valign="middle">
  <b><a href="https://agentway.dev">AgentWay</a></b>는 이 책과 주제는 맞닿아 있지만 독립적으로 운영되는 실습 platform입니다. Harness Books가 control structure, engineering 판단, architecture 차이를 설명한다면 AgentWay는 이를 학습 경로, drill, project exercise, agent PoC로 이어 갑니다.
</td>
</tr>
</table>

## 로컬 빌드

Node.js, Python, Pandoc, XeLaTeX, ko.TeX, Noto CJK font가 필요합니다. 두 권의 중국어 기본판, 영어판, 한국어판을 모두 빌드한 뒤 통합 Pages site를 조립합니다.

```bash
python3 -m unittest discover -s tools/book-kit/tests -v
python3 tools/book-kit/validate_locales.py --locale ko book1-claude-code book2-comparing

for book in book1-claude-code book2-comparing; do
  python3 tools/book-kit/build_honkit.py "$book"
  python3 tools/book-kit/build_honkit.py "$book" --locale en
  python3 tools/book-kit/build_honkit.py "$book" --locale ko

  python3 tools/book-kit/build_print_html.py "$book"
  python3 tools/book-kit/build_print_html.py "$book" --locale en
  python3 tools/book-kit/build_print_html.py "$book" --locale ko

  python3 tools/book-kit/export_pdf.py "$book"
  python3 tools/book-kit/export_pdf.py "$book" --locale en
  python3 tools/book-kit/export_pdf.py "$book" --locale ko
done

python3 tools/book-kit/build_pages_site.py
```

최종 결과는 `dist/`에 생성됩니다. 한국어 online reader는 `dist/ko/`, PDF는 각 책의 `dist/ko/<book>/exported/`에 들어갑니다.

---

<sub>Keywords: Harness Engineering, Claude Code 가이드, Claude Code와 Codex 비교, AI coding agent, control plane, query loop, agent recovery, agent verification, local governance, approval policy</sub>
