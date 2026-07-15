# 제2장 두 control plane: prompt 조립과 instruction fragment

![control plane 비교 그림](diagrams/diag-01-control-plane-comparison-ko.png)

## 2.1 control plane은 우선 문체의 문제가 아니다

prompt를 논하면 문체 이야기로 빠지기 쉽다. system control의 핵심이 오래 일한 engineer처럼 보이는 문장을 쓰는 데 있다고 여기는 것이다. 이는 경찰 제도를 말투로 이해하는 것과 비슷하다. Claude Code와 Codex는 모두 그렇게 보지 않는다. 둘 다 model을 향한 instruction을 behavior control의 일부로 다루지만 구현 방식은 다르다. 여기서 control plane은 instruction, permission, policy의 우선순위를 정하는 통제 계층이다. Claude Code는 여러 계층을 조립한다. `constants/prompts.ts`, `utils/systemPrompt.ts`, `claudemd.ts`, memory, output style을 runtime 조건에 따라 system prompt에 주입한다. 핵심은 문구가 아니라 여러 source의 우선순위를 정하고 충돌을 피하는 방법이다. Codex는 구조화된 fragment를 사용한다. `instructions/src/fragment.rs`는 `AGENTS.md`와 skill의 fragment marker를 정의하고, `user_instructions.rs`는 user instruction을 directory와 boundary marker가 있는 message로 serialize한다. instruction은 임의로 이어 붙이는 free-form text가 아니라 시작, 끝, source type이 있는 context 단위다.

## 2.2 Claude Code의 control plane은 동적인 assembly line이다

Claude Code의 system prompt에는 단순한 전제가 있다. control plane은 task, memory, tool capability, 팀의 주입 내용에 따라 달라지며 고정 text가 아니다. 그래서 assembly line처럼 작동한다. default prompt가 바탕이 되고 append prompt가 요구 사항을 더하며 agent prompt가 role을 보충하고 `CLAUDE.md`와 memory가 현장 조건을 가져온다. 하나의 main loop가 여러 상황에 맞춰질 수 있다는 장점이 있지만 조립 순서를 반드시 관리해야 한다. 계층을 계속 쌓으면 서로 덮어쓰거나 의미가 희석되기 쉽다. 그래서 runtime의 prompt governance에 크게 의존한다. control plane은 끊임없이 주입되고 덮이고 접히고 압축되는 동적 조합이지 고정된 법규가 아니다. 이 성격은 loop와 잘 맞는다. 매 turn마다 "지금 무엇이 가장 중요한가"를 다시 계산해야 한다.

## 2.3 Codex의 control plane은 번호를 붙인 문서 체계다

Codex는 반대쪽에 가깝다. instruction을 model이 알아서 이해해야 하는 free-form text로 두려 하지 않는다. `ContextualUserFragmentDefinition`이라는 이름부터 fragment type, 시작과 끝의 boundary, wrapping rule, message conversion을 강조한다. local rule은 단순히 내용이 있는 것으로는 부족하고 어느 종류의 내용인지 식별할 수 있어야 한다. `AGENTS.md`는 명시적인 fragment이고, skill은 분명한 경계로 감싼 context 단위다. 여기서 instruction fragment는 source와 boundary가 표시된 instruction 단위다.

이는 개념을 보기 좋게 이름 붙이는 데서 끝나지 않는다. `fragment.rs`는 `AGENTS_MD_START_MARKER` / `AGENTS_MD_END_MARKER` / `SKILL_OPEN_TAG` / `SKILL_CLOSE_TAG`를 상수로 정의한다. `ContextualUserFragmentDefinition::wrap()`과 `into_message()`는 이를 `ResponseItem::Message`로 감싼다. `user_instructions.rs`의 `UserInstructions`는 directory를 `# AGENTS.md instructions for ...` 형식으로 serialize하고, `SkillInstructions`는 `<name>`과 `<path>`도 담는다. Codex는 "이 rule이 어느 directory와 어느 skill file에서 왔는가"조차 model이 추측하게 두지 않는다.

직접적인 결과는 control plane의 debuggability가 높아진다는 것이다. 어느 내용이 어디서 왔는지 한눈에 알 수 있다. 프로그램으로 다루고 확장하기도 쉽다. 오늘은 marker만 있지만 내일은 precedence, merge rule, visibility rule로 세분할 수 있다.

