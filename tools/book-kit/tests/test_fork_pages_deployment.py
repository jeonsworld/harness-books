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


class ForkPagesWorkflowTest(TestCase):
    def test_workflow_is_branch_scoped_and_project_site_aware(self):
        workflow_path = REPO_ROOT / ".github/workflows/github-pages-fork.yml"
        self.assertTrue(workflow_path.is_file(), "fork Pages workflow is missing")
        workflow = workflow_path.read_text(encoding="utf-8")

        required_fragments = (
            "name: Deploy Fork GitHub Pages",
            "- feature/fork-pages-deployment",
            "workflow_dispatch:",
            "pages: write",
            "id-token: write",
            "group: fork-github-pages",
            "SITE_URL: https://jeonsworld.github.io/harness-books",
            'CUSTOM_DOMAIN: ""',
            "REPOSITORY_URL: https://github.com/jeonsworld/harness-books",
            "test ! -e dist/CNAME",
            "https://jeonsworld.github.io/harness-books/ko/",
            "dist/ko/book1-claude-code/exported/book1-claude-code-ko.pdf",
            "dist/ko/book2-comparing/exported/book2-comparing-ko.pdf",
            "actions/upload-pages-artifact@v4",
            "actions/deploy-pages@v4",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, workflow)
