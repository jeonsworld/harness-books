# 서문: 두 Harness를 같은 말의 부속품처럼 볼 필요는 없다

두 AI coding Harness를 비교할 때 가장 쉽게 저지르는 오류는 기능 대조표를 사상사처럼 다루는 것이다. 왼쪽에 "skill이 있다"고 쓰고 오른쪽에도 "skill이 있다"고 쓴다. 왼쪽에 "sandbox가 있다"고 쓰고 오른쪽에도 "sandbox가 있다"고 쓴다. 왼쪽에 "subagent를 실행할 수 있다"고 쓰고 오른쪽에도 같은 말을 쓴다. 이렇게 쓰면 편하지만 사실상 아무것도 설명하지 못한다. 기능표의 항목 이름이 같다고 system의 골격까지 같은 것은 아니다. 두 도시에 모두 다리가 있다고 해서 같은 강을 기준으로 설계되었다고 말할 수 없는 것과 같다.

이 책이 비교하려는 것은 이름이 아니라 골격이다.

Claude Code와 Codex는 모두 model이 몇 문장 더 잘 말하는 데 만족하지 않는 system이다. 두 system은 model을 terminal, filesystem, permissions, tool call, 팀 규범, 긴 session, recovery path처럼 더 까다로운 환경에 넣는다. 이 단계에 이르면 system의 성패를 실제로 결정하는 것은 흔히 model 자체가 아니라 그 바깥의 달갑지 않은 제약 장치다. 바로 Harness, 즉 model, tools, state, permissions, context를 묶어 불안정한 model의 행동을 제약하고 지속시키는 실행 구조다.

앞선 책에서는 Claude Code를 표본으로 삼아 Harness Engineering의 일반 원칙을 논의했다. 그때의 중심은 하나의 system을 해부하는 일이었다. 이제 다시 보면 한 단계가 더 필요하다. 똑같이 진지하지만 서로 다른 모습으로 성장한 다른 system과 나란히 놓는 일이다. 비교하고 나서야 자연스럽게 보였던 여러 설계가 실은 하나의 engineering 경로에 따른 선택이었음이 드러난다.

Codex가 비교할 가치가 있는 이유는 바로 Claude Code의 복제본이 아니기 때문이다. `core/src/lib.rs`를 훑어보면 system의 의도가 선명하게 보인다. thread, rollout, state bridge, instructions, skills, hooks, sandboxing, exec policy, tools를 module로 나눈다. control layer를 runtime의 직관 속에 감추지 않고, 조합하고 import하고 serialize하며 policy로 다룰 수 있는 명시적 기관으로 만드는 것이 목표다.

Claude Code는 다르다. main loop의 압력 속에서 빚어진 system에 더 가깝다. `src/query.ts`와 그 주변의 compact, tool orchestration, permission, interrupt, recovery를 보면 핵심의 많은 부분이 "이번 turn을 다음 turn으로 어떻게 넘길 것인가"라는 질문에서 나온다는 사실을 쉽게 알 수 있다. 다시 말해 Harness는 먼저 연속해서 돌아가야 하며, 규칙을 더 보기 좋게 나누는 일은 그다음이다.

두 system은 모두 model이 불안정하다는 사실을 인정한다. 이 점이 중요하다. 이 전제가 성립하면 낭만적인 설명은 뒤로 물러날 수밖에 없다. model을 처음부터 신뢰할 수 있는 executor로 보아서는 안 되고, 경계 없이 shell, file, network를 다루게 해서도 안 되며, 순간적인 영리함만으로 긴 session의 질서를 유지하리라 기대해서도 안 된다. 이 사실을 인정하는 system은 결국 prompt layering, state persistence, permission control, context governance, failure recovery, verification mechanism, local governance라는 기관을 갖추게 된다. 다만 그 기관의 위치는 서로 다를 수 있다.

이 책의 경계도 먼저 분명히 해 둘 필요가 있다. Claude Code나 Codex의 source code 사본을 제공하지 않으며, 구현 text를 길게 옮기지도 않는다. 이유는 복잡하지 않다. 저작권과 경계를 존중하기 위해서다. 합리적인 인용과 engineering 분석의 범위에서 file structure, module interface, 관찰 가능한 design intent를 바탕으로 비교 결론을 도출한다. 다시 말해 여기서는 system이 자신을 어떻게 설계하는지를 논의하며, 보호받는 구현을 다른 곳에 옮겨 놓지 않는다.

한 문장으로 전체 판단을 먼저 제시한다면 이렇게 말할 수 있다.

> Claude Code와 Codex의 공통점은 둘 다 tool call에 능숙하다는 데 있지 않다. 둘 다 model을 마음대로 움직여도 되는 부품으로 취급하지 않는다는 데 있다.

차이는 더 자세히 들여다볼 만하다.

Claude Code는 runtime discipline에서 출발하는 쪽에 가깝다. session이 어떻게 끊기는지, tool이 어떻게 이어지는지, compact가 어떻게 수습하는지, 사용자가 어떻게 끼어드는지, subagent가 실패하면 어떻게 정리하는지를 걱정한다. 현장에서 여러 사고를 수습해 본 사람 같은 현실감이 있다. 그래서 원래는 model의 "영리함"으로 풀 수 있다고 여겼던 문제를 control flow와 recovery flow에 미리 맡긴다.

Codex는 structured control layer에서 출발하는 쪽에 가깝다. instruction fragment, thread, approval policy, tool schema, hook event, exec policy를 최대한 명시한다. 강한 명명, 명확한 boundary, 구체적인 configuration을 갖춘 장치를 만드는 일을 꺼리지 않는다. 암묵적 합의를 믿지 않으며, 모호한 관례로 system 질서를 유지하기보다 type을 몇 개 더 정의하는 편을 택한다.

두 경로 모두 타당하다. 다만 타당한 지점이 서로 다르다.

따라서 이 책은 누가 이기고 지는지를 가르는 글이 아니다. engineering에서 가치 있는 비교는 보통 순위를 매기기보다 path dependency를 식별한다. model의 불확실성을 어떤 구조로 제약하는지에 따라 Harness의 모습이 정해진다. control을 어느 계층에 두는지에 따라 system도 그 계층을 중심으로 성장한다. agent를 만드는 팀은 흔히 "best practice가 있는가"라고 묻지만, 이는 조리 도구를 고르듯 묻는 질문에 가깝다. 더 나은 질문은 주된 불확실성이 어디에 있으며 질서를 어디에 둘 것인가다.

이어지는 여덟 장은 이 질문에서 시작한다.

@wquguru\
2026.04.01\
Claude Code source code 유출이 있었던 만우절

참고로 더 나은 독서 경험을 원한다면 [jeonsworld.github.io/harness-books/ko/book2-comparing/](https://jeonsworld.github.io/harness-books/ko/book2-comparing/)에서 온라인판을 읽을 수 있다.
