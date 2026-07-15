#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import unquote

from book_meta import chapter_paths, load_meta, resolve_source_dir


MARKDOWN_LINK_RE = re.compile(
    r"(?P<image>!)?\[[^\]]*\]\(\s*(?P<target><[^>]+>|[^)\s]+)(?:\s+[^)]*)?\)"
)
FENCE_RE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})")
IGNORED_LINK_PREFIXES = ("http://", "https://", "mailto:", "#")
SHARED_SOURCE_DIRS = {"assets", "diagrams"}


def _display_path(book_dir: Path, path: Path) -> str:
    try:
        return path.relative_to(book_dir).as_posix()
    except ValueError:
        return path.as_posix()


def _normalize_posix_path(path: str) -> str:
    return posixpath.normpath(path.replace("\\", "/"))


def _summary_paths(source_dir: Path) -> tuple[list[str], list[str]]:
    paths = [_normalize_posix_path(path) for path in chapter_paths(source_dir)]
    duplicates = sorted(path for path, count in Counter(paths).items() if count > 1)
    return paths, duplicates


def _markdown_targets(text: str):
    fence_character: str | None = None
    fence_length = 0

    for line in text.splitlines():
        fence_match = FENCE_RE.match(line)
        if fence_match:
            fence = fence_match.group("fence")
            if fence_character is None:
                fence_character = fence[0]
                fence_length = len(fence)
            elif fence[0] == fence_character and len(fence) >= fence_length:
                fence_character = None
                fence_length = 0
            continue
        if fence_character is not None:
            continue

        for match in MARKDOWN_LINK_RE.finditer(line):
            target = match.group("target")
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            yield bool(match.group("image")), target


def _local_target_path(target: str) -> PurePosixPath | None:
    lowered = target.lower()
    if lowered.startswith(IGNORED_LINK_PREFIXES):
        return None

    path_text = unquote(target.split("#", 1)[0].split("?", 1)[0]).replace("\\", "/")
    if not path_text:
        return None
    return PurePosixPath(path_text)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _source_relative_target(
    source_root: Path,
    chapter_path: Path,
    target: PurePosixPath,
) -> PurePosixPath | None:
    target_text = target.as_posix()
    if target.is_absolute() or PureWindowsPath(target_text).is_absolute():
        return None

    chapter_parent = chapter_path.relative_to(source_root).parent.as_posix()
    normalized = _normalize_posix_path(posixpath.join(chapter_parent, target_text))
    if normalized == ".." or normalized.startswith("../"):
        return None
    return PurePosixPath(normalized)


def _validate_chapter_links(
    book_dir: Path,
    source_dir: Path,
    chapter_path: Path,
    text: str,
) -> list[str]:
    errors: list[str] = []
    chapter_label = _display_path(book_dir, chapter_path)
    source_root = source_dir.resolve()
    book_root = book_dir.resolve()

    for is_image, raw_target in _markdown_targets(text):
        target = _local_target_path(raw_target)
        if target is None:
            continue

        source_relative_target = _source_relative_target(source_root, chapter_path, target)
        if source_relative_target is None:
            link_kind = "image" if is_image else "link"
            errors.append(f"{chapter_label}: 존재하지 않는 {link_kind} '{raw_target}'")
            continue

        target_parts = source_relative_target.parts
        if target_parts and target_parts[0] in SHARED_SOURCE_DIRS:
            resolved = (book_dir / Path(*target_parts)).resolve()
            allowed_root = book_root
        else:
            resolved = (source_dir / Path(*target_parts)).resolve()
            allowed_root = source_root

        if not _is_within(resolved, allowed_root) or not resolved.is_file():
            link_kind = "image" if is_image else "link"
            errors.append(f"{chapter_label}: 존재하지 않는 {link_kind} '{raw_target}'")

    return errors


def _locale_markdown_paths(
    book_dir: Path,
    source_dir: Path,
    locale: str,
    chapter_list: list[str],
) -> list[str]:
    candidates = list(chapter_list)
    try:
        metadata = load_meta(book_dir, locale)
    except (SystemExit, ValueError, OSError, json.JSONDecodeError):
        metadata = {}

    readme_path = metadata.get("readme_path")
    if isinstance(readme_path, str) and readme_path.strip():
        candidates.append(readme_path)
    if (source_dir / "README.md").is_file():
        candidates.append("README.md")

    unique_candidates: dict[Path, str] = {}
    for candidate in candidates:
        resolved = (source_dir / candidate).resolve()
        unique_candidates.setdefault(resolved, candidate)
    return list(unique_candidates.values())


