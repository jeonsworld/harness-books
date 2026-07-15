from pathlib import Path
from unittest import TestCase


REPO_ROOT = Path(__file__).resolve().parents[3]
FORK_PAGES_URL = "https://jeonsworld.github.io/harness-books"
UPSTREAM_KOREAN_URL = "https://harness-books.agentway.dev/ko/"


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
                self.assertNotIn(UPSTREAM_KOREAN_URL, content)
                for url in urls:
                    self.assertIn(url, content)
