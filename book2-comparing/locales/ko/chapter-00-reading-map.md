# 독서 지도: 첫 번째 책과 이 비교서를 함께 이해하는 법

두 책을 모두 AI coding agent를 다룬다고만 보면, 둘을 중복 문서로 오해하기 쉽다. 두 책은 중복되지 않으며 역할이 명확히 나뉜다.

첫 번째 책은 하나의 시스템을 해부한다. Claude Code를 표본으로 삼아, 통제 가능한 agent가 왜 control plane(행동 규칙과 권한의 우선순위를 정하는 통제 계층), query loop(한 turn을 반복 실행하는 runtime heartbeat, 즉 실행 흐름을 이어 가는 핵심 박동), tool permissions, context governance(작업 맥락과 예산을 관리하는 체계), 복구 경로, multi-agent 검증, 팀 제도 같은 기관을 갖춰야 하는지 설명한다. 여기서 Harness는 model, tools, state, permissions, context를 묶어 agent의 행동을 제약하고 지속시키는 실행 구조다. 첫 번째 책이 답하려는 질문은 현실의 engineering 환경에서 계속 작동하는 Harness가 어떤 내부 골격을 갖춰야 하는가다.

이 비교서는 비교 해부에 가깝다. Claude Code와 Codex를 나란히 놓고, 두 시스템이 model의 불확실성을 어떻게 인정하며 질서를 서로 다른 계층에 어떻게 배치하는지 비교한다. 답하려는 질문은 같다. Harness를 만든다는 공통 목표에서 어떤 설계는 합의에 가깝고, 어떤 설계는 서로 다른 engineering 경로의 선택을 드러내는가?

여기에 한 가지 용도를 더할 수 있다. 앞선 판단으로 외부의 Harness를 살펴보면 흔한 오해도 더 쉽게 알아볼 수 있다. 많은 시스템이 겉으로는 memory, skills(재사용 가능한 workflow), compact(context 압축), multi-agent를 갖췄지만, context governance의 중심축은 여전히 많은 text를 먼저 prompt(model에 전달하는 instruction과 context 입력)에 넣고 한도를 넘으면 잘라 내거나 사후에 복구하는 방식이다. 이 경로는 정보가 더 풍부해 보이지만 실제로는 token을 더 쓰고 작업 의미를 흐리기 쉽다.

다시 말해, 두 책은 하나의 연구 계획을 이루는 앞뒤 두 단계로 볼 수 있다.

- 첫 번째 단계에서는 첫 번째 책을 통해 Harness Engineering의 일반 원칙을 추출한다.
- 두 번째 단계에서는 이 비교서를 통해 그 원칙이 두 시스템에 각각 어떻게 구현되는지 살펴본다.

## 먼저 읽을 책: Claude Code가 보여 주는 아홉 가지 구조적 판단

첫 번째 책의 중심 논지는 아홉 가지로 압축할 수 있다. Harness는 먼저 model이 engineering 환경을 망치지 못하게 제약한다. prompt는 control plane의 일부다. query loop는 한 turn을 반복 실행하는 agent의 runtime heartbeat다. tool은 approval, orchestration, interrupt semantics의 제약을 받는 실행 interface다. context는 많을수록 좋은 것이 아니며 memory / `CLAUDE.md` / compact는 본질적으로 예산 governance다. error는 main path에 속하고 recovery는 first-class로 설계해야 한다. multi-agent의 가치는 역할 분리와 독립 검증에 있다. 팀 도입은 규칙을 재사용 가능한 제도로 축적해야 한다. 마지막으로 이 판단들을 안정적인 Harness Engineering 원칙 목록으로 정리할 수 있다.

첫 번째 책만 읽으면 강한 인상 하나가 남는다. Claude Code의 system 성격은 runtime governance에 가깝다. session이 어떻게 계속 이어지는지, tool이 어떻게 사고를 피하는지, recovery가 어떻게 system을 무한 loop에 빠뜨리지 않는지, verification이 어떻게 형식적인 절차로 끝나지 않는지를 먼저 살핀다.

## 이어서 읽을 비교서: 같은 문제를 Claude Code와 Codex는 어디서 시작하는가

이 비교서는 그 토대 위에서 비교 축을 여러 계층으로 명확히 나눈다.

### control plane

Claude Code는 동적인 prompt 조립에 가깝다. runtime의 prompt 구성, session state, context governance에 많은 질서를 담는다.

Codex는 명시적인 control layer에 가깝다. instruction fragment, approval policy(실행 허용 여부를 판정하는 policy), tool schema(tool 호출 계약), thread(지속되는 대화 단위), rollout(기록 가능한 실행 전개), hook(lifecycle event에 연결되는 자동 동작)을 가능한 한 module화하고 type화하며 조합 가능하게 만든다. instruction fragment는 출처와 경계가 표시된 instruction 단위다.

### 연속성

Claude Code는 연속성을 main loop에 담고 query loop의 heartbeat 규율을 강조한다.

