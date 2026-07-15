# 제8장 팀 도입: 영리한 tool을 지속 가능한 workflow로 바꾸기

## 8.1 개인에게 편하다고 팀이 안정적으로 재사용할 수 있는 것은 아니다

많은 AI coding tool은 개인이 쓸 때 매우 영리해 보인다. 숙련된 사용자는 언제 context를 보충해야 하는지, 언제 엉뚱하게 움직이지 않도록 지켜봐야 하는지, 언제 “이 directory는 건드리지 마라”라는 한 문장으로 위험을 막을 수 있는지 안다. 그래서 팀은 쉽게 착각한다. 숙련자가 이미 잘 사용하고 있으니 조직에 확산하는 일은 경험 문서를 몇 편 더 쓰면 된다고 생각한다.

문제는 개인 기법이 효과적인 바로 그 이유가 개인의 지속적인 감시, 배경지식, 상황 판단에 의존하기 때문이라는 점이다. 팀이 tool을 받아들이면 조건이 달라진다. 모든 사람이 어떤 command가 위험한지, 어떤 memory가 stale한지, 어떤 skill이 subagent를 fork하는지, 어떤 단계에서 반드시 ask해야 하는지, 무엇이 단지 “문제없어 보이는지”를 안다고 가정할 수 없다.

따라서 팀 도입이 실제로 해결해야 할 문제는 숙련자의 머릿속에서 유지하던 질서를 대부분의 사람이 반복해서 실행할 수 있는 workflow로 압축하는 것이다.

Claude Code source code를 참고할 가치가 있는 이유는 숙련자의 경험을 여러 곳에서 명시적인 구조로 바꿨기 때문이다. instruction을 계층별로 불러오고, permission을 판단하며, subagent를 격리하고, lifecycle에 hook을 연결할 지점을 제공한다. 이런 구현 세부 사항은 coding agent를 도입하는 일이 더 영리한 자동 완성 tool 하나를 들이는 동시에 “누가 어떤 boundary 안에서 무슨 일을 하는가”를 다시 배치하는 일임을 알려 준다.

## 8.2 팀의 첫 단계는 최소 boundary를 명확하게 정하는 것이다

이 장을 가장 쉽게 오해하는 방식은 팀 도입을 처음부터 “대규모 제도화 project”로 생각하는 것이다. 실제로 대부분의 팀은 hook, audit chain, 복잡한 skill directory부터 시작하지 않는다. 더 흔한 출발점은 다음 네 가지다.

- agent가 직접 참여해도 되는 task는 무엇인가
- 어떤 변경은 반드시 human review를 거쳐야 하는가
- 변경 뒤에 최소한 어떤 verification을 실행해야 하는가
- 어떤 resource는 어떤 경우에도 건드리면 안 되는가

이 네 가지는 소박해 보이지만 거창한 구호보다 중요하다. 팀 도입 초기에는 우선 통제 가능한 최소 boundary를 명확히 그어야 한다.

이 boundary를 잘못 그으면 이후의 모든 automation이 왜곡된다.

- 허용 범위를 정하지 않으면 agent로 자동화하면 안 되는 일까지 맡기게 된다.
- review 책임을 정하지 않으면 문제가 생겼을 때 최종 gate의 책임자가 누구인지 알 수 없다.
- verification 기준을 정하지 않으면 시스템은 가장 낮은 기준에 맞추는 법부터 배운다.
- 금지 영역을 정하지 않으면 효율 향상은 결국 blast radius를 넓힐 뿐이다.

따라서 현실적인 팀 도입 순서는 대체로 다음과 같다.

1. 허용할 수 있는 사용 범위를 먼저 명확히 한다.
2. review와 verification 기준을 명확히 한다.
3. 그런 다음 반복되는 workflow를 어떻게 재사용할지 검토한다.

많은 팀이 실패하는 이유는 agent의 역량이 부족해서가 아니라 시작할 때 이 단계를 건너뛰었기 때문이다.

### 팀 단계별 도입 checklist (builder checklist)

