# 제2장 Prompt는 인격이 아니라 control plane이다

## 2.1 prompt를 persona로 보는 것은 흔한 오해다

system prompt라는 말을 들으면 많은 사람은 익숙한 문구부터 떠올린다. 당신은 누구이고, 무엇을 잘하며, 가능하면 일관된 persona까지 갖추라는 식이다. text로 대화하는 system에는 이런 이해만으로 충분할 수 있다. 하지만 file을 읽고, tool을 호출하고, shell을 다루고, permission을 처리하며, 여러 turn에 걸쳐 실행하는 agent system에는 분명히 부족하다. persona는 "무엇처럼 보이는가"에 답하고, control plane은 "무엇을 할 수 있는가, 언제 하는가, 잘못되면 어떻게 하는가, 누가 fallback을 책임지는가"에 답한다. 둘은 서로 다른 layer다.

Claude Code의 구현이 이를 직접 보여 준다. Claude Code의 system prompt, 즉 model의 기본 role과 행동 제약을 정하는 지시 묶음은 계층적으로 조립되는 행동 block의 집합이다. 인물 소개문보다 runtime protocol에 가깝다.

## 2.2 source code를 보면 Claude Code의 prompt는 처음부터 계층적이다

`src/constants/prompts.ts:444`의 `getSystemPrompt()`에서 Claude Code는 하나의 완성된 string이 아니라 여러 section으로 이루어진 array를 반환한다. 이 세부 사항은 중요하다. prompt가 여러 block으로 나뉘는 순간 system은 서로 다른 책임을 가진 제약이 내부에 존재한다는 사실을 공식적으로 인정한다.

이 section에는 적어도 몇 가지 범주의 내용이 들어간다.

먼저 identity와 전체 mission이 있다. `src/constants/prompts.ts:175`에서 system은 자신이 사용 가능한 tool로 사용자의 software engineering task를 완수하는 interactive agent라고 밝힌다. URL을 함부로 추측하지 않는 것 같은 safety constraint도 함께 들어 있다.

그다음은 system-level rule이다. `src/constants/prompts.ts:186`부터 system은 다음을 명시한다.

- 사용자가 볼 수 있는 text가 무엇인지
- tool call이 permission approval을 일으킬 수 있다는 점
- 사용자가 거부한 action을 기계적으로 retry해서는 안 된다는 점
- tool result와 user message 안에 system-reminder가 섞여 들어올 수 있다는 점
- context가 자동으로 compact될 수 있다는 점

이 rule에는 뚜렷한 공통점이 있다. model이 "영리한 assistant처럼 보이는지"에는 관심이 없고, 규칙을 지키는 executor인지에 관심이 있다. 이것이 control plane의 어조다. 핵심 임무는 경계를 정의하는 것이다.

이어 `src/constants/prompts.ts:199`부터 task를 수행할 때 지켜야 할 engineering instruction이 나온다. 요구사항을 함부로 추가하지 않고, 권한을 넘어 최적화하지 않으며, 결과를 완전해 보이게 하려고 verification failure를 숨기지 않고, 필요하지 않은 abstraction을 만들지 않는다는 내용이다. writing style 지침처럼 보일 수 있지만 실제로는 engineering constraint와 단단히 연결되어 있다. 무엇이든 "도움이 되게 알아서 최적화하는" model은 제품 관점에서는 열정적으로 보여도 engineering 관점에서는 상당히 위험할 수 있다.

따라서 source 구조만 보아도 알 수 있다. Claude Code의 prompt는 복잡한 runtime 안에서 model이 경계를 지키게 하는 수단으로 설계되어 있다.

## 2.3 Prompt의 진짜 가치는 text 자체가 아니라 우선순위에 있다

prompt가 text로 존재한다는 사실만으로는 control plane이라고 부르기에 부족하다. system이 strict precedence를 정의했는지가 이를 결정한다.

`src/utils/systemPrompt.ts:28`부터 시작하는 `buildEffectiveSystemPrompt()`에서 확인할 수 있다. 이 code는 prompt source를 다음과 같은 명확한 순서로 구성한다.

1. override system prompt
2. coordinator system prompt
3. agent system prompt
4. custom system prompt
5. default system prompt

마지막에는 `appendSystemPrompt`를 공통으로 이어 붙인다.

proactive mode를 처리하는 방식은 더 직접적이다. `src/utils/systemPrompt.ts:99` 이후 agent prompt와 proactive mode가 함께 존재하면 agent prompt는 default prompt를 대체하지 않고 그 뒤에 추가된다. 일반 규칙 위에 직무 설명을 더할 수는 있지만, 직무 설명이 일반 규칙을 지워서는 안 된다는 뜻이다.

