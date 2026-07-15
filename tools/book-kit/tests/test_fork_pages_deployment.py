import re
from html.parser import HTMLParser
from pathlib import Path
from unittest import TestCase


REPO_ROOT = Path(__file__).resolve().parents[3]
FORK_PAGES_URL = "https://jeonsworld.github.io/harness-books"
UPSTREAM_KOREAN_URL = "https://harness-books.agentway.dev/ko/"


class HtmlLinkTargetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets: set[str] = set()

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag.lower() != "a":
            return
        for name, value in attrs:
            if name.lower() == "href" and value is not None:
                self.targets.add(value)


def extract_markdown_link_targets(content: str) -> set[str]:
    targets = set(re.findall(r"<(https?://[^<>\s]+)>", content))
    cursor = 0
    while cursor < len(content):
        opening = content.find("[", cursor)
        if opening == -1:
            break
        if opening > 0 and content[opening - 1] == "!":
            cursor = opening + 1
            continue

        depth = 1
        closing = opening + 1
        while closing < len(content) and depth:
            if content[closing] == "\\":
                closing += 2
                continue
            if content[closing] == "[":
                depth += 1
            elif content[closing] == "]":
                depth -= 1
            closing += 1
        if depth or closing >= len(content) or content[closing] != "(":
            cursor = opening + 1
            continue

        destination = closing + 1
        while destination < len(content) and content[destination] in " \t":
            destination += 1
        if destination >= len(content):
            break

        if content[destination] == "<":
            destination += 1
            end = content.find(">", destination)
        else:
            end = destination
            parenthesis_depth = 0
            while end < len(content):
                if content[end] == "\\":
                    end += 2
                    continue
                if content[end] == "(":
                    parenthesis_depth += 1
                elif content[end] == ")":
                    if parenthesis_depth == 0:
                        break
                    parenthesis_depth -= 1
                elif content[end].isspace() and parenthesis_depth == 0:
                    break
                end += 1

        if end != -1 and end > destination:
            targets.add(content[destination:end])
        cursor = closing + 1
    return targets


def extract_link_targets(content: str) -> set[str]:
    parser = HtmlLinkTargetParser()
    parser.feed(content)
    return extract_markdown_link_targets(content) | parser.targets


def extract_top_level_block(document: str, key: str) -> str:
    lines = document.splitlines()
    header = f"{key}:"
    try:
        start = lines.index(header)
    except ValueError as error:
        raise AssertionError(f"missing top-level workflow block: {key}") from error

    block = [header]
    for line in lines[start + 1 :]:
        if line and not line[0].isspace():
            break
        block.append(line)
    return "\n".join(block).rstrip()


def extract_named_step(document: str, name: str) -> str:
    lines = document.splitlines()
    header = f"      - name: {name}"
    try:
        start = lines.index(header)
    except ValueError as error:
        raise AssertionError(f"missing workflow step: {name}") from error

    block = [header]
    for line in lines[start + 1 :]:
        if line.startswith("      - "):
            break
        if line and len(line) - len(line.lstrip()) < 8:
            break
        block.append(line)
    return "\n".join(block).rstrip()


class ForkPagesKoreanLinkTest(TestCase):
    def test_korean_distribution_links_use_fork_pages(self):
        expected_urls = {
            "README.ko.md": (
                f"{FORK_PAGES_URL}/ko/",
                f"{FORK_PAGES_URL}/ko/book1-claude-code/",
                f"{FORK_PAGES_URL}/ko/book1-claude-code/exported/book1-claude-code-ko.pdf",
                f"{FORK_PAGES_URL}/ko/book2-comparing/",
                f"{FORK_PAGES_URL}/ko/book2-comparing/exported/book2-comparing-ko.pdf",
            ),
            "book1-claude-code/locales/ko/preface.md": (
                f"{FORK_PAGES_URL}/ko/book1-claude-code/",
            ),
            "book2-comparing/locales/ko/preface.md": (
                f"{FORK_PAGES_URL}/ko/book2-comparing/",
            ),
        }

        for relative_path, urls in expected_urls.items():
            with self.subTest(path=relative_path):
                content = (REPO_ROOT / relative_path).read_text(encoding="utf-8")
                targets = extract_link_targets(content)
                distribution_targets = {
                    target
                    for target in targets
                    if target.startswith(UPSTREAM_KOREAN_URL)
                    or target.startswith(f"{FORK_PAGES_URL}/")
                }
                self.assertFalse(
                    any(
                        target.startswith(UPSTREAM_KOREAN_URL)
                        for target in distribution_targets
                    ),
                    f"upstream Korean target remains in {relative_path}",
                )
                for url in urls:
                    self.assertIn(url, distribution_targets)

    def test_display_text_and_image_sources_are_not_link_targets(self):
        displayed_url = f"{FORK_PAGES_URL}/ko/"
        content = (
            f"[{displayed_url}](https://example.com/markdown)\n"
            f'<a href="https://example.com/html">{displayed_url}</a>\n'
            f"![preview]({displayed_url})"
        )

        targets = extract_link_targets(content)

        self.assertNotIn(displayed_url, targets)
        self.assertEqual(
            targets,
            {"https://example.com/markdown", "https://example.com/html"},
        )