```
- [ ] 1주 차: 계층형 CLAUDE.md 적용, team / personal / project 세 계층을 검증 가능
- [ ] 1주 차: 공통 verification 정의(lint / type / test command를 CLAUDE.md에 기록)
- [ ] 1주 차: 금지 영역을 repository 수준 hard constraint로 기록(금지 directory, 위험한 command)
- [ ] 2주 차: 결과에 따라 allow / deny / ask 분류, Bash는 별도 rule 적용
- [ ] 2주 차: 첫 skill을 3개 이하로 배포, 각각 precondition / postcondition / 검증 가능한 artifact 보유
- [ ] 2주 차: “알려진 문제가 있지만 완료”로 인정할 조건 정의
- [ ] 3주 차: stop / post-tool-use hook 적용, transcript + task output 기록
- [ ] 3주 차: stale memory 월간 maintenance workflow 적용
- [ ] 3주 차: baseline 회고(Git diff / PR / CI)에 빈틈이 없을 때만 advanced audit 검토
gate: 신규 사용자가 숙련자의 입회 없이 처음 사용할 수 있으면 제도가 성숙한 것이다.
```

## 8.3 `CLAUDE.md`의 가치는 안정적이고 계층화되어 있으며 논쟁이 적다는 데 있다

앞에서 `claudemd.ts`의 계층형 loading을 설명했다. 팀 도입 단계에서도 중요한 구조지만 의미를 조금 더 절제해서 이해해야 한다.

팀 수준의 `CLAUDE.md`에는 안정적인 규칙을 담는 편이 좋다. 모든 process 세부 사항을 쌓을 필요는 없다. 예를 들면 다음과 같다.

- codebase 수준의 hard constraint, 예: 특정 directory 쓰기 금지, 위험한 command 금지
- 공통 verification 기준, 예: 변경 뒤 최소한 실행해야 할 check
- 협업 규율, 예: 사용자가 요청하지 않은 변경을 덮어쓰지 않기, dirty worktree를 임의로 reset하지 않기
- output 형식, 예: review에서 summary보다 finding을 먼저 보고하기

자주 바뀌는 임시 process, 일부 task에서만 쓰는 절차, command나 skill, script로 만들어야 하는 단계는 대체로 넣지 않는 편이 좋다. `CLAUDE.md`가 백과사전이 되는 순간 안정성과 신뢰성을 모두 잃는다. 팀원은 무엇이 현재 규칙이고 무엇이 반년 전 흔적인지 구분하지 못하며, 시스템은 오래된 규칙을 현행 규정처럼 따르는 법을 배운다.

따라서 팀 `CLAUDE.md`의 이상적인 모습은 정보가 많은 상태가 아니라 안정적이고 거의 논쟁할 필요가 없는 상태다. 게시판이 아니라 기반에 가깝다.

## 8.4 재사용에서는 skill 수보다 verification 정의가 먼저다

AI coding agent 도입이 실패하는 가장 흔한 이유는 prompt나 model, skill 수가 아니라 팀에 “완료”의 공통 정의가 없다는 데 있다.

누군가는 실행만 되면 충분하다고 생각하고, 누군가는 test를 절반만 해도 된다고 생각하며, 누군가는 model의 설명이 그럴듯하면 충분하다고 생각한다. 이런 환경에서는 아무리 영리한 시스템도 가장 낮은 기준에 맞추는 법을 배울 뿐이다.

Claude Code source code에서 반복해서 나타나는 경향은 verification을 “겸사겸사 확인하는 일”이 아니라 독립된 동작으로 끌어올리는 것이다. 앞에서 coordinator mode가 verification을 별도 단계로 분리하는 모습을 봤다. `verify` 관련 constraint도 file 존재만 확인하는 데 그치지 않고 변경이 실제로 작동함을 증명하라고 강조한다.

팀에서는 이 원칙이 특히 중요하다. skill은 process를 복제할 수 있지만 verification 정의만이 품질을 복제할 수 있기 때문이다.

현실적인 팀이라면 먼저 다음 세 가지를 명확히 하는 편이 좋다.

- 어떤 task에 독립 verification이 필요한가
- verification에 최소한 어떤 동작이 포함되어야 하는가. 예: test, 실행, log 확인, human acceptance
- verification에 실패한 task를 “알려진 문제가 있지만 완료”로 표시할 수 있는가

이 세 가지가 불명확하면 이후의 모든 automation은 모호함을 더 빠르게 만들 뿐이다. 반대로 세 가지를 먼저 통일하면 초기에 skill이 적어도 품질의 최저선을 안정적으로 지킬 수 있다.

따라서 도입 우선순위는 대체로 다음 순서가 옳다.

- verification 정의를 먼저 통일한다.
- 반복되는 workflow를 skill이나 command로 만든다.
- 마지막으로 더 복잡한 automation orchestration을 검토한다.

## 8.5 skill은 workflow module로 이해하는 편이 낫다

