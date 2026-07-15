# 부록 A Source map: 이 비교가 주로 근거로 삼은 파일

이 부록은 한 가지 일만 한다. 각 장의 판단이 주로 어떤 파일에 근거하는지 밝힌다. source code를 전재한 목록이 아니며, 이 책이 주장과 함께 관련 source code 사본을 제공한다는 뜻도 아니다.

여기에도 같은 경계가 적용된다.

- 필요한 engineering 인용과 module 위치만 최소한으로 제시한다
- Claude Code나 Codex의 구현 본문을 싣지 않는다
- 긴 source code를 옮겨 적지 않는다

## A.1 Claude Code 쪽의 주요 근거

전체 control plane과 prompt:

- `src/constants/prompts.ts`
- `src/utils/systemPrompt.ts`
- `src/utils/claudemd.ts`
- `src/memdir/memdir.ts`

runtime loop와 recovery:

- `src/query.ts`
- `src/QueryEngine.ts`
- `src/services/compact/autoCompact.ts`
- `src/services/compact/compact.ts`

tool과 permission:

- `src/services/tools/toolOrchestration.ts`
- `src/services/tools/toolExecution.ts`
- `src/services/tools/StreamingToolExecutor.ts`
- `src/hooks/useCanUseTool.tsx`
- `src/tools/BashTool/prompt.ts`
- `src/tools/BashTool/bashPermissions.ts`

multi-agent, skill, hook:

- `src/utils/forkedAgent.ts`
- `src/coordinator/coordinatorMode.ts`
- `src/tasks/LocalAgentTask/LocalAgentTask.tsx`
- `src/tools/SkillTool/SkillTool.ts`
- `src/tools/SkillTool/prompt.ts`
- `src/utils/hooks/hooksConfigManager.ts`

## A.2 Codex 쪽의 주요 근거

핵심 module 골격:

- `core/src/lib.rs`
- `tools/src/lib.rs`
- `skills/src/lib.rs`
- `hooks/src/lib.rs`

instruction fragment와 user injection:

- `instructions/src/lib.rs`
- `instructions/src/fragment.rs`
- `instructions/src/user_instructions.rs`
- `docs/agents_md.md`

tool, approval, exec policy:

- `tools/src/local_tool.rs`
- `tools/src/agent_tool.rs`
- `execpolicy/src/lib.rs`
- `docs/execpolicy.md`
- `docs/sandbox.md`

thread와 state:

- `sdk/typescript/src/thread.ts`
- `core/src/lib.rs`
- `core/src/thread_manager.rs`
- `core/src/rollout.rs`
- `core/src/state_db_bridge.rs`
- `core/src/message_history.rs`

hook event engine:

- `hooks/src/engine/mod.rs`

## A.3 장별 대응 관계

제1장:

- Claude Code의 `query.ts`, `toolOrchestration.ts`
- Codex의 `core/src/lib.rs`

제2장:

- Claude Code의 prompt assembly와 `CLAUDE.md`
- Codex의 `fragment.rs`, `user_instructions.rs`

제3장:

- Claude Code의 query loop와 QueryEngine
- Codex의 `thread.ts`, 그리고 외부에 공개된 `thread_manager`, `rollout`, `state_db_bridge` 주변 module

제4장:

- Claude Code의 tool orchestration, Bash 제한, permission semantics
- Codex의 `tools/src/lib.rs`, `local_tool.rs`, `execpolicy/src/lib.rs`

제5장:

- Claude Code의 skill, hook, memory system
- Codex의 skill system과 hook engine

제6장:

- Claude Code의 forked agent 설계와 verification discipline
- Codex의 agent tool 집합과 thread, rollout, state 구조

제7장:

- 앞에서 다룬 전체 파일 집합을 종합해 내린 판단
