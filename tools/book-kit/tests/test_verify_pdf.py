from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from _loader import load_module

verify = load_module("verify_pdf")

VALID_BBOX = """<html><body><doc>
<page width="595.28" height="841.89">
  <word xMin="10" yMin="10" xMax="80" yMax="30">cover</word>
</page>
<page width="595.28" height="841.89">
  <word xMin="80" yMin="100" xMax="140" yMax="120">한국어</word>
  <word xMin="150" yMin="100" xMax="210" yMax="120">본문</word>
</page>
</doc></body></html>"""


class PdfInfoTest(TestCase):
    def test_positive_page_count_is_required(self):
        self.assertEqual(verify.parse_page_count("Title: Book\nPages: 61\n"), 61)
        for output in ("Title: Book\n", "Pages: 0\n"):
            with self.subTest(output=output):
                with self.assertRaises(verify.PdfVerificationError):
                    verify.parse_page_count(output)


class PdfTextTest(TestCase):
    def test_required_phrase_and_hangul_are_verified(self):
        verify.verify_extracted_text(
            "Harness Engineering\nClaude Code 설계 가이드\n",
            ("Claude Code 설계 가이드",),
        )

    def test_missing_phrase_or_broken_glyph_fails(self):
        with self.assertRaisesRegex(verify.PdfVerificationError, "required text"):
            verify.verify_extracted_text("한국어 본문", ("없는 제목",))
        for text in ("English only", "한국어 \ufffd 본문", "한국어 □ 본문"):
            with self.subTest(text=text):
                with self.assertRaises(verify.PdfVerificationError):
                    verify.verify_extracted_text(text, ())


class PdfTocTest(TestCase):
    def test_summary_titles_are_read_in_order(self):
        with TemporaryDirectory() as temp_dir:
            summary = Path(temp_dir) / "SUMMARY.md"
            summary.write_text(
                "# 목차\n\n"
                "- [들어가며](index.md)\n"
                "- [제1장 긴 제목: 설명](chapter-01.md)\n"
                "- [부록 A Checklist: 근거](appendix-a.md)\n",
                encoding="utf-8",
            )
            (summary.parent / "index.md").write_text(
                "# 들어가며\n",
                encoding="utf-8",
            )
            (summary.parent / "chapter-01.md").write_text(
                "# 제1장 긴 제목: 설명\n",
                encoding="utf-8",
            )
            (summary.parent / "appendix-a.md").write_text(
                "# 부록 A Checklist: 근거\n",
                encoding="utf-8",
            )

            self.assertEqual(
                verify.read_summary_titles(summary),
                ("들어가며", "제1장 긴 제목", "부록 A Checklist"),
            )

    def test_toc_verification_is_limited_to_text_before_body(self):
        text = (
            "표지\n\f목차\n들어가며  1\n제1장 포함됨  3\n"
            "  제2장 목차에서 빠짐  7\n"
            "\f들어가며\n본문\n제2장 목차에서 빠짐\n"
        )

        with self.assertRaisesRegex(verify.PdfVerificationError, "TOC entry"):
            verify.verify_toc_entries(
                text,
                ("들어가며", "제1장 포함됨", "제2장 목차에서 빠짐"),
            )

    def test_toc_and_body_checks_normalize_line_breaks(self):
        text = (
            "표지\n\f목차\n들어가며  1\n제1장 긴 multi‑agent\n"
            "    제목  3\n"
            "\f들어가며\n본문\n시작\n제1장 긴 multi-agent 제목\n"
            "부록 A 마지막 본문\n"
        )

        body, toc_pages = verify.verify_toc_entries(
            text,
            ("들어가며", "제1장 긴 multi-agent 제목"),
        )
        self.assertEqual(toc_pages, (2, 2))
        verify.verify_body_text(body, ("본문 시작", "부록 A 마지막 본문"))

        with self.assertRaisesRegex(verify.PdfVerificationError, "body text"):
            verify.verify_body_text(body, ("누락된 본문",))

    def test_toc_reordering_fails_even_when_every_title_exists(self):
        text = (
            "표지\n\f목차\n들어가며  1\n제2장 뒤  5\n제1장 앞  3\n"
            "\f들어가며\n본문\n"
        )

        with self.assertRaisesRegex(verify.PdfVerificationError, "entry order"):
            verify.verify_toc_entries(
                text,
                ("들어가며", "제1장 앞", "제2장 뒤"),
            )


