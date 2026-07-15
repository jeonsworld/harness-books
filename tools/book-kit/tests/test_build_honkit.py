import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from _loader import load_module

build_honkit = load_module("build_honkit")


class StageSourceTest(TestCase):
    def make_book(self, root: Path) -> Path:
        book_dir = root / "book"
        book_dir.mkdir()
        (book_dir / "SUMMARY.md").write_text(
            "# Summary\n\n- [들어가며](index.md)\n", encoding="utf-8"
        )
        (book_dir / "index.md").write_text("# 들어가며\n", encoding="utf-8")
        (book_dir / "README.md").write_text("# 저장소 안내\n", encoding="utf-8")
        (book_dir / "book.json").write_text(
            json.dumps(
                {
                    "title": "한국어판",
                    "readme_path": "index.md",
                    "structure": {"summary": "SUMMARY.md", "glossary": "GLOSSARY.md"},
                }
            ),
            encoding="utf-8",
        )
        for shared_name in ("assets", "styles", "diagrams"):
            shared_dir = book_dir / shared_name
            shared_dir.mkdir()
            (shared_dir / f"{shared_name}.txt").write_text(shared_name, encoding="utf-8")
        return book_dir

    def make_locale(self, book_dir: Path, locale: str) -> Path:
        locale_dir = book_dir / "locales" / locale
        locale_dir.mkdir(parents=True)
        for name in ("SUMMARY.md", "index.md", "README.md", "book.json"):
            (locale_dir / name).write_text(
                (book_dir / name).read_text(encoding="utf-8"),
                encoding="utf-8",
            )
        return locale_dir

    def test_staged_book_uses_configured_readme_without_mutating_source(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = self.make_book(Path(temp_dir))
            source_dir = self.make_locale(book_dir, "ko")
            original = (source_dir / "book.json").read_text(encoding="utf-8")

            staged = build_honkit.stage_source(book_dir, source_dir, "ko")

            self.assertEqual(
                staged,
                book_dir / "_build" / "honkit-runtime" / "ko" / "src",
            )
            staged_meta = json.loads((staged / "book.json").read_text(encoding="utf-8"))
            self.assertEqual(staged_meta["structure"]["readme"], "index.md")
            self.assertEqual(staged_meta["structure"]["summary"], "SUMMARY.md")
            self.assertEqual(staged_meta["structure"]["glossary"], "GLOSSARY.md")
            self.assertEqual((source_dir / "book.json").read_text(encoding="utf-8"), original)

    def test_shared_directories_are_copied_into_stage(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = self.make_book(Path(temp_dir))
            source_dir = self.make_locale(book_dir, "ko")

            staged = build_honkit.stage_source(book_dir, source_dir, "ko")

            for shared_name in ("assets", "styles", "diagrams"):
                staged_dir = staged / shared_name
                self.assertTrue(staged_dir.is_dir())
                self.assertFalse(staged_dir.is_symlink())
                self.assertEqual(
                    (staged_dir / f"{shared_name}.txt").read_text(encoding="utf-8"),
                    shared_name,
                )

    def test_existing_default_stage_keeps_legacy_metadata_and_symlinks(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = self.make_book(Path(temp_dir))
            original_meta = (book_dir / "book.json").read_text(encoding="utf-8")

            staged = build_honkit.stage_source(book_dir, book_dir, None)

            self.assertEqual(
                (staged / "book.json").read_text(encoding="utf-8"),
                original_meta,
            )
            for shared_name in ("assets", "styles", "diagrams"):
                self.assertTrue((staged / shared_name).is_symlink())

    def test_clean_preserves_legacy_tracked_stage(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir) / "book"
            build_dir = book_dir / "_book" / "ko"
            runtime_stage = book_dir / "_build" / "honkit-runtime" / "ko"
            legacy_stage = book_dir / "_build" / "honkit" / "ko"
            for directory in (build_dir, runtime_stage, legacy_stage):
                directory.mkdir(parents=True)
                (directory / "marker").write_text("keep", encoding="utf-8")

            build_honkit.clean_build_outputs(book_dir, build_dir, "ko")

            self.assertFalse(build_dir.exists())
            self.assertFalse(runtime_stage.exists())
            self.assertTrue(legacy_stage.exists())
