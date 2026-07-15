import json
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from _loader import load_module

validation = load_module("validate_locales")


class LocaleValidationTest(TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.book_dir = Path(self.temp_dir.name) / "book"
        self.locale_dir = self.book_dir / "locales" / "ko"
        self._write(
            self.book_dir / "SUMMARY.md",
            "# Summary\n\n* [Intro](index.md)\n* [Chapter](chapter.md)\n",
        )
        self._write(self.book_dir / "index.md", "# Intro\n")
        self._write(self.book_dir / "chapter.md", "# Chapter\n")
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [본문](chapter.md)\n",
        )
        self._write(
            self.locale_dir / "index.md",
            "# 들어가며\n\n![도해](diagrams/diag-ko.png)\n\n[다음](chapter.md)\n",
        )
        self._write(self.locale_dir / "chapter.md", "# 제1장 본문\n")
        self._write(self.book_dir / "diagrams" / "diag-ko.png", "png")
        self._write_json(self.book_dir / "book.json", "exported/book.pdf")
        self._write_json(self.locale_dir / "book.json", "exported/book-ko.pdf")

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def _write(path: Path, text: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def _write_json(self, path: Path, pdf_path: str, *, readme_path: str | None = None):
        metadata = {
            "title": "Book",
            "language": "ko" if "locales" in path.parts else "zh-Hans",
            "outputs": {
                "print_html": pdf_path.replace(".pdf", "-print.html"),
                "pdf": pdf_path,
            },
        }
        if readme_path is not None:
            metadata["readme_path"] = readme_path
        self._write(
            path,
            json.dumps(metadata),
        )

    def test_matching_summary_and_assets_pass(self):
        self.assertEqual(validation.validate_book_locale(self.book_dir, "ko"), [])

    def test_missing_summary_target_is_reported(self):
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [누락](missing.md)\n",
        )
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(
            any(
                "missing.md" in error
                and "locale Markdown file이 존재하지 않음" in error
                for error in errors
            )
        )

    def test_duplicate_summary_target_is_reported(self):
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [중복](index.md)\n",
        )
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("중복" in error for error in errors))

    def test_source_and_locale_order_mismatch_is_reported(self):
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [본문](chapter.md)\n* [들어가며](index.md)\n",
        )
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("순서" in error for error in errors))

    def test_summary_duplicate_uses_semantically_normalized_target(self):
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [중복](./index.md)\n",
        )

        errors = validation.validate_book_locale(self.book_dir, "ko")

        self.assertTrue(
            any(
                "중복 SUMMARY target 'index.md'" in error
                for error in errors
            )
        )

    def test_summary_parity_accepts_lexical_path_aliases(self):
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n"
            "* [들어가며](./index.md)\n"
            "* [본문](sections/../chapter.md)\n",
        )

        self.assertEqual(validation.validate_book_locale(self.book_dir, "ko"), [])

    def test_missing_local_link_is_reported(self):
        self._write(self.locale_dir / "index.md", "# 들어가며\n\n[깨짐](missing.md)\n")
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("missing.md" in error for error in errors))

    def test_missing_image_is_reported(self):
        (self.book_dir / "diagrams" / "diag-ko.png").unlink()
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("diag-ko.png" in error for error in errors))

    def test_output_outside_exported_is_reported(self):
        self._write_json(self.locale_dir / "book.json", "outside/book-ko.pdf")
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("exported/" in error for error in errors))

    def test_duplicate_output_paths_across_locales_are_reported(self):
        self._write_json(self.locale_dir / "book.json", "exported/book.pdf")
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("중복 output" in error for error in errors))

    def test_missing_locale_metadata_is_reported(self):
        (self.locale_dir / "book.json").unlink()
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("locales/ko/book.json" in error for error in errors))

    def test_markdown_link_is_resolved_relative_to_current_chapter(self):
        self._write(
            self.book_dir / "SUMMARY.md",
            "# Summary\n\n* [Intro](index.md)\n* [Chapter](chapters/chapter.md)\n",
        )
        self._write(self.book_dir / "chapters" / "chapter.md", "# Chapter\n")
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [본문](chapters/chapter.md)\n",
        )
        self._write(
            self.locale_dir / "chapters" / "chapter.md",
            "# 제1장 본문\n\n[돌아가기](../index.md#top)\n",
        )
        self.assertEqual(validation.validate_book_locale(self.book_dir, "ko"), [])

    def test_nested_shared_paths_use_source_relative_normalization(self):
        self._write(
            self.book_dir / "SUMMARY.md",
            "# Summary\n\n* [Intro](index.md)\n* [Chapter](chapters/chapter.md)\n",
        )
        self._write(self.book_dir / "chapters" / "chapter.md", "# Chapter\n")
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [본문](chapters/chapter.md)\n",
        )
        self._write(
            self.locale_dir / "chapters" / "chapter.md",
            "# 제1장 본문\n\n"
            "![도해](../diagrams/diag-ko.png)\n"
            "![표지](../assets/cover.svg)\n",
        )
        self._write(self.book_dir / "assets" / "cover.svg", "svg")

        self.assertEqual(validation.validate_book_locale(self.book_dir, "ko"), [])

    def test_nested_raw_shared_prefix_stays_chapter_relative(self):
        self._write(
            self.book_dir / "SUMMARY.md",
            "# Summary\n\n* [Intro](index.md)\n* [Chapter](chapters/chapter.md)\n",
        )
        self._write(self.book_dir / "chapters" / "chapter.md", "# Chapter\n")
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [본문](chapters/chapter.md)\n",
        )
        self._write(
            self.locale_dir / "chapters" / "chapter.md",
            "# 제1장 본문\n\n![잘못된 도해](diagrams/diag-ko.png)\n",
        )

        errors = validation.validate_book_locale(self.book_dir, "ko")

        self.assertTrue(any("diagrams/diag-ko.png" in error for error in errors))

    def test_nested_link_traversal_and_absolute_paths_are_rejected(self):
        self._write(
            self.book_dir / "SUMMARY.md",
            "# Summary\n\n* [Intro](index.md)\n* [Chapter](chapters/chapter.md)\n",
        )
        self._write(self.book_dir / "chapters" / "chapter.md", "# Chapter\n")
        self._write(
            self.locale_dir / "SUMMARY.md",
            "# 목차\n\n* [들어가며](index.md)\n* [본문](chapters/chapter.md)\n",
        )
        self._write(
            self.locale_dir / "chapters" / "chapter.md",
            "# 제1장 본문\n\n"
            "![탐색](../../outside.png)\n"
            "![절대](/diagrams/diag-ko.png)\n",
        )

        errors = validation.validate_book_locale(self.book_dir, "ko")

        self.assertTrue(any("../../outside.png" in error for error in errors))
        self.assertTrue(any("/diagrams/diag-ko.png" in error for error in errors))

    def test_external_anchor_and_fenced_code_links_are_ignored(self):
        self._write(
            self.locale_dir / "index.md",
            "# 들어가며\n\n"
            "[Web](https://example.com/docs.md)\n"
            "[Mail](mailto:reader@example.com)\n"
            "[Anchor](#section)\n\n"
            "```markdown\n[Example](missing.md)\n![Example](missing.png)\n```\n",
        )
        self.assertEqual(validation.validate_book_locale(self.book_dir, "ko"), [])

    def test_output_parent_traversal_is_reported(self):
        self._write_json(self.locale_dir / "book.json", "exported/../outside/book-ko.pdf")
        errors = validation.validate_book_locale(self.book_dir, "ko")
        self.assertTrue(any("exported/" in error for error in errors))

    def test_cli_returns_nonzero_and_prints_deterministic_errors(self):
        (self.book_dir / "diagrams" / "diag-ko.png").unlink()

        first_stderr = StringIO()
        with redirect_stderr(first_stderr):
            first_status = validation.main(["--locale", "ko", str(self.book_dir)])
        second_stderr = StringIO()
        with redirect_stderr(second_stderr):
            second_status = validation.main(["--locale", "ko", str(self.book_dir)])

        self.assertEqual(first_status, 1)
        self.assertEqual(second_status, 1)
        self.assertEqual(first_stderr.getvalue(), second_stderr.getvalue())
        self.assertIn("locales/ko/index.md", first_stderr.getvalue())

    def test_metadata_readme_path_links_are_validated(self):
        self._write(
            self.locale_dir / "landing.md",
            "# 한국어판\n\n![누락 표지](assets/missing-cover.svg)\n",
        )
        self._write_json(
            self.locale_dir / "book.json",
            "exported/book-ko.pdf",
            readme_path="landing.md",
        )

        errors = validation.validate_book_locale(self.book_dir, "ko")

        self.assertTrue(any("locales/ko/landing.md" in error for error in errors))
        self.assertTrue(any("missing-cover.svg" in error for error in errors))

    def test_existing_readme_links_are_validated(self):
        self._write(
            self.locale_dir / "README.md",
            "# 안내\n\n[누락 문서](missing-guide.md)\n",
        )

        errors = validation.validate_book_locale(self.book_dir, "ko")

        self.assertTrue(any("locales/ko/README.md" in error for error in errors))
        self.assertTrue(any("missing-guide.md" in error for error in errors))

    def test_readme_path_and_readme_candidate_are_checked_once(self):
        self._write(
            self.locale_dir / "README.md",
            "# 안내\n\n[누락 문서](missing-once.md)\n",
        )
        self._write_json(
            self.locale_dir / "book.json",
            "exported/book-ko.pdf",
            readme_path="./README.md",
        )

        errors = validation.validate_book_locale(self.book_dir, "ko")
        matching_errors = [error for error in errors if "missing-once.md" in error]

        self.assertEqual(len(matching_errors), 1)


