# 제5장 skill, hook, local rule: system은 현장 규칙을 어떻게 지키는가

![local governance 비교 그림](diagrams/diag-04-local-governance-comparison-ko.png)

## 5.1 실제로 도입되는 agent는 반드시 현장에 맞춰진다

범용 coding agent가 팀의 실제 작업을 시작하면 모두 같은 문제를 만난다. 회사에는 회사의 규칙이 있고 repository에는 repository의 규칙이 있으며 directory에는 directory의 규칙이 있고 사람에게는 저마다의 습관이 있다. system이 이런 local institution을 흡수하지 못하면 demo 환경에 머물 수밖에 없다. Claude Code와 Codex는 모두 답을 내놓지만 방향은 다르다.

## 5.2 Claude Code: local institution을 현장 기억으로 만든다

현장에 맞추는 capability는 `CLAUDE.md`, skill, hook, session memory에 담긴다. 이들을 함께 보면 현장 경험을 축적하는 방식에 가깝다. `CLAUDE.md`는 repository, directory, 팀에서 통하는 상식을 설명하고, skill은 반복 가능한 workflow를 묶으며, hook은 lifecycle event에 자동 동작을 연결하고, session memory는 현재 작업을 매 turn 처음부터 다시 시작하지 않게 한다. 여기서 workflow는 순서, verification, recovery가 정해진 실행 절차다. 공통점은 task 현장과 가깝다는 데 있다. 영구적인 제도를 먼저 정의하기보다 rule을 현재 session과 execution에 넣는다. 현장마다 수첩에 local rule을 적는 engineer와 같다. 여러 project, directory, constraint가 공존할 때 매우 실용적이지만 별도로 정리하지 않으면 knowledge가 "현장 patch" 형태로 계속 늘기 쉽다.

## 5.3 Codex: local institution을 structured injection과 event system으로 만든다

Codex에도 skill, local rule, hook이 있지만 더 제도적이다. skill을 보자. `skills/src/lib.rs`는 system skill을 `CODEX_HOME/skills/.system`에 설치하고 fingerprint를 만든다. skill은 임시로 읽는 text가 아니라 설치하고 관리하며 version을 추적할 수 있는 asset이다. `install_system_skills()`는 fingerprint를 비교해 marker가 일치하지 않을 때만 다시 쓴다. `AGENTS.md`는 단순히 "local 설명을 읽는 file"이 아니며 scope와 hierarchy에 관한 논의를 동반한다. local rule에는 content뿐 아니라 위치 관계도 있다. hook도 마찬가지다. `hooks/src/engine/mod.rs`는 event를 `session_start`, `pre_tool_use`, `post_tool_use`, `user_prompt_submit`, `stop`으로 나누고, 각 handler에 `event_name`, matcher, timeout, status message, source path, display order를 둔다. 명시적인 lifecycle event system에 가깝다. engine은 `preview_*` / `run_*` 경로도 나눈다. 먼저 실행 대상을 preview하고 나서 실제로 실행한다. Windows에서는 capability가 불완전하다는 이유로 `codex_hooks`를 명시적으로 비활성화하고 warning을 반환한다. hook을 사용할 수 있는지, 사용할 수 없다면 이유가 무엇인지까지 설명하려 한다.

## 5.4 Claude Code는 경험을 흡수하고 Codex는 제도를 장착한다

Claude Code의 local governance, 즉 repository와 workspace에 적용하는 현장 규칙 체계는 현장 경험을 main loop 주변으로 계속 흡수한다. agent가 현재 context에서 "이곳에서는 어떻게 일하는가"를 빠르게 배우게 하는 데 강하다. Codex는 local rule을 명시적인 control plane과 lifecycle mechanism에 장착한다. rule을 분류하고 정렬하며 설치하고 trigger하는 데 강하다. 팀에서 느껴지는 성격도 다르다. 앞쪽은 현장을 잘 알고 분위기를 읽는 숙련자와 같고, 뒤쪽은 제도 의식이 강해 먼저 rule을 게시한 뒤 작업을 조율하는 새 project manager와 같다.

### 골격: Codex hook lifecycle (skeleton)

```
// 골격: Codex hook engine  (source: hooks/src/engine/mod.rs)
events = [session_start, user_prompt_submit, pre_tool_use, post_tool_use, stop]
for ev in events:
    handlers = preview_handlers(ev, ctx)        // 먼저 일치하는 handler를 preview
    emit(preview_event { ev, handlers })
    for h in handlers sorted by display_order:
        if match(h.matcher, ctx) and not timed_out(h.timeout):
            run_handler(h)                      // 실제 trigger
        else:
            log_skip(h, reason)
on platform == windows: disable(codex_hooks); warn("incomplete support")
```

### 불변 조건: hook event 순서

```
assert session_start fires once per thread before any tool_use
assert pre_tool_use fires immediately before execution; post_tool_use after
assert stop fires exactly once per thread termination path
assert preview_* path never executes handlers; only run_* does
assert each handler has {event_name, matcher, timeout, source_path, display_order}
assert display_order가 안정적임 ⇒ 같은 event의 여러 handler 순서를 replay할 수 있음
assert skill fingerprint 불일치 ⇒ 다시 설치; 일치 ⇒ 건너뜀  (skills/src/lib.rs)
```

## 5.5 조직의 재현 가능성에 미치는 영향

현장 경험 주입에 주로 의존하는 system은 새 repository에 더 빠르게 적응하고 복잡한 local context에서 더 효과적이다. 하지만 더 많은 팀으로 복제하려면 별도 정리가 필요하다. 그렇지 않으면 팀마다 서로 다른 `CLAUDE.md`를 쓰고 서로 다른 skill을 만들어 지역마다 다른 교재를 인쇄하는 모습이 된다. structured injection과 lifecycle 장착에 주로 의존하는 system은 조직 확장에 더 큰 잠재력이 있다. rule을 일관되게 배포하고 versioning하며 audit하기 쉽다. 대신 학습 비용이 높고 팀이 더 많은 명시적 제도를 먼저 받아들여야 한다. 고전적인 trade-off다. 현장에 가까울수록 유연하고 제도화할수록 재현하기 쉽다. 결과를 결정하는 것은 팀에 어떤 안정성이 필요한가다.

## 5.6 이 장의 결론

이 장은 다음과 같이 정리할 수 있다.

> Claude Code는 local governance를 현장 기억과 runtime injection으로 만드는 경향이 있고, Codex는 local governance를 structured asset과 lifecycle event system으로 만드는 경향이 있다.

이는 "둘 다 skills와 hooks를 지원한다"는 말을 반복하는 것이 아니다.

차이는 Claude Code가 "agent가 이곳에서 현장 사람처럼 일하게 하려면 어떻게 해야 하는가"를 묻고, Codex가 "local rule을 관리 가능한 제도 framework에 넣으려면 어떻게 해야 하는가"를 묻는 데 있다.

다음 장에서는 두 system이 더 높은 risk를 어떻게 분담하는지 살펴본다. multi-agent, verification, persistent state, recovery가 대상이다. 여러 agent가 일하기 시작하면 rule만으로는 부족하며 책임도 나눠야 한다.
