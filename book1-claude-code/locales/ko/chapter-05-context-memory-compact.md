# 제5장 Context Governance: Memory, CLAUDE.md, Compact는 예산 제도다

## 5.1 context가 늘어나면 시스템은 저급한 착각에 빠지기 쉽다

“정보가 많을수록 시스템은 더 똑똑해진다”는 위험한 신화다. agent 시스템은 도서관이 아니며, context는 “저장하면 곧 소유하는” 창고가 아니다. context는 우선 비싸고, 쉽게 불어나며, 스스로 오염되는 budget이다. Claude Code는 이 문제를 낭만적으로 보지 않는다. 무엇을 불러오고 무엇을 잘라 낼지, 무엇을 오래 보존하고 무엇을 짧게 요약할지는 모두 runtime이 엄격하게 관리해야 할 일이다.

이 장에서는 Claude Code가 기억한 것에 짓눌려 멈추는 상황을 어떻게 막는지 살펴본다. “더 많이 기억하기”와 “memory governance”는 비슷해 보이지만 engineering 관점에서는 서로 다른 체계다.

## 5.2 `CLAUDE.md` 체계는 장기 instruction과 임시 대화를 섞으면 안 된다는 사실을 보여 준다

Claude Code는 `src/utils/claudemd.ts`의 시작 부분에서 memory 계층을 분명히 정의한다. instruction source를 다음과 같이 나눈다.

- managed memory, 예: `/etc/claude-code/CLAUDE.md`
- user memory, 예: `~/.claude/CLAUDE.md`
- project memory, 예: project root의 `CLAUDE.md`, `.claude/CLAUDE.md`, `.claude/rules/*.md`
- local memory, 예: `CLAUDE.local.md`

이 파일들은 우선순위와 directory 거리에 따라 불러온다. 현재 working directory에 가까운 project 규칙일수록 우선순위가 높다. 더 개인적이고 local에 가까운 규칙은 나중에 불러오므로 model attention의 앞쪽에 더 가깝게 놓인다.

이 구분은 매우 중요하다. Claude Code가 처음부터 “장기 협업 규칙”과 “이번 turn의 임시 대화”를 한데 섞기를 거부한다는 뜻이기 때문이다. 팀 규칙, 개인 선호, repository 제약은 하나의 user message보다 훨씬 오래 살아남는다. 이를 모두 chat history에 밀어 넣으면 시스템은 두 극단 사이를 오간다. 매 turn마다 전부 다시 주입해 context를 낭비하거나, model의 기억에 맡겼다가 언젠가 실수하게 된다.

`claudemd.ts`의 해법은 이런 안정적인 규칙을 발견 가능하고, 계층화되고, 조합 가능한 persistent instruction 시스템으로 만드는 것이다. 흥미로운 세부 사항도 있다. `@include`를 지원하면서도 명시적으로 허용한 여러 text extension만 받아들인다. Include의 편의성을 추구하는 동시에, binary나 거대한 문서, prompt에 들어가면 안 되는 대상을 실수로 끌어오는 흔한 사고를 경계한다는 뜻이다.

실전 경험이 있는 engineer다운 절제다. 시스템은 먼저 묻는다. 무엇이 system memory에 들어갈 가치가 있으며, 무엇은 들어오는 순간 오염이 되는가.

## 5.3 `MEMORY.md`는 index이지 일기장이 아니다

`CLAUDE.md`가 규칙 계층을 관리한다면 `memdir`는 더 세밀한 장기 memory를 처리한다. `src/memdir/memdir.ts`에는 반복해서 살펴볼 만한 설계가 있다. `ENTRYPOINT_NAME`은 `MEMORY.md`로 정의되어 있지만, 이 파일에 내용을 직접 쌓도록 권장하지 않는다. 명시적으로 index로 정의한다.

source code의 설명은 구체적이다. `buildMemoryLines()`는 memory 저장을 두 단계로 안내한다.

1. 구체적인 memory를 독립된 파일에 작성한다.
2. `MEMORY.md`에 한 줄짜리 pointer를 추가한다.

왜 이렇게 번거로운 절차가 필요할까. entrypoint file은 자주 불러오게 마련이다. 자주 불러오는 파일이 비대해지면 index의 무게가 전체 context를 서서히 끌어내린다.

그래서 `memdir.ts`에는 `MAX_ENTRYPOINT_LINES = 200`과 `MAX_ENTRYPOINT_BYTES = 25_000`이라는 hard limit가 있다. 한도를 넘으면 시스템은 즉시 `truncateEntrypointContent()`를 실행하고 끝에 분명한 경고를 덧붙인다. 일부만 불러왔으니 세부 내용은 topic file로 옮기라는 경고다.