Codex는 연속성을 thread, rollout, state bridge로 나눈다. thread는 지속되는 대화 단위, rollout은 기록 가능한 실행 전개이며, state bridge는 구조화된 state를 보유하고 복구하는 연결 계층이다.

### tool과 permissions

Claude Code는 runtime 제약에 무게를 둔다. tool call, 즉 도구 호출 시점의 approval, interrupt 처리, 위험한 동작이 바로 실행되지 않게 하는 방식을 중시한다.

Codex는 policy language와 tool contract에 무게를 둔다. schema, approval policy, sandbox(실행 범위를 격리하는 경계), exec policy를 명시적인 기관으로 둔다.

### local governance

Claude Code는 현장의 경험을 `CLAUDE.md`, memory, skills, workflow(순서, 검증, 복구가 정해진 실행 절차) 제약 같은 현장 기억으로 흡수하는 경향이 있다.

Codex는 instructions, skills, hooks, 명확한 tool boundary처럼 local rule을 구조화된 주입과 event system에 연결하는 경향이 있다.

### multi-agent와 검증

Claude Code는 multi-agent를 runtime 역할 분리로 보고, verification이 implementation 단계와 독립되어야 한다고 강조한다.

Codex는 명시적 delegation, persistent state, tool을 매개로 한 협업을 강조한다. 이를 통해 verification을 예의상 거치는 마지막 동작이 아니라 추적 가능한 system capability로 만든다.

## 함께 읽을 때 비로소 분명해지는 것

첫 번째 책과 이 비교서를 함께 읽으면 세 가지 결론이 더 온전해진다.

### 첫째, 비교의 중심은 주로 Harness에 있다

두 책은 같은 사실을 거듭 가리킨다. AI coding system의 핵심 과제는 먼저 model이 terminal, filesystem, permission boundary, 팀 제도 안에서 통제를 벗어나지 않게 하는 것이다. model capability의 향상도 이 전제 안에서 이해해야 한다.

### 둘째, Claude Code와 Codex의 주된 차이는 질서를 두는 위치다

Claude Code는 runtime incident의 경험 속에서 빚어진 system에 가깝고, 연속성, recovery, 현장 governance를 우선한다.

Codex는 명시적 구조 설계에서 빚어진 system에 가깝고, control layer의 명명, policy 표현, 명확한 boundary, 조합 가능성을 우선한다.

### 셋째, 뒤따르는 팀은 제품을 베끼지 말고 자신의 주된 불확실성을 찾아야 한다

긴 session이 쉽게 통제를 벗어나고 recovery path가 취약하며 verification을 자주 건너뛴다면, 첫 번째 책이 강조하는 runtime discipline부터 배워야 한다.

rule의 출처가 흩어져 있고 permission boundary가 흐리며 tool contract가 불안정하고 팀이 같은 행동을 재현하기 어렵다면, 이 비교서가 Codex에서 추출한 명시적 control layer부터 배워야 한다.

어떤 system이 많은 bootstrap text, identity 설정, skill catalog, workspace 설명을 prompt에 쌓는 데 주로 의존해 연속성을 유지한다면, context가 많아 보인다는 이유만으로 서둘러 높이 평가할 필요는 없다. 많은 경우 이는 context를 제대로 governance하는 또 다른 성숙한 경로라기보다, 아직 그 단계에 이르지 못한 과도기 상태에 가깝다.

## 권장 독서 순서

이 자료를 처음 접한다면 다음 순서로 읽기를 권한다.

1. 먼저 [서문](preface.md)을 읽고, 이 비교가 단순한 기능 나열이 아니라 질서를 어느 계층에 두는지 살핀다는 점을 확인한다.
2. 이어서 [제1장 Claude Code와 Codex를 함께 비교해야 하는 이유](chapter-01-why-this-comparison.md)를 읽고 문제의식을 세운다.
3. 그다음 제2장부터 제6장까지 control plane, 연속성, tool governance, local governance, multi-agent 검증이라는 다섯 비교 축을 따라 읽는다.
4. 전체 결론만 빠르게 보고 싶다면 [제7장 다른 길 끝에서 만나는가, 각자의 갈래로 나아가는가](chapter-07-convergence-and-divergence.md)로 바로 간다.
5. 직접 system을 만드는 것이 목표라면 마지막으로 [제8장 직접 만든다면: 누구에게서 무엇부터 배울 것인가](chapter-08-how-to-choose-or-build.md)를 읽는다. 이 장에는 context가 가득해 보이는 Harness가 왜 여전히 비싸고 무질서할 수 있는지를 설명하는 세 경로 비교 그림도 추가되어 있다.

## 한 문장 요약

첫 번째 책은 통제 가능한 agent가 왜 이런 구조를 가져야 하는지 설명한다.

이 비교서는 Harness를 진지하게 만드는 두 system이 왜 서로 다른 모습으로 성장하는지 설명한다.