### Prompt 조립의 우선순위 chain (skeleton)

```
// skeleton: buildEffectiveSystemPrompt()  (src/utils/systemPrompt.ts:28)
sources = [override, coordinator, agent, custom, default]
base = first_present(sources)           // 우선순위가 높은 source가 default 전체를 대체한다
if proactive_mode and agent:
    base = default + agent              // 예외: 대체하지 않고 layer로 추가한다
return base + appendSystemPrompt        // append는 항상 마지막이다

assert exists unique base in sources                # baseline은 하나여야 한다
assert precedence(override) > precedence(default)   # 순서는 hard-coded이며 "last write wins"가 아니다
assert appendSystemPrompt never replaces base       # append는 base를 대체할 수 없다
```

이 invariant 가운데 하나라도 깨지면 prompt는 가장 나중에 쓴 사람이 결정권을 갖는 낙서판으로 퇴행한다.

## 2.4 Prompt는 static copy가 아니라 memory system과 연결된다

앞의 내용만으로도 runtime handbook에 가까워 보인다. Claude Code가 memory와 `CLAUDE.md`를 다루는 방식을 보면 더 분명해진다. 여기서 prompt는 "model에게 보여 주는 한 문단"이 아니라 context governance 전체로 들어가는 입구다.

`src/utils/claudemd.ts:1153`의 `getClaudeMds()`에서 system은 project instructions, local instructions, team memory, auto memory처럼 서로 다른 source의 내용을 하나의 format으로 정리한 뒤 prompt와 연결된 context에 합친다. 각 내용의 provenance도 세밀하게 표시한다. project-level instruction인지, 사용자의 private project instruction인지, 공유 team memory인지, session을 넘어 지속되는 auto memory인지 구분한다.

`src/memdir/memdir.ts:187`부터 시작하는 `buildMemoryLines()`에서는 "memory를 어떻게 저장하는가"라는 rule 자체가 prompt의 일부가 된다. system은 model에게 다음을 명확히 알린다.

- memory는 file-based persistence system이다
- `MEMORY.md`는 본문이 아니라 index다
- frontmatter를 어떤 형식으로 작성해야 하는가
- 어떤 정보는 저장해서는 안 되는가
- plan과 task를 memory entry로 잘못 사용해서는 안 된다

이는 매우 중요하다. prompt의 책임을 "현재 행동을 제약하는 일"에서 "미래의 지식을 축적하는 방식을 제약하는 일"로 확장하기 때문이다. 일반적으로 말하는 prompting을 넘어 runtime 참여자를 위한 knowledge-governance protocol에 가깝다.

다시 말해 Claude Code는 prompt로 "이번 turn에 어떻게 말할지"만 규정하지 않는다. "장기 memory가 어떻게 형성될지"도 규정한다. system이 이 단계에 도달하면 prompt는 더 이상 tone의 문제가 아니라 제도의 문제가 된다.

## 2.5 진짜 control plane은 cache와 compute cost도 고려한다

prompt를 설명할 때 performance를 떠올리는 사람은 많지 않다. prompt는 model에 넣는 text일 뿐이니 잘 쓰기만 하면 된다는 생각이 흔하다. Claude Code의 구현은 더 현실적이다. prompt는 compute cost이기도 하다. 복잡하고 자주 바뀔수록 cache hit rate가 낮아지고, system은 더 비싸고 느려진다.

`src/constants/systemPromptSections.ts:16` 이후 system은 prompt section을 두 종류로 나눈다.

- cache 가능한 `systemPromptSection`
- cache를 깨뜨리는 `DANGEROUS_uncachedSystemPromptSection`

`resolveSystemPromptSections()`는 이미 계산한 내용을 우선 cache에서 가져오고 필요할 때만 다시 계산한다. `clearSystemPromptSections()`는 `/clear`나 `/compact` 뒤에 이 state를 비운다.

겉으로는 optimization처럼 보이지만 이것도 control plane에 속한다. 실제로 실행되는 prompt system은 표현력만 고려하고 throughput, latency, cache에 미치는 영향을 외면할 수 없다. Claude Code는 `getSystemPrompt()` 안에서 static segment와 dynamic segment 사이에 boundary까지 명시적으로 둔다. `src/constants/prompts.ts:560` 이후에서 확인할 수 있다. 어떤 content는 session 안에서 비교적 안정적이고, 어떤 content는 turn마다 바뀐다는 사실을 설계 차원에서 인정한 것이다. 둘을 섞어 cache를 낭비해서는 안 된다.