통제 불능으로 커진 index를 너무 많이 겪은 사람이 만든 설계처럼 보인다. 모두가 알아서 절제하리라고 믿지 않고 “entrypoint는 짧아야 한다”를 hard constraint로 만든다. entrypoint file이 목차와 본문 역할을 모두 하려 들면 결국 어느 쪽도 되지 못하고, 누구도 다시 읽고 싶지 않은 불완전한 요약만 남는다.

Harness Engineering 관점에서 원칙은 분명하다. 장기 memory는 “entrypoint”와 “본문”으로 나눠야 한다. entrypoint는 낮은 비용으로 위치를 찾게 하고, 본문은 밀도 높은 내용을 담는다. 둘을 섞으면 entrypoint가 먼저 기능을 잃고, 뒤이어 memory 시스템 전체가 장식으로 전락한다.

## 5.4 Session memory는 단기 연속성도 chat history만으로 버틸 수 없음을 보여 준다

장기 memory만으로는 충분하지 않다. agent 시스템이 실제로 가장 어려움을 겪는 지점은 흔히 “이번 turn 전에 정확히 어디까지 진행했는가”다. 한 session 안에서의 연속성 문제다.

Claude Code는 `src/services/SessionMemory/prompts.ts`에 이를 위한 별도 template을 둔다. 기본 template에는 다음 section이 있다.

- `Current State`
- `Task specification`
- `Files and Functions`
- `Workflow`
- `Errors & Corrections`
- `Codebase and System Documentation`
- `Learnings`
- `Key results`
- `Worklog`

이 목록은 감상을 기록하기 위한 것이 아님을 한눈에 알 수 있다. 지금 어디까지 진행했는지, 어떤 함정을 만났는지, 어떤 파일을 바꿨는지, 다음에 무엇을 이어야 하는지에 집중한다. update prompt의 어조도 흥미롭다. source code는 다음을 명확히 요구한다.

- notes file은 Edit tool로만 갱신한다.
- note-taking 자체를 언급하지 않는다.
- template 구조를 바꾸지 않는다.
- `Current State`는 언제나 가장 최근 작업을 반영해야 한다.
- 모든 section은 정보 밀도가 높아야 하지만 budget을 지켜야 한다.

이는 Claude Code의 session memory가 “chat history를 하나 더 저장한 사본”이 아니라는 뜻이다. 현재 session을 앞으로 작업을 이어 가기 위한 운영 지침으로 정제한다. 대화를 완전히 재현하려 하지 않고, 나중에 계속 작업하는 데 반드시 필요한 골격을 compact한다.

매우 engineering다운 세부 사항도 있다. `prompts.ts`는 `MAX_SECTION_LENGTH = 2000`과 `MAX_TOTAL_SESSION_MEMORY_TOKENS = 12000`을 정의한다. Budget을 넘으면 세세하게 기억했다고 칭찬하는 대신 aggressively condense하라고 요구한다. 특히 `Current State`와 `Errors & Corrections`를 우선 보존한다.

이 설계가 말하는 바는 분명하다. 성숙한 시스템은 “작업을 이어 가는 데 가장 유용한 부분을 보존하는 일”을 미덕으로 여긴다. context budget은 working memory다. working memory의 첫 번째 책임은 실제로 사용할 수 있는 상태를 유지하는 것이다.

## 5.5 자동 compact는 context governance의 출발점이 budget governance임을 보여 준다

이제 장기 규칙, persistent memory, session memory를 모두 갖췄지만 context는 여전히 불어난다. Claude Code는 `src/services/compact/autoCompact.ts`에서 또 하나의 현실을 인정한다. 아무리 잘 정리해도 대화가 충분히 길어지면 결국 context window의 경계에 다다른다.

`getEffectiveContextWindowSize()`는 먼저 model context window에서 summary 출력용으로 남겨 둘 budget을 뺀다. `MAX_OUTPUT_TOKENS_FOR_SUMMARY`는 20,000 tokens를 명시적으로 예약한다. 시스템은 compact 자체에도 비용이 든다고 처음부터 가정하며, window가 거의 바닥난 뒤에야 살아남을 방법을 찾지 않는다.

이어서 `getAutoCompactThreshold()`는 유효 window에서 `AUTOCOMPACT_BUFFER_TOKENS = 13_000`을 다시 뺀다. warning threshold, error threshold, manual compact용 여유 공간에도 각각 별도의 buffer가 있다.