### 골격: 두 control plane 조립 (skeleton)

```
// 골격: Claude Code 동적 조립  (source: constants/prompts.ts, utils/systemPrompt.ts, claudemd.ts)
system_prompt = concat(
    default_prompt,           // 바탕
    append_prompt,            // 추가 요구 사항
    agent_prompt,             // role
    claudemd_layers,          // team / personal / project
    memory_sections,          // session memory
    output_style              // 표현 제약
)
// runtime의 매 loop에서 다시 계산: memory prefetch, collapse, microcompact, autocompact

// 골격: Codex fragment 조립  (source: instructions/src/fragment.rs, user_instructions.rs)
for frag in [agents_md, skill, user_instructions]:
    body = ContextualUserFragmentDefinition::wrap(
        START_MARKER, content, END_MARKER,
        meta { source_dir, name, path }
    )
    msg  = frag.into_message()              // -> ResponseItem::Message
    thread.append(msg)
```

### 불변 조건 (invariants)

```
assert every fragment has matching (START_MARKER, END_MARKER)   # marker는 쌍을 이룸
assert fragment.source ∈ {AGENTS_MD, SKILL, USER}              # type을 식별할 수 있음
assert precedence(project) > precedence(team) > precedence(default)  # 우선순위가 단조로움
assert claudemd_layers 덮어쓰기 순서 = team → personal → project     # 뒤의 주입이 앞의 주입을 덮음
assert child_agents_md enabled ⇒ scope/precedence 설명 추가     # scope가 명시적임
```

## 2.4 AGENTS.md와 CLAUDE.md: 같은 local rule, 다른 성격

`CLAUDE.md`는 engineering 현장의 게시판에 더 가깝다. task directory 가까이에 있고 memory, skill과 함께 "작업할 때 기억해야 할 것"을 구성하므로 상식, 금기, local rule을 기록하기에 적합하다. 반면 Codex는 `AGENTS.md`를 hierarchy의 문제로 끌어온다. `docs/agents_md.md`는 현재 `AGENTS.md`가 없더라도 `child_agents_md`를 활성화하면 system이 scope와 precedence에 관한 설명을 추가한다고 명시한다. Codex가 신경 쓰는 것은 rule의 존재 여부만이 아니다. rule의 적용 범위와 상속 관계를 system이 명시했는지도 살핀다.

한 문장으로 정리하면 Claude Code는 현장 rule을 session에 넣고, Codex는 현장 rule을 제도에 넣는다.

## 2.5 두 control plane의 비용

runtime assembly line은 유연하지만 완전히 형식화하기 어렵고 main loop와 engineering 경험에 의존한다. rule이 많아지면 서로 덮어쓰거나 의미가 희석되지 않게 막아야 한다. structured fragment는 더 명시적이지만 더 무겁다. marker, type, serialization, injection method를 모두 정의해야 하고 무엇을 first-class object로 삼을지도 구분해야 한다. 앞쪽은 경험 기반 control을 키우고 뒤쪽은 제도 기반 control을 키운다. 하나는 유연하지만 충분히 명시적이지 않고, 다른 하나는 명확하지만 구조를 유지하는 비용이 계속 든다.

## 2.6 이 장의 비교 결론

> Claude Code는 prompt를 runtime control plane에서 동적으로 조립한 결과로 보고, Codex는 instruction을 식별하고 감싸고 serialize할 수 있는 structured fragment로 본다.

앞쪽은 현장 연출자에 가깝고 뒤쪽은 제도 담당자에 가깝다. 어느 쪽이 더 앞선지를 묻는 것은 의미가 없다. 중요한 것은 system이 어떤 통제 실패를 더 두려워하는가다. 긴 session에서 instruction이 왜곡되거나 현장 변화가 너무 빠른 것이 걱정이라면 Claude Code의 dynamic assembly가 더 적합하다. rule source가 불분명하고 scope가 모호하며 system 차원의 governance가 어렵다는 점이 걱정이라면 Codex의 fragment 구조가 더 적합하다. 다음 장에서는 더 깊은 차이를 살핀다. 연속성이 query loop에 놓이는가, 아니면 thread, rollout, state처럼 더 명시적인 구조에 놓이는가?