class KoreanPrintLayoutTest(TestCase):
    @staticmethod
    def _read_section(book: str, chapter: str, start: str, end: str) -> str:
        repo_root = Path(__file__).resolve().parents[3]
        chapter_text = (
            repo_root / book / "locales" / "ko" / chapter
        ).read_text(encoding="utf-8")
        return chapter_text.split(start, 1)[1].split(end, 1)[0]

    def _assert_print_safe_entries(self, section: str, entries: tuple[str, ...]):
        self.assertNotRegex(section, r"(?m)^\|.*\|$")
        actual_entries = [
            line for line in section.splitlines() if line.startswith("- **")
        ]
        self.assertEqual(actual_entries, list(entries))

    def test_book1_stop_condition_matrix_uses_print_safe_list(self):
        section = self._read_section(
            "book1-claude-code",
            "chapter-03-query-loop-heartbeat.md",
            "### Stop condition matrix (failure matrix)",
            "## 3.8",
        )
        entries = (
            "- **stream 정상 종료 + `tool_use`**: 사전 상태: 완료되지 않은 "
            "tool_use가 있음; Trigger: stop reason; 다음 단계: follow-up 후 tool 실행.",
            "- **stream 정상 종료, `tool_use` 없음**: 사전 상태: pending tool 없음; "
            "Trigger: stop reason; 다음 단계: stop hook 진입.",
            "- **사용자 interrupt**: 사전 상태: 어떤 상태든 가능; Trigger: abort signal; "
            "다음 단계: remaining result를 소비하고 synthetic tool_result를 yield.",
            "- **`prompt_too_long`**: 사전 상태: compact를 시도하지 않음; Trigger: "
            "recoverable error; 다음 단계: collapse / reactive compact 실행.",
            "- **`max_output_tokens`**: 사전 상태: cap이 최댓값 미만; Trigger: stop "
            "reason; 다음 단계: `maxOutputTokensOverride`를 높여 다시 실행.",
            "- **`max_output_tokens`**: 사전 상태: cap이 최댓값; Trigger: stop reason; "
            "다음 단계: meta user msg를 추가하고 계속 작성.",
            "- **stop hook block + PTL 재발**: 사전 상태: "
            "`hasAttemptedReactiveCompact`; Trigger: double failure; 다음 단계: stop hook을 "
            "건너뛰고 error를 surface.",
            "- **API error**: 사전 상태: —; Trigger: api_error; 다음 단계: retry 없이 "
            "즉시 반환.",
        )

        self._assert_print_safe_entries(section, entries)

    def test_book1_budget_thresholds_use_print_safe_list(self):
        section = self._read_section(
            "book1-claude-code",
            "chapter-05-context-memory-compact.md",
            "### Budget threshold 표 (thresholds)",
            "## 5.6",
        )
        entries = (
            "- **`MAX_ENTRYPOINT_LINES`**: 값: `200`; 역할: `MEMORY.md` index file의 "
            "line 상한; source reference: `memdir/memdir.ts`.",
            "- **`MAX_ENTRYPOINT_BYTES`**: 값: `25_000`; 역할: entrypoint file의 byte "
            "상한; source reference: `memdir/memdir.ts`.",
            "- **`MAX_SECTION_LENGTH`**: 값: `2_000`; 역할: session memory section별 "
            "상한; source reference: `SessionMemory/prompts.ts`.",
            "- **`MAX_TOTAL_SESSION_MEMORY_TOKENS`**: 값: `12_000`; 역할: session "
            "memory 전체 budget; source reference: `SessionMemory/prompts.ts`.",
            "- **`MAX_OUTPUT_TOKENS_FOR_SUMMARY`**: 값: `20_000`; 역할: compact summary "
            "출력용 예약 공간; source reference: `compact/autoCompact.ts`.",
            "- **`AUTOCOMPACT_BUFFER_TOKENS`**: 값: `13_000`; 역할: autocompact 경고 "
            "buffer; source reference: `compact/autoCompact.ts`.",
            "- **`MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES`**: 값: `3`; 역할: 연속 실패 "
            "circuit breaker threshold; source reference: `compact/autoCompact.ts`.",
        )

        self._assert_print_safe_entries(section, entries)

    def test_book1_subagent_lifecycle_matrix_uses_print_safe_list(self):
        section = self._read_section(
            "book1-claude-code",
            "chapter-07-multi-agent-and-verification.md",
            "### subagent lifecycle failure matrix",
            "## 7.7",
        )
        entries = (
            "- **parent abort + child in-flight**: 다음 단계: `child.abort`를 전파하고 "
            "cleanup 대기; 사전 상태: child task가 미완료; Trigger: parent abort; "
            "Threshold: orphan 금지.",
            "- **child crash**: Trigger: `SubagentStop` exit ≠ 0; 사전 상태: subagent가 "
            "비정상 종료; 다음 단계: output evict, stop hook 실행; Threshold: exit 2는 "
            "stderr를 되돌려 계속 실행 가능.",
            "- **child timeout**: Trigger: registerAsyncAgent timeout; 사전 상태: child "
            "실행 시간이 한도 초과; 다음 단계: child abort, synthetic result 작성; "
            "Threshold: —.",
            "- **cache key drift**: 사전 상태: `CacheSafeParams` 변경; Trigger: fork; "
            "다음 단계: fork 거부 또는 cache 재계산; Threshold: 완전히 일치해야 함.",
            "- **shared state 미선언**: Trigger: child가 `setAppState`에 쓰기 시도; 사전 "
            "상태: opt-in 비활성; 다음 단계: no-op, parent를 오염시키지 않음; "
            "Threshold: 기본값은 격리.",
            "- **stale memory 충돌**: 사전 상태: memory와 현재 상태가 다름; Trigger: "
            "이전 record 읽기; 다음 단계: 현재 상태를 믿고 memory update/delete; "
            "Threshold: 먼저 verify해야 함.",
            "- **cleanup leak**: 사전 상태: task 종료 뒤 handler가 남음; Trigger: "
            "finalize; 다음 단계: 강제 unregister + evict; Threshold: callback을 남기지 "
            "않음.",
        )

        self._assert_print_safe_entries(section, entries)
        diagram = (
            "![Claude Code multi-agent runtime lifecycle]"
            "(diagrams/diag-ch07-01-multi-agent-lifecycle-ko.png)"
        )
        self.assertIn(diagram, section)
        self.assertGreater(section.index(diagram), section.index(entries[-1]))

    def test_book2_interrupt_matrix_uses_print_safe_list(self):
        section = self._read_section(
            "book2-comparing",
            "chapter-03-loop-thread-and-rollout.md",
            "### interrupt와 pending tool_use의 failure matrix",
            "## 3.5",
        )
        entries = (
            "- **사용자 interrupt + 실행 중인 tool**: 이전 state: 닫히지 않은 tool_use; "
            "trigger: 사용자 abort; Claude Code의 다음 동작: loop 안에서 tool_result를 "
            "synthesize하고 기록을 닫음; Codex의 다음 동작: thread 계층에서 abort하고 "
            "rollout interrupted event를 기록.",
            "- **model output truncation**: 이전 state: max_output_tokens; trigger: 상한 "
            "도달; Claude Code의 다음 동작: cap을 높이거나 meta user msg를 추가해 계속 "
            "실행; Codex의 다음 동작: thread가 truncation을 기록하고 caller가 turn을 다시 "
            "시작.",
            "- **prompt too long**: trigger: `prompt_too_long`; 이전 state: 비대해진 "
            "session; Claude Code의 다음 동작: loop 안에서 collapse / reactive compact / "
            "surface; Codex의 다음 동작: thread_manager가 history를 줄인 뒤 다음 turn 실행.",
            "- **process restart**: Codex의 다음 동작: rollout + state_db_bridge가 "
            "thread.id 기준으로 replay; 이전 state: session 도중 crash; trigger: crash / "
            "kill; Claude Code의 다음 동작: 외부 PR / Git으로 재구성하며 loop state는 잃기 "
            "쉬움.",
            "- **recovery failure**: 이전 state: 연속된 compact failure; trigger: circuit "
            "breaker threshold; Claude Code의 다음 동작: stop hook을 건너뛰고 failure를 "
            "사실대로 보고; Codex의 다음 동작: state bridge error를 반환하고 thread 기록을 "
            "보존.",
        )

        self._assert_print_safe_entries(section, entries)

    def test_book2_exec_thresholds_use_print_safe_list(self):
        section = self._read_section(
            "book2-comparing",
            "chapter-04-tools-sandbox-and-exec-policy.md",
            "### timeout과 parameter threshold",
            "## 4.5",
        )
        entries = (
            "- **`yield_time_ms`**: 의미: 단일 exec가 block할 수 있는 millisecond 상한; "
            "source reference: `local_tool.rs (exec_command)`.",
            "- **`max_output_tokens`**: 의미: context에 포함할 tool output의 token 상한; "
            "source reference: `local_tool.rs`.",
            "- **`additional_properties=false`**: 의미: model이 잘못된 parameter를 넣지 "
            "못하게 차단; source reference: `local_tool.rs (schema)`.",
            "- **Bash subcommand cap**: 의미: 단일 Bash call에서 허용할 복합 subcommand "
            "상한; source reference: `bashPermissions.ts`.",
        )

        self._assert_print_safe_entries(section, entries)

    def test_book2_orphan_timeout_matrix_uses_print_safe_list(self):
        section = self._read_section(
            "book2-comparing",
            "chapter-06-delegation-verification-and-state.md",
            "### orphan(관리 주체를 잃은 상태)과 timeout failure matrix",
            "## 6.6",
        )
        entries = (
            "- **parent agent abort**: 이전 state: child agent 실행 중; trigger: "
            "parent.abort; 다음 단계: handle로 cascade abort 전파, rollout event 기록; "
            "threshold: —.",
            "- **`wait_agent` timeout**: 이전 state: child agent가 응답하지 않음; trigger: "
            "timeout ≥ max; 다음 단계: handle을 닫고 timeout 결과 반환; threshold: "
            "`wait_agent.max`.",
            "- **`send_input(interrupt=true)`**: 이전 state: child agent가 queue에서 대기 "
            "중; trigger: 선점형 중단; 다음 단계: queue를 버리고 새 입력 주입; threshold: —.",
            "- **`close_agent`**: 이전 state: open descendants가 있음; trigger: 명시적 종료; "
            "다음 단계: 모든 descendant를 cascade close; threshold: `cascade=true`.",
            "- **child agent crash**: 이전 state: —; trigger: 비정상 종료; 다음 단계: "
            "error를 반환하고 thread 기록 유지; threshold: —.",
            "- **handle leak**: 이전 state: task가 close 없이 종료됨; trigger: finalize; "
            "다음 단계: 강제 close 후 evict; threshold: dangling handle 허용 안 함.",
        )

        self._assert_print_safe_entries(section, entries)

    def test_book1_recovery_matrix_uses_print_safe_list(self):
        repo_root = Path(__file__).resolve().parents[3]
        chapter = (
            repo_root
            / "book1-claude-code"
            / "locales"
            / "ko"
            / "chapter-06-errors-and-recovery.md"
        ).read_text(encoding="utf-8")
        section = chapter.split("### recovery path failure matrix", 1)[1].split(
            "## 6.6", 1
        )[0]

        self.assertNotIn("| Event 순서 |", section)
        for event in (
            "PTL → collapse",
            "PTL → compact",
            "PTL → surface",
            "compact PTL",
            "MOT → cap↑",
            "MOT → 이어 쓰기",
            "autocompact 연속 실패",
            "user abort",
        ):
            with self.subTest(event=event):
                self.assertIn(f"- **{event}**:", section)
        self.assertEqual(section.count("- **"), 8)
        self.assertIn("`threshold = 3`", section)

    def test_book2_invariant_checklists_use_wrapping_prose(self):
        repo_root = Path(__file__).resolve().parents[3]
        appendix = (
            repo_root / "book2-comparing" / "locales" / "ko" / "appendix-b-checklists.md"
        ).read_text(encoding="utf-8")
        section = appendix.split(
            "## B.1 Control plane checklist (invariants)", 1
        )[1].split("## B.6 어느 유형의 system에 더 가까운가", 1)[0]

        self.assertNotIn("```", section)
        self.assertEqual(section.count("- **검증 조건:**"), 20)
        self.assertIn(
            "- **검증 조건:** `additional_properties=false`", section
        )
        for phrase in (
            "source, type, precedence",
            "continuity sovereignty",
            "additional_properties=false",
            "trigger boundary",
            "cleanup owner",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, section)

    def test_book2_threshold_reference_uses_print_safe_list(self):
        repo_root = Path(__file__).resolve().parents[3]
        appendix = (
            repo_root / "book2-comparing" / "locales" / "ko" / "appendix-b-checklists.md"
        ).read_text(encoding="utf-8")
        section = appendix.split(
            "## B.8 Threshold와 event ordering 빠른 참조", 1
        )[1]

        self.assertNotIn("| 이름 | 값 | 역할 | 근거 |", section)
        for name in (
            "MAX_ENTRYPOINT_LINES",
            "MAX_SECTION_LENGTH",
            "MAX_TOTAL_SESSION_MEMORY_TOKENS",
            "AUTOCOMPACT_BUFFER_TOKENS",
            "MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES",
            "yield-time_ms",
            "wait_agent.timeout",
            "Bash subcommand cap",
        ):
            with self.subTest(name=name):
                self.assertIn(f"- **`{name}`**", section)
                self.assertIn(f"- **`{name}`**: 값:", section)
        self.assertNotIn("\n  - 값:", section)