engineering system이 "prompt의 어느 부분이 cache를 무효화하는가"를 고민하기 시작했다면 prompt를 더 이상 copywriting으로 보지 않는다는 뜻이다. copywriting은 표현의 완결성을 추구한다. control plane은 관리 가능성, 재사용성, 예측 가능한 행동 비용을 추구한다. 둘이 다루는 문제는 다르다.

## 2.6 사용자는 prompt를 override할 수 있지만 이 구조를 건너뛸 수는 없다

Claude Code는 사용자를 default prompt에 가두지 않는다. 오히려 CLI가 override와 append를 명시적으로 지원한다.

`src/main.tsx:1342` 이후 system은 `--system-prompt`, `--system-prompt-file`, `--append-system-prompt`, `--append-system-prompt-file` 같은 option을 처리한다. 사용자는 자신의 rule을 가져올 수 있다.

하지만 핵심은 따로 있다. override와 append를 허용하더라도 최종 조립은 여전히 하나의 `buildEffectiveSystemPrompt()`를 거친다. customization을 허용하면서도 질서는 포기하지 않는다. 사용자가 content를 바꿀 수는 있지만 system은 구조를 유지한다.

구조 없는 customization은 결국 또 다른 자의성으로 무너진다. 오늘 한 section을 넣고, 내일 다른 section을 빼고, 모레 어떤 agent가 baseline constraint를 대체하면 system 행동은 임시 구두 공지처럼 변해 간다. Claude Code는 사용자가 수정할 수 있게 하되, 그 수정이 정해진 precedence와 layering mechanism 안에서 일어나게 한다.

## 2.7 prompt가 대사보다 헌법에 가까운 이유

앞의 내용을 한데 놓으면 매우 분명한 결론을 얻을 수 있다.

Claude Code의 prompt는 헌법에 가깝다.

대사는 무대 위 인물이 하는 말이다. 헌법은 권력의 경계, 책임 관계, 예외를 처리하는 방식을 규정한다. Claude Code의 prompt는 다음 구조적 조건을 충족하므로 후자에 더 가깝다.

- 하나의 덩어리가 아니라 여러 layer로 나뉜다
- 가장 나중에 쓴 사람이 정하는 방식이 아니라 precedence가 있다
- memory, `CLAUDE.md`, agent instructions, MCP instructions와 함께 완전한 control plane을 구성한다
- 즉흥적으로 text를 이어 붙이는 대신 cache와 dynamic section mechanism을 갖는다
- system 밖에 떠 있는 장식물이 아니라 runtime과 긴밀히 결합된다

그래서 "좋은 prompt 작성"만 따로 떼어 놓으면 가치가 제한적이다. 더 중요한 질문은 prompt가 system architecture에서 어디에 있고, 어떤 module과 협력하며, permission, state, context, 장기 memory governance에 참여하는가다. 여기에 답하지 못하면 이른바 좋은 prompt는 순조로운 특정 scenario에서만 잠시 옳을 뿐이다.

## 2.8 source code에서 끌어낸 두 번째 원칙

이 장의 결론은 한 문장으로 정리할 수 있다.

> Prompt의 가치는 명확한 control structure에 편입되어 있는지에 달려 있다.

Claude Code source code의 여러 module이 이를 함께 증명한다.

- `constants/prompts.ts`는 prompt를 하나의 선언문이 아니라 section으로 나뉜 control structure로 만든다
- `utils/systemPrompt.ts`는 prompt source의 strict precedence를 규정한다
- `utils/claudemd.ts`는 project-level content와 장기 memory를 context assembly에 포함한다
- `memdir/memdir.ts`는 prompt를 사용해 장기 memory의 저장 rule을 규정한다
- `constants/systemPromptSections.ts`는 prompt를 cache, invalidation, section별 recomputation이 가능한 runtime object로 만든다

따라서 성숙한 agent system의 prompt를 "model을 역할에 몰입시키는 첫 대사"로 이해해서는 안 된다. prompt는 실행 중인 제도 문서에 가깝다. 제도 문서도 명료하게 쓸 수 있지만, 가장 중요한 속성은 언제나 제약력이다.

다음 장에서는 더 단단한 구조인 query loop를 다룬다. 아무리 좋은 control plane도 결국 execution cycle 안에서 작동해야 한다. prompt는 경계를 규정하고 loop는 운명을 결정한다. system이 결국 어떤 모습이 되는지는 매 turn을 어떻게 이어 가고, interrupt하고, recovery하는지에 관한 state machine에서 드러난다.
