# 부록 C Source map: 각 장의 근거가 되는 파일

이 책은 source code 전체를 따라가는 해설서는 아니지만, source code에 근거해 썼다. 이 부록에서는 각 장의 주요 근거가 되는 file을 하나의 map으로 정리한다.

이 map은 완전한 index가 아니다. 이 책의 주장과 직접 관련된 핵심 file만 나열한다.

저작권의 경계도 덧붙인다. 이 source map의 목적은 분석의 근거가 되는 file을 밝히는 데 있지, 그 file의 본문을 함께 제공하겠다고 약속하는 데 있지 않다. 필요한 engineering reference, module 위치, 구조 분석만 남기며 source code 사본이나 긴 구현 구절은 싣지 않는다.

## C.1 제1장 Harness Engineering이 필요한 이유

핵심 file:

- `src/constants/prompts.ts`
- `src/utils/systemPrompt.ts`
- `src/query.ts`
- `src/services/tools/toolOrchestration.ts`
- `src/tools/BashTool/prompt.ts`

이 장의 주요 논거:

- prompt는 인격을 포장하는 수단이 아니라 control plane의 구성 요소다
- query loop가 agent system의 골격이다
- tool과 Bash의 risk profile은 Harness가 필요한 이유를 보여 준다

## C.2 제2장 Prompt는 인격이 아니라 control plane이다

핵심 file:

- `src/constants/prompts.ts`
- `src/utils/systemPrompt.ts`
- `src/utils/claudemd.ts`
- `src/memdir/memdir.ts`
- `src/constants/systemPromptSections.ts`
- `src/main.tsx`

이 장의 주요 논거:

- system prompt를 계층적으로 조립한다
- `CLAUDE.md`와 memory가 control plane의 입력이 된다
- 동적인 system reminder와 context injection을 사용한다

## C.3 제3장 Query Loop: agent 시스템의 심장박동

핵심 file:

- `src/query.ts`
- `src/QueryEngine.ts`

이 장의 주요 논거:

- query loop는 state machine의 성질을 가진다
- model 호출보다 input governance가 먼저다
- streaming event 소비와 recovery branch가 결합된다
- QueryEngine이 conversation lifecycle을 소유한다

## C.4 제4장 Tool, Permission, Interrupt: agent는 왜 현실 세계에 직접 손대면 안 되는가

핵심 file:

- `src/services/tools/toolOrchestration.ts`
- `src/services/tools/toolExecution.ts`
- `src/services/tools/StreamingToolExecutor.ts`
- `src/hooks/useCanUseTool.tsx`
- `src/utils/permissions/PermissionResult.ts`
- `src/tools/BashTool/prompt.ts`
- `src/tools/BashTool/bashPermissions.ts`

이 장의 주요 논거:

- concurrency safety와 정해진 순서의 context replay가 필요하다
- tool execution을 wrapping layer로 감싼다
- `allow / deny / ask` permission 의미를 구분한다
- streaming tool interrupt를 synthetic result로 마무리한다
- Bash에는 별도의 강한 governance가 필요하다

## C.5 제5장 Context Governance: Memory, CLAUDE.md, Compact는 예산 제도다

핵심 file:

- `src/utils/claudemd.ts`
- `src/memdir/memdir.ts`
- `src/services/SessionMemory/prompts.ts`
- `src/services/compact/autoCompact.ts`
- `src/services/compact/compact.ts`
- `src/query.ts`

이 장의 주요 논거:

- `CLAUDE.md`를 계층적으로 발견하고 불러온다
- `MEMORY.md`는 본문 저장소가 아니라 진입 index다
- session memory가 구조적인 연속성을 제공한다
- autocompact에는 threshold, buffer, circuit breaker가 있다
- compact 뒤에 작업 의미를 다시 구성한다

## C.6 제6장 오류와 recovery: 실패 뒤에도 계속 작업하는 agent 시스템

핵심 file:

- `src/query.ts`
- `src/services/compact/autoCompact.ts`
- `src/services/compact/compact.ts`
- `src/services/api/withRetry.ts`

이 장의 주요 논거:

- recoverable error를 곧바로 노출하지 않고 보류한다
- prompt too long은 collapse drain과 reactive compact로 처리한다
- `max_output_tokens`에는 escalate와 resume 전략을 사용한다
- autocompact failure에 circuit breaker를 적용한다
- compaction 자체의 PTL에도 retry한다

## C.7 제7장 multi-agent와 verification: 분업과 검증으로 불안정성 관리하기

핵심 file:

- `src/utils/forkedAgent.ts`
- `src/coordinator/coordinatorMode.ts`
- `src/tasks/LocalAgentTask/LocalAgentTask.tsx`
- `src/utils/hooks/hooksConfigManager.ts`
- `src/skills/bundled/verify.ts`
- `src/memdir/memoryTypes.ts`

이 장의 주요 논거:

- forked agent의 cache-safe parameter와 state isolation이 필요하다
- coordinator가 synthesis를 책임진다
- verification을 독립적인 단계로 둔다
- subagent lifecycle hook을 사용한다
- task cleanup과 parent-child abort 전파가 필요하다
- stale memory에는 verification discipline을 적용한다

## C.8 제8장 팀 도입: 영리한 tool을 지속 가능한 workflow로 바꾸기

핵심 file:

- `src/utils/claudemd.ts`
- `src/tools/SkillTool/prompt.ts`
- `src/tools/SkillTool/SkillTool.ts`
- `src/utils/forkedAgent.ts`
- `src/utils/hooks/hooksConfigManager.ts`
- `src/main.tsx`

이 장의 주요 논거:

- 팀 `CLAUDE.md`는 계층을 통해 안정성을 얻는다
- skill은 prompt 모음이 아니라 실행 semantics를 가진 workflow module이다
- approval boundary와 allow rule의 범위를 관리한다
- hook을 통해 lifecycle governance를 수행한다
- session startup에서 instruction과 skill을 불러오는 방식을 관리한다

## C.9 제9장 Harness Engineering의 열 가지 원칙

제9장은 하나의 file에서 직접 도출한 내용이 아니다. 앞선 모든 장에서 다룬 핵심 module이 함께 드러내는 system 구조를 압축한 결과다.

- prompt assembly
- query loop
- tool orchestration
- permission model
- context governance
- recovery system
- multi-agent orchestration
- team governance hooks