팀이 처음 skill을 만들 때 가장 쉽게 빠지는 두 가지 오해가 있다. “조금 긴 prompt template”으로 보거나, 반대로 “조직 제도의 일부”로 지나치게 신성시한다. 둘 다 정확하지 않다.

구현을 보면 `SkillTool`은 prompt 저장소가 아니다. intent가 skill과 일치하면 반드시 호출해야 하고, 이미 불러온 skill을 반복해서 불러오면 안 되며, 필요하면 별도의 context boundary와 tool set을 가진 forked subagent에서 실행된다. 따라서 skill은 적어도 실행 semantics를 지닌 workflow module이다. 다만 팀 도입에서는 “반복되는 task를 어떻게 안정적으로 재사용할 것인가”부터 해결하는 편이 여전히 안전하다.

팀이 skill을 만들 때 먼저 답해야 할 질문은 네 가지다. 어떤 종류의 task를 위한 skill인가. 기본적으로 어떤 tool을 사용할 수 있는가. 직접 실행하는가, subagent를 fork하는가. 실행 뒤 어떤 검증 가능한 결과를 남기는가. 이 네 질문에 답하지 못하면 skill은 이름은 좋고 내용은 길지만 실제로 무엇을 했는지 아무도 설명하지 못하는 “반자동 구호”로 퇴화한다.

## 8.6 approval의 핵심은 risk를 계층화하는 것이다

Claude Code는 permission 판단부터 local allow rule 주입까지 한 가지를 계속 강조한다. 할 수 있다는 사실이 허용받았다는 뜻은 아니다.

개인이 쓸 때는 상황에 따라 스스로 권한을 내주므로 이 차이를 과소평가하기 쉽다. 팀은 다르다. agent가 file을 쓰고, Git state를 바꾸고, network를 호출하고, 외부 시스템에 접근하기 시작하면 모든 동작이 단순한 기술 행동을 넘어 책임 boundary를 움직인다.

그러나 많은 팀은 반대 방향의 실수도 한다. 처음부터 매우 복잡한 approval 체계를 설계해 도입 비용이 지나치게 커지고 결국 아무도 따르지 않는다.

현실적인 방법은 tool 이름으로 한 번에 나누지 않고 risk에 따라 계층화하는 것이다. 예를 들면 다음과 같다.

- file 읽기, directory 나열, 순수 분석은 대체로 risk가 낮다.
- workspace와 config 변경, write operation은 risk가 훨씬 높다.
- Git push, 외부 network, 민감한 environment 접근은 한 단계 더 높은 risk다.

이런 분류는 “이 tool은 모두 허용하고 저 tool은 모두 금지한다”보다 결과 자체에 가깝다. 팀이 실제로 통제해야 하는 것은 button 이름이 아니라 비가역성과 environment sensitivity다.

따라서 팀 도입에서 approval의 가치는 risk boundary를 명확하게 말하는 데 있다. boundary가 분명해야 automation이 잘못된 지점에서 피해를 증폭하지 않는다.

### approval rule template

```
// template: approval rule  (useCanUseTool의 세 가지 decision 참고)
rule {
    name:           <짧은 이름>
    match:          { tool, args_pattern, cwd_scope }
    risk_tier:      read | write | irreversible      // tool 이름이 아니라 결과에 따라 구분한다
    decision:       allow | deny | ask
    ask_to:         coordinator | reviewer | operator
    ttl:            session | turn | persistent
    audit:          transcript + PR comment + CI log
}
assert every irreversible action ⇒ decision ∈ {deny, ask}    # 비가역적 동작에는 gate가 필요하다
assert Bash compound commands > subcommand_cap ⇒ deny        # 복합 command를 허용하지 않는다
assert ask never auto-escalates to allow                     # 세 가지 decision을 축소하지 않는다
```

## 8.7 hook은 고급 기능이며 대체로 첫 단계에 둘 필요가 없다

`hooksConfigManager.ts`는 `SessionStart`, `SessionEnd`, `SubagentStart`, `SubagentStop`, `PreCompact`, `PostCompact`, `FileChanged`, `DirectoryChange` 같은 lifecycle event를 많이 제공한다. 함께 살펴보면 hook의 진짜 가치를 알 수 있다. 제도가 올바른 시점에 작동할 기회를 준다.

예를 들면 다음과 같다.