class PdfFontTest(TestCase):
    def test_embedded_subset_unicode_korean_font_is_required(self):
        output = """name type encoding emb sub uni object ID
------------------------------------
ABCDEF+NotoSerifCJKkr-Regular CID Type 0C Identity-H yes yes yes 7 0
"""
        verify.verify_font_embedding(output, "NotoSerifCJKkr")

    def test_unembedded_or_wrong_font_fails(self):
        for output in (
            "ABCDEF+NotoSerifCJKkr-Regular CID Type 0C Identity-H no yes yes 7 0\n",
            "ABCDEF+NotoSerifCJKsc-Regular CID Type 0C Identity-H yes yes yes 7 0\n",
        ):
            with self.subTest(output=output):
                with self.assertRaises(verify.PdfVerificationError):
                    verify.verify_font_embedding(output, "NotoSerifCJKkr")


class PdfGeometryTest(TestCase):
    def test_text_inside_page_without_overlap_passes(self):
        verify.verify_page_geometry(VALID_BBOX)

    def test_cover_page_geometry_is_ignored(self):
        bbox = VALID_BBOX.replace(
            'xMax="80" yMax="30"', 'xMax="700" yMax="30"'
        )

        verify.verify_page_geometry(bbox)

    def test_text_outside_page_fails(self):
        bbox = VALID_BBOX.replace(
            'xMax="140" yMax="120"', 'xMax="600" yMax="120"'
        )

        with self.assertRaisesRegex(verify.PdfVerificationError, "outside page"):
            verify.verify_page_geometry(bbox)

    def test_overlapping_words_fail(self):
        bbox = VALID_BBOX.replace(
            'xMin="150" yMin="100"', 'xMin="120" yMin="100"'
        )

        with self.assertRaisesRegex(verify.PdfVerificationError, "overlap"):
            verify.verify_page_geometry(bbox)


class VerifyPdfTest(TestCase):
    def test_verifier_runs_text_geometry_and_font_tools(self):
        with TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "book-ko.pdf"
            pdf_path.write_bytes(b"%PDF-placeholder")
            outputs = {
                "pdfinfo": "Pages: 10\n",
                "pdftotext": "Claude Code 설계 가이드\n",
                "pdffonts": (
                    "ABCDEF+NotoSerifCJKkr-Regular CID Type 0C "
                    "Identity-H yes yes yes 7 0\n"
                ),
            }

            def output_for(command):
                if command[0] == "pdftotext" and "-bbox-layout" in command:
                    return VALID_BBOX
                return outputs[command[0]]

            with mock.patch.object(
                verify,
                "run_tool",
                side_effect=output_for,
            ) as run_tool:
                result = verify.verify_pdf(
                    pdf_path,
                    required_text=("Claude Code 설계 가이드",),
                    font_fragment="NotoSerifCJKkr",
                )

            self.assertEqual(result["pages"], 10)
            self.assertEqual([call.args[0][0] for call in run_tool.call_args_list], [
                "pdfinfo",
                "pdftotext",
                "pdftotext",
                "pdffonts",
            ])
            self.assertIn("-layout", run_tool.call_args_list[1].args[0])
            self.assertIn("-bbox-layout", run_tool.call_args_list[2].args[0])

    def test_verifier_checks_summary_toc_and_representative_body_text(self):
        with TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "book-ko.pdf"
            pdf_path.write_bytes(b"%PDF-placeholder")
            outputs = {
                "pdfinfo": "Pages: 10\n",
                "pdftotext": (
                    "표지\n\f목차\n들어가며  1\n제1장 구조  3\n부록 A 근거  8\n"
                    "\f들어가며\n본문 표본\n제1장 구조\n부록 A 근거\n"
                ),
                "pdffonts": (
                    "ABCDEF+NotoSerifCJKkr-Regular CID Type 0C "
                    "Identity-H yes yes yes 7 0\n"
                ),
            }

            def output_for(command):
                if command[0] == "pdftotext" and "-bbox-layout" in command:
                    return VALID_BBOX
                return outputs[command[0]]

            with mock.patch.object(
                verify,
                "run_tool",
                side_effect=output_for,
            ):
                result = verify.verify_pdf(
                    pdf_path,
                    required_text=(),
                    font_fragment="NotoSerifCJKkr",
                    summary_titles=("들어가며", "제1장 구조", "부록 A 근거"),
                    required_body_text=("본문 표본", "부록 A 근거"),
                )

            self.assertEqual(result["toc_entries"], 3)
            self.assertEqual(result["toc_pages"], "2")
