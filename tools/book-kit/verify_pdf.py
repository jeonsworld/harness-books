#!/usr/bin/env python3
"""Poppler를 사용해 배포 PDF의 한글 text와 font embedding을 검증한다."""

from __future__ import annotations

import argparse
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Sequence

from book_meta import short_title_for_path, top_heading


class PdfVerificationError(ValueError):
    """PDF 산출물이 배포 조건을 충족하지 않을 때 발생한다."""


def parse_page_count(pdfinfo_output: str) -> int:
    match = re.search(r"^Pages:\s+(\d+)\s*$", pdfinfo_output, flags=re.MULTILINE)
    if not match or int(match.group(1)) <= 0:
        raise PdfVerificationError("PDF page count must be greater than zero")
    return int(match.group(1))


def verify_extracted_text(text: str, required_text: Sequence[str]) -> None:
    if not re.search(r"[가-힣]", text):
        raise PdfVerificationError("PDF does not contain extractable Hangul text")
    if "\ufffd" in text or "□" in text:
        raise PdfVerificationError("PDF text contains a broken replacement glyph")
    for phrase in required_text:
        if phrase not in text:
            raise PdfVerificationError(f"PDF required text is missing: {phrase}")


def normalize_extracted_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text.replace("\u00ad", ""))
    text = text.translate(str.maketrans("‐‑‒–—−", "------"))
    return re.sub(r"\s+", " ", text).strip()


def read_summary_titles(summary_path: Path) -> tuple[str, ...]:
    if not summary_path.is_file():
        raise PdfVerificationError(f"SUMMARY file does not exist: {summary_path}")
    source_dir = summary_path.parent.resolve()
    titles: list[str] = []
    for line in summary_path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*-\s+\[([^]]+)]\(([^)]+)\)\s*$", line)
        if not match:
            continue
        target = match.group(2).split("#", 1)[0]
        source_path = (source_dir / target).resolve()
        if not source_path.is_relative_to(source_dir):
            raise PdfVerificationError(f"SUMMARY target escapes source directory: {target}")
        if not source_path.is_file():
            raise PdfVerificationError(f"SUMMARY target does not exist: {source_path}")
        source_text = source_path.read_text(encoding="utf-8")
        title = short_title_for_path(target, source_text) or top_heading(source_text)
        if not title:
            raise PdfVerificationError(f"SUMMARY target has no top heading: {source_path}")
        titles.append(title)
    if not titles:
        raise PdfVerificationError(f"SUMMARY does not contain any entries: {summary_path}")
    return tuple(titles)


def first_nonempty_page_line(page_text: str) -> str | None:
    for line in page_text.splitlines():
        if line.strip():
            return normalize_extracted_text(line)
    return None


def split_toc_row_number(line: str) -> tuple[str, bool]:
    normalized = normalize_extracted_text(line)
    match = re.fullmatch(r"(.+?)\s+(?:\d+|[ivxlcdm]+)", normalized, re.IGNORECASE)
    return (match.group(1), True) if match else (normalized, False)


def extract_top_level_toc_titles(
    toc_page_texts: Sequence[str],
    *,
    toc_heading: str,
) -> list[str]:
    titles: list[str] = []
    pending: str | None = None
    normalized_heading = normalize_extracted_text(toc_heading)
    for page_text in toc_page_texts:
        for line in page_text.splitlines():
            if not line.strip():
                continue
            if not line[0].isspace():
                normalized = normalize_extracted_text(line)
                if normalized == normalized_heading:
                    continue
                if pending is not None:
                    raise PdfVerificationError(
                        f"PDF TOC top-level row has no page number: {pending}"
                    )
                title, complete = split_toc_row_number(line)
                if complete:
                    titles.append(title)
                else:
                    pending = title
                continue
            if pending is None:
                continue
            continuation, complete = split_toc_row_number(line)
            pending = normalize_extracted_text(f"{pending} {continuation}")
            if complete:
                titles.append(pending)
                pending = None
    if pending is not None:
        raise PdfVerificationError(f"PDF TOC top-level row has no page number: {pending}")
    return titles