class ForkPagesWorkflowTest(TestCase):
    def setUp(self):
        workflow_path = REPO_ROOT / ".github/workflows/github-pages-fork.yml"
        self.assertTrue(workflow_path.is_file(), "fork Pages workflow is missing")
        self.workflow = workflow_path.read_text(encoding="utf-8")

    def test_workflow_trigger_and_top_level_contract_are_exact(self):
        self.assertTrue(self.workflow.startswith("name: Deploy Fork GitHub Pages\n"))
        self.assertEqual(
            extract_top_level_block(self.workflow, "on"),
            "\n".join(
                (
                    "on:",
                    "  push:",
                    "    branches:",
                    "      - feature/fork-pages-deployment",
                    "  workflow_dispatch:",
                )
            ),
        )
        self.assertEqual(
            extract_top_level_block(self.workflow, "permissions"),
            "\n".join(
                (
                    "permissions:",
                    "  contents: read",
                    "  pages: write",
                    "  id-token: write",
                )
            ),
        )
        self.assertEqual(
            extract_top_level_block(self.workflow, "concurrency"),
            "\n".join(
                (
                    "concurrency:",
                    "  group: fork-github-pages",
                    "  cancel-in-progress: true",
                )
            ),
        )

    def test_named_deployment_steps_keep_values_in_their_own_blocks(self):
        assemble_step = extract_named_step(self.workflow, "Assemble fork Pages site")
        self.assertIn(
            "        env:\n"
            "          SITE_URL: https://jeonsworld.github.io/harness-books\n"
            '          CUSTOM_DOMAIN: ""\n'
            "          REPOSITORY_URL: https://github.com/jeonsworld/harness-books",
            assemble_step,
        )
        self.assertIn(
            "        run: python3 tools/book-kit/build_pages_site.py",
            assemble_step,
        )

        upload_step = extract_named_step(self.workflow, "Upload Pages artifact")
        self.assertIn("        uses: actions/upload-pages-artifact@v4", upload_step)
        self.assertIn("        with:\n          path: dist", upload_step)

        deploy_step = extract_named_step(self.workflow, "Deploy to GitHub Pages")
        self.assertIn("        id: deployment", deploy_step)
        self.assertIn("        uses: actions/deploy-pages@v4", deploy_step)

    def test_verify_step_checks_artifacts_repository_and_domain_boundary(self):
        verify_step = extract_named_step(self.workflow, "Verify fork Pages payload")
        required_assertions = (
            "test -f dist/ko/book1-claude-code/exported/book1-claude-code-ko.pdf",
            "test -f dist/ko/book2-comparing/exported/book2-comparing-ko.pdf",
            "test ! -e dist/CNAME",
            "grep -F 'href=\"https://github.com/jeonsworld/harness-books\"' "
            "dist/ko/index.html",
        )
        for assertion in required_assertions:
            with self.subTest(assertion=assertion):
                self.assertIn(assertion, verify_step)

    def test_verify_step_checks_project_aware_reader_metadata(self):
        verify_step = extract_named_step(self.workflow, "Verify fork Pages payload")
        books = ("book1-claude-code", "book2-comparing")
        expected_alternates = (
            ("zh-Hans", ""),
            ("en", "en/"),
            ("ko", "ko/"),
            ("x-default", ""),
        )

        self.assertIn(
            "grep -F '<link rel=\"canonical\" "
            'href="https://jeonsworld.github.io/harness-books/ko/">\' '
            "dist/ko/index.html",
            verify_step,
        )
        for book in books:
            reader_path = f"dist/ko/{book}/index.html"
            reader_url = f"{FORK_PAGES_URL}/ko/{book}/"
            required_metadata_assertions = (
                "grep -F '<link rel=\"canonical\" "
                f'href="{reader_url}">\' {reader_path}',
                "grep -F '<meta property=\"og:url\" "
                f'content="{reader_url}">\' {reader_path}',
                f"grep -F '\"url\": \"{reader_url}\"' {reader_path}",
                f"grep -F '<url><loc>{reader_url}</loc></url>' dist/sitemap.xml",
            )
            for assertion in required_metadata_assertions:
                with self.subTest(book=book, assertion=assertion):
                    self.assertIn(assertion, verify_step)

            for hreflang, locale_prefix in expected_alternates:
                alternate_url = f"{FORK_PAGES_URL}/{locale_prefix}{book}/"
                assertion = (
                    "grep -F '<link rel=\"alternate\" "
                    f'hreflang="{hreflang}" href="{alternate_url}">\' '
                    f"{reader_path}"
                )
                with self.subTest(book=book, hreflang=hreflang):
                    self.assertIn(assertion, verify_step)

    def test_workflow_rejects_the_upstream_domain(self):
        self.assertNotIn("https://harness-books.agentway.dev", self.workflow)
