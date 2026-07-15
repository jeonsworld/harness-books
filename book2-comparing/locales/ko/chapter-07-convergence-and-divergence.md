# 제7장 다른 길 끝에서 만나는가, 각자의 갈래로 나아가는가

## 7.1 먼저 같은 목적지에 이르는 부분

결론부터 짧게 말하면, 두 system은 실제로 서로 다른 길 끝에서 만난다.

이유는 간단하다. Claude Code와 Codex 모두 model에게 곧바로 실행을 맡겨도 된다고 보지 않는다. 두 system은 다음 현실을 인정한다.

- prompt가 모든 것을 통제하지는 못한다
- tool에는 제약이 필요하다
- 긴 session에는 state governance가 반드시 필요하다
- local rule은 system 안으로 들어와야 한다
- multi-agent에는 역할 분담과 verification이 필요하다

다시 말해 두 system은 "model만 더 강해지면 system 문제가 저절로 사라진다"고 믿는 순진한 단계를 이미 넘어섰다. 여기까지 온 system은 더 이상 agent를 tool 몇 개가 붙은 chatbot 정도로 여기지 않는다.

따라서 큰 방향에서 보면 두 system은 같은 목적지에 도착한다. `Harness`가 진짜 control layer이고, model은 그 통제 아래에서 가장 불안정하지만 가장 생산적인 부품이라는 목적지다.

## 7.2 이제 서로 갈라지는 부분

그렇다고 두 system의 본질이 같다고 말하면 지나치게 거친 판단이다.

Claude Code의 중심축은 대략 이렇다.

- query loop에서 출발한다
- runtime에서 연속성을 처리한다
- compact, tool orchestration, interrupt, recovery로 질서를 유지한다
- skill, hook, verification으로 현장 규칙과 팀의 제도를 연결한다

Codex의 중심축은 다음에 더 가깝다.

- module 경계와 control layer를 명시하는 데서 출발한다
- instruction을 fragment로 만든다
- tool을 schema로 만든다
- 실행 경계를 policy로 만든다
- session을 thread / rollout / state로 만든다
- local rule과 hook을 구조화된 asset과 event system으로 만든다

전자는 실전 운용 경험 속에서 다듬어진 system처럼 보인다.

후자는 제도 설계에서 출발해 다듬어진 system처럼 보인다.

갈래가 나뉘는 지점이 바로 여기다. 목적지가 아니라 골격이 다르다.

## 7.3 더 거칠지만 정확한 이름을 붙인다면

두 system을 서로 다른 Harness 체제라고 불러도 좋을 듯하다.

Claude Code는 runtime 공화정에 더 가깝다. 많은 권한이 main loop와 현장 조율에 집중되고, 현실과 끊임없이 협상하며 질서를 유지한다. 제도를 무시하는 것은 아니다. 다만 제도가 주로 살아 있는 session 현장을 지원한다.

Codex는 입헌적 control plane에 더 가깝다. 많은 권한을 먼저 type, fragment, policy, thread, event system에 써 넣는다. 물론 runtime에서도 판단하지만, 그 판단은 더 명확한 framework 안에서 이루어진다.

다소 과장된 비유지만 중요한 사실 하나를 선명하게 보여 준다. Harness는 단순한 기술 부품의 집합이 아니다. 권한을 배분하는 방식이기도 하다. 누가 경계를 정의하고, 누가 state를 해석하며, 최종 실행 해석권을 누가 갖는지는 결국 architecture에 드러난다.

## 7.4 뒤따르는 builder가 배울 점

팀에서 자체 coding agent를 만들려 한다면, 이 비교의 진짜 가치는 어느 편을 고르게 하는 데 있지 않다. 두 종류의 실수를 줄이는 데 있다.

첫 번째 실수는 feature 목록만 배우면 충분하다고 생각하는 것이다. 충분하지 않다. 먼저 팀의 주된 모순이 무엇인지 결정해야 한다. 긴 session이 자꾸 통제를 벗어나는 것이 문제인가, 아니면 rule의 출처가 지나치게 흩어지고 permission 경계가 불분명한 것이 문제인가? 서로 다른 모순은 서로 다른 형태의 Harness로 팀을 이끈다.

두 번째 실수는 실제 trade-off 없이 두 system의 마음에 드는 feature를 이어 붙이는 것이다. engineering에서 가장 위험한 것은 trade-off 자체보다 아무런 선택도 하지 않는 태도일 때가 많다. 완전히 동적인 runtime 유연성과 철저히 명시적인 구조화된 control plane을 동시에 원하면, 대개 어느 쪽도 제대로 갖추지 못한다.

더 합리적인 접근은 다음과 같다.

- 현장에서 통제력을 잃는 것이 더 두렵다면 runtime heartbeat, 즉 system이 계속 올바르게 돌도록 지탱하는 실행 박동부터 단단히 만든다
- 제도가 흐려지는 것이 더 두렵다면 instruction, tool, policy, state부터 명시한다
- 주된 모순이 안정된 다음 반대편을 점진적으로 보완한다

여기에 한 가지 경고를 더할 수 있다. 실제로는 runtime 규율도 제대로 다지지 않고 control layer도 충분히 명시하지 않은 후발 system이 많다. 대신 더 쉽게 시작할 수 있지만 더 쉽게 통제를 잃는 세 번째 길을 택한다. bootstrap file, 역할 설정, skill 설명, workspace text를 prompt에 계속 쌓으면서, 골격의 빈틈을 "정보를 더 많이 주는 것"으로 메우려 한다. 이런 system은 단기적으로는 작동하는 듯하지만, 장기적으로 두 문제가 함께 드러나기 쉽다. token은 빠르게 소모되는데 작업 의미는 여전히 안정되지 않는다.

## 7.5 최종 판단

이제 책 제목의 질문에 정식으로 답할 수 있다.

두 system은 서로 다른 길 끝에서 만난다.

동시에 각자의 갈래로 나아간다.

"만난다"는 말은 두 system이 같은 현실을 받아들였다는 뜻이다. model은 신뢰하기 어렵고, 질서는 Harness에서 나온다.

"갈라진다"는 말은 그 현실을 구현하는 정치경제학이 다르다는 뜻이다. Claude Code는 runtime 규율을 더 신뢰하고, Codex는 명시적인 control layer를 더 신뢰한다.

context를 유지하기 위해 주로 prompt stacking에 의존하는 system은 아직 정착하지 못한 중간 지대에 가깝다. prompt stacking은 text를 prompt에 먼저 쌓는 방식이다. 이런 system도 model이 잊고 흔들린다는 사실을 깨달았기에 memory, skill, compact를 추가한다. 그러나 context governance의 중심 논리가 여전히 "먼저 주입하고, 나중에 수습한다"라면, 질서를 어느 계층에 둘 것인지 아직 분명히 결정하지 못한 것이다.

어느 길이 본래 더 고상한 것은 아니다. 진짜 질문은 이것이다. system의 불확실성을 어느 계층의 감옥에 가둘 것인가?

그 감옥의 위치가 system이 앞으로 어떤 모습으로 진화할지를 결정한다.