def verify_toc_entries(
    text: str,
    summary_titles: Sequence[str],
    *,
    toc_heading: str = "목차",
) -> tuple[str, tuple[int, int]]:
    if not summary_titles:
        raise PdfVerificationError("PDF TOC verification requires SUMMARY entries")
    pages = text.split("\f")
    expected_titles = [normalize_extracted_text(title) for title in summary_titles]
    first_title = expected_titles[0]
    normalized_heading = normalize_extracted_text(toc_heading)
    toc_start = next(
        (
            index
            for index, page_text in enumerate(pages)
            if first_nonempty_page_line(page_text) == normalized_heading
        ),
        None,
    )
    if toc_start is None:
        raise PdfVerificationError(f"PDF TOC heading is missing: {toc_heading}")
    body_start = next(
        (
            index
            for index in range(toc_start + 1, len(pages))
            if first_nonempty_page_line(pages[index]) == first_title
        ),
        None,
    )
    if body_start is None:
        raise PdfVerificationError(
            f"PDF TOC boundary could not be identified from: {summary_titles[0]}"
        )

    toc_page_texts = pages[toc_start:body_start]
    actual_titles = extract_top_level_toc_titles(
        toc_page_texts,
        toc_heading=toc_heading,
    )
    if actual_titles != expected_titles:
        missing = [title for title in expected_titles if title not in actual_titles]
        detail = f"missing {missing[0]}" if missing else "entry order differs"
        raise PdfVerificationError(f"PDF TOC entry mismatch: {detail}")
    return "\f".join(pages[body_start:]), (toc_start + 1, body_start)


def verify_body_text(body_text: str, required_text: Sequence[str]) -> None:
    normalized_body = normalize_extracted_text(body_text)
    for phrase in required_text:
        if normalize_extracted_text(phrase) not in normalized_body:
            raise PdfVerificationError(f"PDF required body text is missing: {phrase}")


def verify_font_embedding(pdffonts_output: str, font_fragment: str) -> None:
    for line in pdffonts_output.splitlines():
        if font_fragment not in line:
            continue
        columns = line.split()
        if len(columns) >= 5 and columns[-5:-2] == ["yes", "yes", "yes"]:
            return
    raise PdfVerificationError(
        f"PDF font is not embedded, subset, and Unicode-enabled: {font_fragment}"
    )


def verify_page_geometry(
    bbox_output: str,
    *,
    ignored_pages: Sequence[int] = (1,),
    tolerance: float = 0.5,
) -> None:
    try:
        root = ET.fromstring(bbox_output)
    except ET.ParseError as exc:
        raise PdfVerificationError("PDF bounding-box output is invalid XML") from exc

    pages = [element for element in root.iter() if element.tag.endswith("page")]
    if not pages:
        raise PdfVerificationError("PDF bounding-box output contains no pages")

    ignored = set(ignored_pages)
    for page_number, page in enumerate(pages, start=1):
        if page_number in ignored:
            continue
        try:
            width = float(page.attrib["width"])
            height = float(page.attrib["height"])
        except (KeyError, ValueError) as exc:
            raise PdfVerificationError(
                f"PDF page geometry is invalid on page {page_number}"
            ) from exc

        words: list[tuple[float, float, float, float, str]] = []
        for word in page.iter():
            if not word.tag.endswith("word"):
                continue
            try:
                x_min = float(word.attrib["xMin"])
                y_min = float(word.attrib["yMin"])
                x_max = float(word.attrib["xMax"])
                y_max = float(word.attrib["yMax"])
            except (KeyError, ValueError) as exc:
                raise PdfVerificationError(
                    f"PDF word geometry is invalid on page {page_number}"
                ) from exc
            label = "".join(word.itertext()).strip() or "<empty>"
            if (
                x_min < -tolerance
                or y_min < -tolerance
                or x_max > width + tolerance
                or y_max > height + tolerance
            ):
                raise PdfVerificationError(
                    f"PDF text is outside page bounds on page {page_number}: {label}"
                )
            words.append((x_min, y_min, x_max, y_max, label))

        words.sort(key=lambda item: item[0])
        for index, first in enumerate(words):
            for second in words[index + 1 :]:
                if second[0] >= first[2] - tolerance:
                    break
                x_overlap = min(first[2], second[2]) - max(first[0], second[0])
                y_overlap = min(first[3], second[3]) - max(first[1], second[1])
                if x_overlap > tolerance and y_overlap > tolerance:
                    raise PdfVerificationError(
                        "PDF text boxes overlap on page "
                        f"{page_number}: {first[4]} <> {second[4]}"
                    )