- instruction file을 불러올 때 조직 수준 context를 보충한다.
- subagent가 끝나기 전에 verification을 한 번 더 실행한다.
- compact 전후의 summary를 기록한다.
- session이 끝날 때 archive하거나 cleanup한다.

모두 유용하다. 그러나 더 중요한 판단은 유용하다고 우선 도입해야 하는 것은 아니라는 점이다.

대부분의 일반 개발팀은 repository 수준 instruction file, code review rule, CI와 test 기준, 소수의 반복 command나 skill에서 시작한다. 사용 규모, risk 수준, compliance 요구가 더 커져야 hook의 가치가 분명해진다. 그전에는 관리되지 않는 script, 불분명한 trigger 시점, 수작업보다 더 비싼 debugging처럼 팀이 감당할 준비가 되지 않은 복잡성을 만들 수 있다.

따라서 더 성숙한 판단은 hook이 특정 시점의 동작을 연결하는 고급 automation interface이며, 기본 governance가 안정된 뒤에 도입하는 편이 좋다는 것이다.

## 8.8 replay 가능한 실행 흔적은 중요하지만 baseline과 advanced layer를 구분해야 한다

“observability와 audit”은 이 장에서 가장 쉽게 과장되는 부분이다. 문제가 생긴 뒤 팀은 당연히 왜 일어났고, 어느 단계에서 벗어났으며, 누가 승인했는지 설명할 수 있어야 한다. Claude Code의 log, telemetry, task output, transcript, hook event, agent notification을 합치면 더 강한 replay 능력을 만들 수 있다.

그러나 현실에서는 두 계층을 구분해야 한다. baseline layer에는 Git diff와 commit, PR comment, CI와 test log, issue와 acceptance 결과가 있다. 대부분의 팀이 이미 갖고 있고 일상적인 회고에는 충분하다. advanced layer에는 transcript path, tool call record, hook event, compact 전후 summary, subagent usage와 state transition이 있다. 먼저 baseline layer에 빈틈이 없는지 확인하는 것이 중요하다. verification과 review 기준도 통일하지 않은 팀이 full-chain audit부터 추구하면 governance는 비용이 큰 전시물이 된다.

따라서 baseline replay는 팀의 agent 도입에 필수지만 advanced audit trail은 risk가 높고, 규모가 크며, 강한 compliance가 필요한 팀을 위한 강화 기능이다. 두 계층을 구분해야 일부 platform team의 요구를 모든 팀의 출발점으로 잘못 적지 않는다.

## 8.9 source code에서 끌어낼 수 있는 여덟 번째 원칙

이 장의 마지막 문장은 다음과 같이 정리하는 편이 더 정확하다.

> 팀 도입의 핵심은 허용할 수 있는 boundary, verification 기준, 반복되는 workflow를 먼저 안정적으로 고정하는 것이다.

Claude Code source code에서 다른 환경으로 옮길 수 있는 교훈은 다음과 같다.

- instruction은 계층화하고 안정적인 규칙과 임시 process를 섞지 않는다.
- skill은 반복되는 workflow를 만드는 데 적합하지만 적용 boundary, tool 범위, output을 명확히 해야 한다.
- approval은 tool 이름으로 거칠게 나누지 말고 risk와 environment에 따라 계층화한다.
- hook은 강력하지만 고급 기능이므로 기본 governance가 안정된 뒤에 도입한다.
- replay 가능한 흔적은 계층별로 만들고 baseline을 먼저 명확히 한 뒤 advanced audit가 필요한지 결정한다.

팀이 실행할 원칙으로 바꾸면 다음과 같다. 대규모 도입 전에 허용할 사용 범위를 먼저 정한다. skill을 늘리기 전에 verification 정의를 통일한다. hook과 복잡한 orchestration을 도입하기 전에 review, CI, 최소한의 instruction file로 품질의 최저선을 안정시킨다. 모든 automation은 무엇을 했는지 설명할 수 있어야 하지만 처음부터 무거운 full-chain audit를 요구할 필요는 없다. 목표는 제도를 최대한 많이 쌓는 것이 아니라 boundary를 더 명확히 하고 시스템을 더 지속 가능하게 만드는 것이다.

다음 장은 책 전체를 마무리한다. 앞 장들의 논의는 한 가지 판단으로 계속 모였다. model은 가장 불안정한 component다. 따라서 실제로 설계해야 하는 것은 model이 신뢰할 수 없다는 전제에서도 주변 시스템이 지속 가능하고, 검증 가능하며, 바로잡을 수 있는 행동을 하게 만드는 방법이다.
