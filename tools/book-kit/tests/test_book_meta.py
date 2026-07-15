from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from _loader import load_module

book_meta = load_module("book_meta")


UNSAFE_LOCALES = (
    "/tmp/outside",
    "../ko",
    "ko/nested",
    r"C:\outside",
    "C:",
    "\\",
    r"\outside",
    "ko:outside",
    ".",
    "..",
)


class LocaleCodeValidationTest(TestCase):
    def test_shared_validator_accepts_supported_locale_codes(self):
        validator = getattr(book_meta, "validate_locale_code", None)
        self.assertIsNotNone(validator, "shared locale validator is missing")
        for locale in ("en", "ko", "zh-Hans", "sr-Latn-RS", "en-001"):
            with self.subTest(locale=locale):
                self.assertEqual(validator(locale), locale)

    def test_source_and_build_resolvers_reject_cross_platform_unsafe_codes(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir) / "book"
            book_dir.mkdir()

            for resolver in (
                book_meta.resolve_source_dir,
                book_meta.resolve_build_dir,
            ):
                for locale in UNSAFE_LOCALES:
                    with self.subTest(resolver=resolver.__name__, locale=locale):
                        try:
                            resolver(book_dir, locale)
                        except ValueError as exc:
                            self.assertRegex(str(exc), "Invalid locale code")
                        except BaseException as exc:
                            self.fail(
                                f"{resolver.__name__} read an unsafe locale before "
                                f"validation: {type(exc).__name__}: {exc}"
                            )
                        else:
                            self.fail(
                                f"{resolver.__name__} accepted unsafe locale: {locale!r}"
                            )

    def test_external_source_directory_is_rejected_before_lookup(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir) / "book"
            outside = Path(temp_dir) / "outside"
            outside.mkdir()

            with mock.patch.object(Path, "is_dir") as is_dir:
                with self.assertRaisesRegex(ValueError, "Invalid locale code"):
                    book_meta.resolve_source_dir(book_dir, str(outside))

            is_dir.assert_not_called()


class ResolveSourceDirTest(TestCase):
    def test_missing_korean_locale_fails(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir)
            with self.assertRaisesRegex(SystemExit, "Missing locale source.*ko"):
                book_meta.resolve_source_dir(book_dir, "ko")

    def test_missing_existing_locale_keeps_root_fallback(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir)
            self.assertEqual(book_meta.resolve_source_dir(book_dir, "en"), book_dir)

    def test_existing_locale_is_returned(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir)
            locale_dir = book_dir / "locales" / "ko"
            locale_dir.mkdir(parents=True)
            self.assertEqual(book_meta.resolve_source_dir(book_dir, "ko"), locale_dir)


class KoreanShortTitleTest(TestCase):
    def test_korean_chapter_title(self):
        self.assertEqual(
            book_meta.derive_short_title("제3장 Query Loop: agent system의 heartbeat"),
            "제3장 Query Loop",
        )

    def test_korean_appendix_title(self):
        self.assertEqual(
            book_meta.derive_short_title("부록 A: 실행 가능한 checklist"),
            "부록 A",
        )

    def test_korean_front_matter_title(self):
        self.assertEqual(
            book_meta.derive_short_title("서문: 두 개의 Harness"),
            "서문",
        )

    def test_korean_chapter_prefix_handles_comma(self):
        self.assertEqual(
            book_meta.derive_short_title("제3장 Query Loop, agent system의 heartbeat"),
            "제3장 Query Loop",
        )

    def test_korean_appendix_prefix_handles_comma(self):
        self.assertEqual(
            book_meta.derive_short_title("부록 A, 실행 가능한 checklist"),
            "부록 A",
        )

    def test_korean_preface_prefix_handles_comma(self):
        self.assertEqual(
            book_meta.derive_short_title("서문, 두 개의 Harness"),
            "서문",
        )

    def test_korean_introduction_prefix_handles_comma(self):
        self.assertEqual(
            book_meta.derive_short_title("들어가며, Harness engineering의 출발점"),
            "들어가며",
        )