def run_tool(command: Sequence[str]) -> str:
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise PdfVerificationError(f"Required PDF tool is missing: {command[0]}") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        raise PdfVerificationError(
            f"PDF tool failed ({command[0]}): {detail or exc.returncode}"
        ) from exc
    return result.stdout


def verify_pdf(
    pdf_path: Path,
    *,
    required_text: Sequence[str],
    font_fragment: str,
    summary_titles: Sequence[str] = (),
    required_body_text: Sequence[str] = (),
    toc_heading: str = "목차",
) -> dict[str, int | str]:
    if not pdf_path.is_file():
        raise PdfVerificationError(f"PDF file does not exist: {pdf_path}")

    page_count = parse_page_count(run_tool(("pdfinfo", str(pdf_path))))
    text = run_tool(("pdftotext", "-layout", str(pdf_path), "-"))
    verify_extracted_text(text, required_text)
    if required_body_text and not summary_titles:
        raise PdfVerificationError("PDF body verification requires SUMMARY entries")
    toc_pages: tuple[int, int] | None = None
    if summary_titles:
        body_text, toc_pages = verify_toc_entries(
            text,
            summary_titles,
            toc_heading=toc_heading,
        )
        verify_body_text(body_text, required_body_text)
    bbox_output = run_tool(("pdftotext", "-bbox-layout", str(pdf_path), "-"))
    verify_page_geometry(bbox_output)
    fonts = run_tool(("pdffonts", str(pdf_path)))
    verify_font_embedding(fonts, font_fragment)
    return {
        "pages": page_count,
        "hangul": len(re.findall(r"[가-힣]", text)),
        "font": font_fragment,
        "toc_entries": len(summary_titles),
        "toc_pages": (
            ""
            if toc_pages is None
            else str(toc_pages[0])
            if toc_pages[0] == toc_pages[1]
            else f"{toc_pages[0]}-{toc_pages[1]}"
        ),
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify PDF pages, Korean text extraction, and embedded fonts."
    )
    parser.add_argument("pdf", type=Path, help="PDF file to verify")
    parser.add_argument(
        "--contains",
        action="append",
        default=[],
        help="Required text phrase; repeat for multiple phrases",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        help="SUMMARY.md whose entries must all appear before the PDF body",
    )
    parser.add_argument(
        "--body-contains",
        action="append",
        default=[],
        help="Required body-only phrase; repeat for multiple phrases and use with --summary",
    )
    parser.add_argument(
        "--toc-heading",
        default="목차",
        help="Expected localized PDF table-of-contents heading",
    )
    parser.add_argument(
        "--font",
        default="NotoSerifCJKkr",
        help="Required embedded font name fragment",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        summary_titles = read_summary_titles(args.summary) if args.summary else ()
        result = verify_pdf(
            args.pdf,
            required_text=tuple(args.contains),
            font_fragment=args.font,
            summary_titles=summary_titles,
            required_body_text=tuple(args.body_contains),
            toc_heading=args.toc_heading,
        )
    except PdfVerificationError as exc:
        print(f"PDF verification failed: {exc}")
        return 1
    toc_page_detail = (
        f" on pages {result['toc_pages']}" if result["toc_pages"] else ""
    )
    print(
        f"Verified {args.pdf}: {result['pages']} pages, "
        f"{result['hangul']} Hangul characters, "
        f"{result['toc_entries']} TOC entries{toc_page_detail}, "
        f"font {result['font']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