이 숫자들이 말하는 원리는 단순하다. context governance는 실패와 recovery를 위한 여유를 미리 남겨야 한다. 여유를 두지 않는 시스템은 평소에는 절약하는 것처럼 보이지만, 문제가 생기면 위험 비용을 다음 turn으로 미뤘을 뿐이라는 사실이 드러난다.

### Budget threshold 표 (thresholds)

- **`MAX_ENTRYPOINT_LINES`**: 값: `200`; 역할: `MEMORY.md` index file의 line 상한; source reference: `memdir/memdir.ts`.
- **`MAX_ENTRYPOINT_BYTES`**: 값: `25_000`; 역할: entrypoint file의 byte 상한; source reference: `memdir/memdir.ts`.
- **`MAX_SECTION_LENGTH`**: 값: `2_000`; 역할: session memory section별 상한; source reference: `SessionMemory/prompts.ts`.
- **`MAX_TOTAL_SESSION_MEMORY_TOKENS`**: 값: `12_000`; 역할: session memory 전체 budget; source reference: `SessionMemory/prompts.ts`.
- **`MAX_OUTPUT_TOKENS_FOR_SUMMARY`**: 값: `20_000`; 역할: compact summary 출력용 예약 공간; source reference: `compact/autoCompact.ts`.
- **`AUTOCOMPACT_BUFFER_TOKENS`**: 값: `13_000`; 역할: autocompact 경고 buffer; source reference: `compact/autoCompact.ts`.
- **`MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES`**: 값: `3`; 역할: 연속 실패 circuit breaker threshold; source reference: `compact/autoCompact.ts`.

`AutoCompactTrackingState`도 흥미롭다. `compacted`뿐 아니라 `turnCounter`, `turnId`, `consecutiveFailures`까지 기록한다. autocompact가 추적되고, 실패할 수 있으며, rate limit의 적용을 받는 runtime 동작이라는 뜻이다.

source code에는 매우 직접적인 교훈도 적혀 있다. 연속적인 autocompact 실패 때문에 한때 전 세계에서 많은 API call이 낭비되었고, 그래서 `MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES = 3`으로 정해 세 번 더 실패하면 circuit breaker를 작동시킨다. 실패할 수는 있지만, 기억 없이 무한히 실패해서는 안 된다는 태도다.

## 5.6 `compactConversation()`은 summary가 계속 작업할 수 있는 context를 재구성해야 함을 보여 준다

많은 사람이 compact를 들으면 “앞의 대화를 요약하는 작업”이라고 생각한다. Claude Code 구현은 훨씬 복잡하다. `src/services/compact/compact.ts`의 `compactConversation()`이 실제로 하는 일은 기존 context를 분해하고 요약한 뒤 필요한 attachment를 다시 주입해, compact 이후에도 작업할 수 있는 세계를 재구성하는 것이다.

먼저 compact 전 정리 과정을 보자. `stripImagesFromMessages()`는 image와 document를 `[image]`, `[document]` 같은 marker로 바꾼다. `stripReinjectedAttachments()`는 어차피 뒤에서 다시 주입할 attachment를 미리 제거해 token 낭비를 막는다. 이 두 동작만으로도 compact가 “summary에는 쓸모가 적지만 token 비용은 매우 큰” 부분을 선택적으로 버린다는 사실을 알 수 있다.

다음은 summary가 실패했을 때의 처리다. source code에는 compact 요청 자체가 `prompt too long`에 걸리는 난처한 상황을 위한 `truncateHeadForPTLRetry()`가 있다. 주 경로뿐 아니라 문제를 해결하는 tool 자체도 실패할 수 있음을 인정한다. demo가 아니라 현실 세계에 가까운 설계다.

compact에 성공한 뒤에도 Claude Code는 summary 하나만 남기지 않는다. 다음 작업을 추가로 수행한다.

- 오래된 `readFileState` 비우기
- post-compact file attachment 다시 생성
- plan attachment 다시 주입
- plan mode attachment 다시 주입
- invoked skill attachment 다시 주입
- deferred tool, agent listing, MCP instruction의 delta attachment 다시 주입
- session start hook과 post-compact hook 실행
- pre-compact token 수와 boundary 정보를 기록한 compact boundary message 작성

이 동작을 함께 보면 뜻이 분명하다. compact의 목적은 “작업을 계속하는 데 필요한 runtime 환경”을 다시 갖추는 것이다. summary는 중간 산출물이지 최종 목적이 아니다.