def _output_entries(book_dir: Path, locale: str) -> tuple[list[tuple[str, str, object]], list[str]]:
    entries: list[tuple[str, str, object]] = []
    errors: list[str] = []
    locale_names: list[str | None] = [None, locale]
    locales_dir = book_dir / "locales"
    if locales_dir.is_dir():
        locale_names.extend(
            path.name
            for path in sorted(locales_dir.iterdir(), key=lambda path: path.name)
            if path.is_dir() and path.name != locale and (path / "book.json").is_file()
        )

    for locale_name in locale_names:
        meta_path = (
            book_dir / "book.json"
            if locale_name is None
            else locales_dir / locale_name / "book.json"
        )
        meta_label = _display_path(book_dir, meta_path)
        try:
            meta = load_meta(book_dir, locale_name)
        except (SystemExit, ValueError, OSError, json.JSONDecodeError) as exc:
            errors.append(f"{meta_label}: metadata를 읽을 수 없음: {exc}")
            continue

        outputs = meta.get("outputs", {})
        if not isinstance(outputs, dict):
            errors.append(f"{meta_label}: outputs는 object여야 함")
            continue
        for output_name, output_path in sorted(outputs.items()):
            entries.append((meta_label, str(output_name), output_path))

    return entries, errors


def _validate_outputs(book_dir: Path, locale: str) -> list[str]:
    entries, errors = _output_entries(book_dir, locale)
    seen: dict[str, tuple[str, str]] = {}

    for meta_label, output_name, raw_path in entries:
        if not isinstance(raw_path, str) or not raw_path.strip():
            errors.append(
                f"{meta_label}: output '{output_name}'은 "
                "비어 있지 않은 문자열이어야 함"
            )
            continue

        path_text = raw_path.replace("\\", "/")
        output_path = PurePosixPath(path_text)
        parts = output_path.parts
        is_exported = (
            not output_path.is_absolute()
            and len(parts) > 1
            and parts[0] == "exported"
            and ".." not in parts
        )
        if not is_exported:
            errors.append(
                f"{meta_label}: output '{output_name}'은 "
                f"exported/ 아래에 있어야 함: {raw_path}"
            )
            continue

        normalized = output_path.as_posix()
        if normalized in seen:
            first_meta, first_name = seen[normalized]
            errors.append(
                f"{meta_label}: 중복 output '{normalized}' "
                f"({first_meta}:{first_name}, {meta_label}:{output_name})"
            )
        else:
            seen[normalized] = (meta_label, output_name)

    return errors


def validate_book_locale(book_dir: Path, locale: str) -> list[str]:
    book_dir = book_dir.resolve()
    errors: list[str] = []

    try:
        source_dir = resolve_source_dir(book_dir, locale)
    except (SystemExit, ValueError) as exc:
        return [f"{book_dir.as_posix()}: locale '{locale}'을 읽을 수 없음: {exc}"]

    try:
        root_paths, root_duplicates = _summary_paths(book_dir)
    except (SystemExit, OSError) as exc:
        return [f"{_display_path(book_dir, book_dir / 'SUMMARY.md')}: {exc}"]
    try:
        locale_paths, locale_duplicates = _summary_paths(source_dir)
    except (SystemExit, OSError) as exc:
        return [f"{_display_path(book_dir, source_dir / 'SUMMARY.md')}: {exc}"]

    root_summary = _display_path(book_dir, book_dir / "SUMMARY.md")
    locale_summary = _display_path(book_dir, source_dir / "SUMMARY.md")
    for duplicate in root_duplicates:
        errors.append(f"{root_summary}: 중복 SUMMARY target '{duplicate}'")
    for duplicate in locale_duplicates:
        errors.append(f"{locale_summary}: 중복 SUMMARY target '{duplicate}'")

    if root_paths != locale_paths:
        errors.append(
            f"{locale_summary}: 기본 locale과 목차 경로 또는 순서가 다름 "
            f"(source={root_paths}, locale={locale_paths})"
        )

    source_root = source_dir.resolve()
    markdown_paths = _locale_markdown_paths(book_dir, source_dir, locale, locale_paths)
    for relative_path in markdown_paths:
        chapter_path = (source_dir / relative_path).resolve()
        chapter_label = _display_path(book_dir, source_dir / relative_path)
        if not _is_within(chapter_path, source_root) or not chapter_path.is_file():
            errors.append(f"{chapter_label}: locale Markdown file이 존재하지 않음")
            continue
        try:
            text = chapter_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"{chapter_label}: chapter를 읽을 수 없음: {exc}")
            continue
        errors.extend(_validate_chapter_links(book_dir, source_dir, chapter_path, text))

    errors.extend(_validate_outputs(book_dir, locale))
    return sorted(errors)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Book locale source validation")
    parser.add_argument("book_dirs", nargs="+", type=Path)
    parser.add_argument("--locale", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    errors: list[str] = []
    for book_dir in args.book_dirs:
        errors.extend(validate_book_locale(book_dir, args.locale))

    for error in sorted(errors):
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
