import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from _loader import load_module

pdf = load_module("export_book_pdf")
pandoc_book = load_module("build_pandoc_book")
print_html = load_module("build_print_html")


class KoreanPdfProfileTest(TestCase):
    @mock.patch.object(pdf.sys, "platform", "linux")
    def test_korean_default_fonts_use_kr_variant(self):
        self.assertEqual(
            pdf.default_fonts("ko"),
            ("Noto Serif CJK KR", "Noto Serif CJK KR", "Noto Sans Mono"),
        )

    @mock.patch.object(pdf.sys, "platform", "darwin")
    def test_korean_macos_defaults_use_probed_korean_serif(self):
        self.assertEqual(
            pdf.default_fonts("ko"),
            ("AppleMyungjo", "AppleMyungjo", "Menlo"),
        )

    @mock.patch.object(pdf.sys, "platform", "linux")
    def test_existing_chinese_and_english_defaults_are_preserved(self):
        self.assertEqual(
            pdf.default_fonts("zh-Hans"),
            ("Noto Serif CJK SC", "Noto Serif CJK SC", "Noto Sans Mono"),
        )
        self.assertEqual(
            pdf.default_fonts("en"),
            ("TeX Gyre Pagella", "Noto Serif CJK SC", "Noto Sans Mono"),
        )

    def test_pdf_workdir_is_locale_isolated(self):
        book = Path("/tmp/book")
        self.assertEqual(pdf.pdf_work_dir(book, None), book / "_build" / "pdf" / "default")
        self.assertEqual(pdf.pdf_work_dir(book, "ko"), book / "_build" / "pdf" / "ko")

    def test_pdf_workdir_rejects_unsafe_locale_segments(self):
        book = Path("/tmp/book")
        for locale in (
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
        ):
            with self.subTest(locale=locale):
                with self.assertRaisesRegex(ValueError, "Invalid locale code"):
                    pdf.pdf_work_dir(book, locale)

    def test_korean_header_loads_korean_support(self):
        header = pdf.render_header("book", "Noto Serif CJK KR", language="ko")
        self.assertIn(r"\usepackage{kotex}", header)
        self.assertIn(r"\setmainhangulfont{Noto Serif CJK KR}", header)
        self.assertNotIn(r"\usepackage{xeCJK}", header)
        self.assertNotIn(r"\setCJKmainfont", header)

    def test_korean_header_localizes_generated_labels(self):
        header = pdf.render_header("book", "Noto Serif CJK KR", language="ko")

        self.assertIn(r"\renewcommand{\contentsname}{목차}", header)
        self.assertIn(r"\renewcommand{\figurename}{그림}", header)
        self.assertIn(r"\renewcommand{\tablename}{표}", header)

    def test_korean_header_wraps_long_verbatim_content(self):
        header = pdf.render_header("book", "Noto Serif CJK KR", language="ko")

        self.assertIn(r"\usepackage{fvextra}", header)
        self.assertIn(r"\fvset{breaklines=true,breakanywhere=true}", header)
        self.assertIn(
            r"\RecustomVerbatimEnvironment{verbatim}{Verbatim}", header
        )

    def test_korean_header_styles_code_blocks_for_print_readability(self):
        header = pdf.render_header("book", "Noto Serif CJK KR", language="ko")

        self.assertNotIn(r"\usepackage{needspace}", header)
        self.assertIn(r"fontsize=\footnotesize", header)
        self.assertIn(r"frame=single", header)
        self.assertIn(r"framerule=0.4pt", header)
        self.assertIn(r"framesep=3mm", header)
        self.assertIn(r"rulecolor=\color[HTML]{D8CFC2}", header)
        self.assertIn(r"fillcolor=\color[HTML]{F7F4EE}", header)
        self.assertIn(r"breaksymbolleft={}", header)
        self.assertIn(r"breakindent=1em", header)
        self.assertIn(
            r"\AtBeginEnvironment{verbatim}{\@beginparpenalty\@M}", header
        )

    def test_korean_verbatim_keeps_label_with_first_code_lines(self):
        xelatex = shutil.which("xelatex")
        pdftotext = shutil.which("pdftotext")
        if not xelatex or not pdftotext:
            self.skipTest("XeLaTeX and pdftotext are required for pagination validation")

        header = pdf.render_header("book", "Noto Serif CJK KR", language="ko")

        def fixture_source(candidate_header):
            return "\n".join(
                [
                    r"\documentclass[10pt]{book}",
                    r"\usepackage[paperwidth=120mm,paperheight=90mm,margin=10mm]{geometry}",
                    r"\usepackage{xcolor}",
                    candidate_header,
                    r"\begin{document}",
                    r"\pagestyle{empty}",
                    r"\noindent BOUNDARY-ANCHOR\par",
                    r"\vspace*{0.84\textheight}",
                    r"\noindent KEEP-WITH-CODE-LABEL\par",
                    r"\begin{verbatim}",
                    "FIRST-CODE-LINE",
                    "SECOND-CODE-LINE",
                    "THIRD-CODE-LINE",
                    "FOURTH-CODE-LINE",
                    r"\end{verbatim}",
                    r"\end{document}",
                    "",
                ]
            )

        def compile_pages(work_dir, name, candidate_header):
            tex_path = work_dir / f"{name}.tex"
            tex_path.write_text(fixture_source(candidate_header), encoding="utf-8")
            compile_result = subprocess.run(
                [
                    xelatex,
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    tex_path.name,
                ],
                cwd=work_dir,
                capture_output=True,
                text=True,
            )
            self.assertEqual(compile_result.returncode, 0, compile_result.stdout)
            pdf_path = work_dir / f"{name}.pdf"
            return [
                subprocess.run(
                    [
                        pdftotext,
                        "-f",
                        str(page),
                        "-l",
                        str(page),
                        str(pdf_path),
                        "-",
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout
                for page in (1, 2)
            ]

        def marker_page(pages, marker):
            return next(
                index
                for index, text in enumerate(pages, start=1)
                if marker in text
            )

        with TemporaryDirectory() as temp_dir:
            work_dir = Path(temp_dir)
            protected_pages = compile_pages(work_dir, "protected", header)
            unprotected_header = header.replace(
                r"\AtBeginEnvironment{verbatim}{\@beginparpenalty\@M}", ""
            )
            self.assertNotEqual(header, unprotected_header)
            unprotected_pages = compile_pages(
                work_dir, "unprotected", unprotected_header
            )

        protected_label_page = marker_page(
            protected_pages, "KEEP-WITH-CODE-LABEL"
        )
        protected_code_page = marker_page(protected_pages, "FIRST-CODE-LINE")
        self.assertEqual(protected_label_page, protected_code_page)
        self.assertEqual(protected_label_page, 2)

        unprotected_label_page = marker_page(
            unprotected_pages, "KEEP-WITH-CODE-LABEL"
        )
        unprotected_code_page = marker_page(unprotected_pages, "FIRST-CODE-LINE")
        self.assertEqual(unprotected_label_page, 1)
        self.assertEqual(unprotected_code_page, 2)

    def test_korean_header_keeps_figures_with_their_sections(self):
        header = pdf.render_header("book", "Noto Serif CJK KR", language="ko")

        self.assertIn(r"\usepackage[section]{placeins}", header)

    def test_chinese_ctex_header_does_not_add_fallback_packages(self):
        header = pdf.render_header("ctexbook", "Noto Serif CJK SC", language="zh-Hans")
        self.assertNotIn(r"\usepackage{kotex}", header)
        self.assertNotIn(r"\usepackage{xeCJK}", header)
        self.assertNotIn(r"\usepackage{fvextra}", header)
        self.assertNotIn(r"\usepackage{needspace}", header)
        self.assertNotIn(r"\@beginparpenalty", header)
        self.assertNotIn(r"fillcolor=", header)
        self.assertNotIn(r"frame=single", header)
        self.assertNotIn(r"\usepackage[section]{placeins}", header)

    def test_non_ctex_cjk_fallback_is_preserved(self):
        header = pdf.render_header("book", "Songti SC", language="en")
        self.assertNotIn(r"\usepackage{kotex}", header)
        self.assertIn(r"\usepackage{xeCJK}", header)
        self.assertIn(r"\setCJKmainfont{Songti SC}", header)
        self.assertNotIn(r"\usepackage{fvextra}", header)
        self.assertNotIn(r"\usepackage{needspace}", header)
        self.assertNotIn(r"\@beginparpenalty", header)
        self.assertNotIn(r"fillcolor=", header)
        self.assertNotIn(r"frame=single", header)
        self.assertNotIn(r"\usepackage[section]{placeins}", header)

    def test_korean_print_stack_precedes_kr_fonts(self):
        self.assertTrue(
            print_html.default_print_font_stack("ko").startswith('"Noto Serif CJK KR"')
        )


class LocalePdfWorkspaceTest(TestCase):
    def test_pdf_main_rejects_unsafe_locale_before_metadata_lookup(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            unsafe_locale = r"C:\outside"
            meta = {
                "title": "unsafe",
                "language": "en",
                "outputs": {"pdf": "exported/unsafe.pdf"},
            }

            with (
                mock.patch.object(
                    pdf.sys,
                    "argv",
                    [
                        "export_book_pdf.py",
                        str(book),
                        "--locale",
                        unsafe_locale,
                    ],
                ),
                mock.patch.object(pdf, "resolve_book_dir", return_value=book),
                mock.patch.object(pdf, "load_meta", return_value=meta) as load_meta,
                mock.patch.object(pdf, "resolve_source_dir", return_value=book),
                mock.patch.object(pdf, "release_display_items", return_value=[]),
                mock.patch.object(pdf, "build_book", return_value="# unsafe\n"),
                mock.patch.object(pdf, "ensure_cover_pdf", return_value=None),
                mock.patch.object(pdf, "run"),
                mock.patch("builtins.print"),
            ):
                with self.assertRaisesRegex(ValueError, "Invalid locale code"):
                    pdf.main()

            load_meta.assert_not_called()

    def test_invalid_locale_cleanup_does_not_delete_declared_outputs(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            output = book / "exported" / "book.pdf"
            output.parent.mkdir(parents=True)
            output.write_text("keep", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Invalid locale code"):
                pdf.clean_book_outputs(
                    book,
                    {"outputs": {"pdf": "exported/book.pdf"}},
                    "\\",
                )

            self.assertEqual(output.read_text(encoding="utf-8"), "keep")

    def test_cleanup_restores_legacy_caches_and_isolates_locale_outputs(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            current_workdir = book / "_build" / "pdf" / "ko"
            other_workdir = book / "_build" / "pdf" / "default"
            honkit_dir = book / "_book"
            debug_dir = book / "_debug"
            texdebug_dir = book / "_texdebug"
            current_output = book / "exported" / "book-ko.pdf"
            other_output = book / "exported" / "book.pdf"

            for directory in (
                current_workdir,
                other_workdir,
                honkit_dir,
                debug_dir,
                texdebug_dir,
            ):
                directory.mkdir(parents=True)
                (directory / "marker").write_text("keep", encoding="utf-8")
            current_output.parent.mkdir(parents=True, exist_ok=True)
            current_output.write_text("ko", encoding="utf-8")
            other_output.write_text("default", encoding="utf-8")

            pdf.clean_book_outputs(
                book,
                {"outputs": {"pdf": "exported/book-ko.pdf"}},
                "ko",
            )

            self.assertFalse(current_workdir.exists())
            self.assertFalse(current_output.exists())
            for path in (honkit_dir, debug_dir, texdebug_dir):
                self.assertFalse(path.exists(), f"stale cache: {path}")
            for path in (other_workdir, other_output):
                self.assertTrue(path.exists(), f"unexpected cleanup: {path}")

    @mock.patch.object(pdf.sys, "platform", "linux")
    def test_pdf_main_uses_locale_workspace_for_all_intermediates(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            source = book / "locales" / "ko"
            source.mkdir(parents=True)
            meta = {
                "title": "한국어판",
                "language": "ko",
                "outputs": {"pdf": "exported/book-ko.pdf"},
                "pdf": {"documentclass": "book"},
            }
            workdir = book / "_build" / "pdf" / "ko"

            with (
                mock.patch.object(pdf.sys, "argv", ["export_book_pdf.py", str(book), "--locale", "ko"]),
                mock.patch.object(pdf, "resolve_book_dir", return_value=book),
                mock.patch.object(pdf, "load_meta", return_value=meta),
                mock.patch.object(pdf, "resolve_source_dir", return_value=source),
                mock.patch.object(pdf, "release_display_items", return_value=[]),
                mock.patch.object(pdf, "build_book", return_value="# 한국어판\n"),
                mock.patch.object(pdf, "ensure_cover_pdf", return_value=None) as ensure_cover,
                mock.patch.object(pdf, "run") as run,
                mock.patch("builtins.print"),
            ):
                pdf.main()

            ensure_cover.assert_called_once_with(book, meta, workdir)
            for name in ("book.md", "header.tex", "titlepage.tex"):
                self.assertTrue((workdir / name).is_file(), f"missing intermediate: {name}")
            self.assertFalse((book / "_book" / "book.md").exists())

            pandoc_args = run.call_args.args[0]
            for name in ("book.md", "header.tex", "titlepage.tex"):
                self.assertTrue(
                    any(str(workdir / name) in arg for arg in pandoc_args),
                    f"Pandoc does not use locale intermediate: {name}",
                )

    def test_standalone_pandoc_book_uses_locale_workspace(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            source = book / "locales" / "ko"
            source.mkdir(parents=True)
            output = book / "_build" / "pdf" / "ko" / "book.md"

            with (
                mock.patch.object(
                    pandoc_book.sys,
                    "argv",
                    ["build_pandoc_book.py", str(book), "ko"],
                ),
                mock.patch.object(pandoc_book, "resolve_book_dir", return_value=book),
                mock.patch.object(pandoc_book, "load_meta", return_value={}),
                mock.patch.object(pandoc_book, "resolve_source_dir", return_value=source),
                mock.patch.object(pandoc_book, "build_book", return_value="# 한국어판\n"),
                mock.patch("builtins.print"),
            ):
                pandoc_book.main()

            self.assertEqual(output.read_text(encoding="utf-8"), "# 한국어판\n")
            self.assertFalse((book / "_book" / "book.md").exists())

    def test_standalone_pandoc_book_rejects_unsafe_locale_before_metadata_lookup(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            unsafe_locale = "C:"

            with (
                mock.patch.object(
                    pandoc_book.sys,
                    "argv",
                    ["build_pandoc_book.py", str(book), unsafe_locale],
                ),
                mock.patch.object(pandoc_book, "resolve_book_dir", return_value=book),
                mock.patch.object(
                    pandoc_book,
                    "load_meta",
                    return_value={},
                ) as load_meta,
                mock.patch.object(pandoc_book, "resolve_source_dir", return_value=book),
                mock.patch.object(
                    pandoc_book,
                    "build_book",
                    return_value="# unsafe\n",
                ),
                mock.patch("builtins.print"),
            ):
                with self.assertRaisesRegex(ValueError, "Invalid locale code"):
                    pandoc_book.main()

            load_meta.assert_not_called()


class PrintHtmlLocaleValidationTest(TestCase):
    def test_print_html_rejects_external_locale_before_metadata_read(self):
        with TemporaryDirectory() as temp_dir:
            book = Path(temp_dir) / "book"
            outside = Path(temp_dir) / "outside"
            outside.mkdir(parents=True)
            (outside / "book.json").touch()
            metadata = json.dumps(
                {
                    "title": "outside",
                    "language": "en",
                    "outputs": {"print_html": "exported/outside.html"},
                }
            )

            with (
                mock.patch.object(
                    print_html.sys,
                    "argv",
                    [
                        "build_print_html.py",
                        str(book),
                        "--locale",
                        str(outside),
                    ],
                ),
                mock.patch.object(print_html, "resolve_book_dir", return_value=book),
                mock.patch.object(Path, "read_text", return_value=metadata) as metadata_read,
                mock.patch.object(print_html, "build_html", return_value="<html></html>"),
                mock.patch("builtins.print"),
            ):
                with self.assertRaisesRegex(ValueError, "Invalid locale code"):
                    print_html.main()

            metadata_read.assert_not_called()