따라서 Claude Code의 compact는 대화 요약이라기보다 controlled reboot에 가깝다. 오래된 context를 새로운 작업 기반으로 변환한다. 기억할 가치가 있는 설계다. 많은 시스템은 앞 절반만 처리한다. 그 결과 compact 뒤에 “대략적인 내용은 기억”하면서도 tool 상태, plan 상태, attachment 상태를 잃고, 자신이 무엇을 하던 중이었는지 되찾는 데 다시 여러 turn을 쓴다.

## 5.7 context governance의 핵심은 작업 semantics를 보존하는 것이다

`compact.ts`의 후반부를 보면 Claude Code가 일관되게 작업 semantics를 보존하려 한다는 사실을 알 수 있다.

최근 접근한 file attachment를 복원하는 이유는 이 파일들이 현재 작업 면의 부분적인 현실을 구성하기 때문이다. Plan mode를 복원하는 이유는 그렇지 않으면 model이 compact 뒤에 자신이 아직 plan discipline 안에 있다는 사실을 잊을 수 있기 때문이다. Invoked skill의 내용도 보존하지만 skill마다 token cap을 둬 post-compact 단계에서 skill이 주객을 뒤바꾸지 못하게 한다.

source code의 한 문장이 이를 잘 표현한다. per-skill truncation beats dropping. 잘라 내야 하더라도 block 전체를 버리기보다 가장 중요한 앞부분의 제약을 남긴다는 뜻이다. 이것이 단순한 throttling과 governance의 차이다. throttling은 무작정 자르고, governance는 어디를 자르고 무엇을 보존할지 안다.

여기서 안정적인 교훈을 하나 얻을 수 있다. context 시스템은 겉으로 정보량이 가장 많아 보이는 것을 우선 보존하는 대신, 행동 semantics를 유지하는 대상을 우선 보존해야 한다. file 세부 내용, 현재 plan, error correction, skill 제약은 다음 행동을 올바르게 수행할 수 있는지를 직접 결정한다. 반대로 길고 반복되는 chat history, 되풀이되는 attachment, runtime이 언제든 다시 가져올 수 있는 정보는 계속 자리를 차지할 필요가 없다.

## 5.8 source code에서 끌어낼 수 있는 다섯 번째 원칙

이 장은 마지막에 한 문장으로 정리할 수 있다.

> context는 working memory다. governance의 목적은 시스템이 작업을 계속할 수 있도록 하는 것이다.

Claude Code source code의 여러 계층이 이 판단을 함께 뒷받침한다.

- `claudemd.ts`는 장기 instruction을 계층별로 불러온다. 안정적인 규칙과 임시 대화를 따로 governance해야 한다는 뜻이다.
- `memdir.ts`는 `MEMORY.md`를 index로 정의하고 강제로 truncate한다. entrypoint file은 짧고 주소를 찾기 쉬워야 한다는 뜻이다.
- `SessionMemory/prompts.ts`는 고정 template으로 session 연속성을 정제하고 section과 전체 분량에 budget을 둔다. 단기 memory도 구조화해야 한다는 뜻이다.
- `autoCompact.ts`는 compact용 출력 budget, buffer, 실패 circuit breaker를 미리 둔다. context window를 위험을 고려해 운영해야 한다는 뜻이다.
- `compact.ts`는 summary 뒤에 plan, file, skill, tool attachment, hook 상태를 복원한다. compact의 목표는 보기 좋은 summary가 아니라 작업 semantics를 재구성하는 것이라는 뜻이다.

engineering 원칙으로 정리하면 다음과 같다. 장기 규칙, 장기 memory, session 연속성은 계층화하고 뒤섞지 않는다. entrypoint형 memory는 작게 유지한다. session summary는 “완전한 회상”이 아니라 “작업 계속”을 지원한다. compact는 exception이 아니라 주 경로다. compact 뒤에는 runtime semantics가 반드시 보존되어야 한다.

다음 장에서는 이 governance 시스템이 한계에 부딪힐 때 어떻게 해야 하는지 살펴본다. 실제 시스템은 결국 `prompt too long`, `max output tokens`, hook 무한 loop, 서로 충돌하는 recovery branch 같은 문제를 만난다. 그때가 되어야 agent 시스템이 “아무 일도 생기지 않기를 바라는지”, 아니면 “문제가 생긴 뒤에도 계속 작동하도록 진지하게 설계했는지” 알 수 있다.
