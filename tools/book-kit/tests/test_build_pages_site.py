import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

from _loader import load_module

pages = load_module("build_pages_site")


def sample_books(locale: str) -> list[dict[str, object]]:
    prefix = "" if locale == "zh-Hans" else locale
    return [
        {
            "slug": "book1-claude-code",
            "locale": locale,
            "locale_prefix": prefix,
            "title": "Harness Engineering",
            "description": "Harness engineering guide",
            "cover": "book1-claude-code/assets/cover.svg",
            "kicker": "Runtime Discipline",
            "lede": "A guide to runtime discipline.",
            "summary": "A practical summary.",
            "facts": ("Control Plane", "Query Loop"),
            "pdf_path": "exported/book1.pdf",
        }
    ]


def run_locale_switch_script(pathname: str) -> str | None:
    script = pages.LOCALE_SWITCH_SCRIPT.removeprefix("<script>").removesuffix(
        "</script>"
    )
    browser_stub = """
const pathname = %s;
let redirectTarget = null;
globalThis.window = {
  localStorage: {
    getItem: function () { return null; },
    setItem: function () {}
  },
  location: {
    pathname: pathname,
    replace: function (target) { redirectTarget = target; }
  }
};
Object.defineProperty(globalThis, "navigator", {
  value: { languages: ["ko-KR"], language: "ko-KR" },
  configurable: true
});
globalThis.document = {
  addEventListener: function () {},
  documentElement: {
    hasAttribute: function (name) { return name === "data-hb-autodetect"; },
    getAttribute: function (name) {
      return name === "data-locale" ? "zh-Hans" : null;
    }
  }
};
%s
process.stdout.write(JSON.stringify({ redirectTarget: redirectTarget }));
""" % (json.dumps(pathname), script)
    completed = subprocess.run(
        ("node", "-e", browser_stub),
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)["redirectTarget"]


class KoreanSiteLocaleTest(TestCase):
    def test_korean_locale_is_registered(self):
        self.assertEqual(pages.locale_prefix("ko"), "ko")
        self.assertEqual(pages.locale_name("ko"), "한국어")

    def test_path_detection_supports_korean(self):
        self.assertEqual(pages.detect_locale_from_path("ko/book1-claude-code/"), "ko")

    def test_localized_target_keeps_current_chapter(self):
        self.assertEqual(
            pages.localized_book_target(
                "book1-claude-code", "chapter-03-query-loop-heartbeat.html", "ko"
            ),
            "ko/book1-claude-code/chapter-03-query-loop-heartbeat.html",
        )

    def test_korean_strings_are_explicit(self):
        strings = pages.locale_config("ko")
        self.assertEqual(strings["root_lang"], "ko")
        self.assertEqual(strings["download_pdf_label"], "PDF 다운로드")
        self.assertEqual(strings["read_online_label"], "온라인으로 읽기")
        self.assertEqual(strings["agentway_url"], "https://agentway.dev")
        self.assertEqual(strings["chapter_navigation_aria"], "장 이동")
        self.assertEqual(strings["official_books_aria"], "공식 도서")
        self.assertEqual(strings["harness_guide_aria"], "Harness engineering 안내")
        self.assertEqual(strings["preview_label"], "미리보기")
        self.assertEqual(
            strings["og_home_title"],
            "Harness Engineering으로 들어가는 두 가지 읽기 경로",
        )
        self.assertEqual(
            set(strings),
            set(pages.locale_config("zh-Hans")),
        )

    def test_korean_readme_uses_live_agentway_route(self):
        repo_root = Path(__file__).resolve().parents[3]
        readme = (repo_root / "README.ko.md").read_text(encoding="utf-8")

        self.assertNotIn("https://agentway.dev/ko", readme)
        self.assertIn("https://agentway.dev", readme)

    def test_unknown_locale_fails(self):
        with self.assertRaisesRegex(KeyError, "unsupported locale"):
            pages.locale_config("fr")

    def test_unknown_locale_helpers_fail(self):
        for helper in (
            pages.locale_prefix,
            pages.locale_name,
            pages.locale_code_to_prefix,
        ):
            with self.subTest(helper=helper.__name__):
                with self.assertRaisesRegex(KeyError, "unsupported locale"):
                    helper("fr")

    def test_generated_korean_index_has_copy_and_three_locale_links(self):
        html = pages.make_index_html(
            sample_books("ko"), "https://github.com/wquguru/harness-books", "ko"
        )

        self.assertIn('data-locale="ko"', html)
        self.assertTrue("PDF 다운로드" in html, "Korean PDF label is missing")
        self.assertTrue("온라인으로 읽기" in html, "Korean reader label is missing")
        self.assertTrue("AgentWay 살펴보기" in html, "Korean CTA label is missing")
        self.assertIn('href="https://agentway.dev"', html)
        self.assertIn('aria-label="공식 도서"', html)
        self.assertIn('aria-label="Harness engineering 안내"', html)
        self.assertNotIn('aria-label="Official books"', html)
        self.assertEqual(html.count("data-hb-locale="), 3)

    def test_korean_cta_uses_live_home_and_pricing_routes(self):
        cta = pages.build_agentway_cta(sample_books("ko")[0], "ko")

        self.assertIn('href="https://agentway.dev"', cta)
        self.assertIn('href="https://agentway.dev/pricing"', cta)
        self.assertNotIn("https://agentway.dev/ko", cta)

    def test_korean_font_fallback_is_scoped_without_chinese_regression(self):
        for css in (pages.BOOK_SWITCHER_CSS, pages.SITE_INDEX_CSS):
            base_css, korean_css = css.split('html[lang="ko"]', 1)
            self.assertNotIn('"Noto Serif KR"', base_css)
            self.assertIn('"Noto Serif SC"', base_css)
            self.assertIn('"Noto Serif KR"', korean_css)
            self.assertLess(
                korean_css.index('"Noto Serif KR"'),
                korean_css.index('"Noto Serif SC"'),
            )

        korean_og = pages.build_og_svg(
            eyebrow="Harness Books",
            title="한국어 제목",
            subtitle="한국어 부제",
            footer="한국어판",
            locale="ko",
        )
        chinese_og = pages.build_og_svg(
            eyebrow="Harness Books",
            title="中文标题",
            subtitle="中文副标题",
            footer="中文版",
            locale="zh-Hans",
        )
        self.assertIn("Noto Serif KR", korean_og)
        self.assertNotIn("Noto Serif KR", chinese_og)
        self.assertIn("Noto Serif SC", chinese_og)

    def test_inline_pager_uses_korean_accessible_label(self):
        html = (
            '<a href="next.html" class="navigation navigation-next" '
            'aria-label="Next page: 다음 장"></a>'
        )
        pager = pages.build_inline_pager(html, "ko")
        self.assertIn('aria-label="장 이동"', pager)
        self.assertNotIn('aria-label="Chapter navigation"', pager)

    def test_honkit_chrome_is_localized_for_korean_reader(self):
        html = """
        <h1 class="search-results-title"><span class='search-results-count'></span> results matching "<span class='search-query'></span>"</h1>
        <h1 class="search-results-title">No results matching "<span class='search-query'></span>"</h1>
        <a class="navigation navigation-prev" aria-label="Previous page: 이전 장"></a>
        <a class="navigation navigation-next" aria-label="Next page: 다음 장"></a>
        """

        localized = pages.localize_honkit_chrome(html, "ko")

        self.assertIn(
            '"<span class=\'search-query\'></span>" 검색 결과 '
            "<span class='search-results-count'></span>개",
            localized,
        )
        self.assertIn(
            '"<span class=\'search-query\'></span>" 검색 결과가 없습니다',
            localized,
        )
        self.assertIn('aria-label="이전 페이지: 이전 장"', localized)
        self.assertIn('aria-label="다음 페이지: 다음 장"', localized)
        self.assertNotIn("results matching", localized)
        self.assertNotIn("Previous page:", localized)
        self.assertNotIn("Next page:", localized)

    def test_existing_locale_honkit_chrome_is_unchanged(self):
        html = """
        <h1 class="search-results-title"><span class='search-results-count'></span> results matching "<span class='search-query'></span>"</h1>
        <a class="navigation navigation-prev" aria-label="Previous page: 이전 장"></a>
        """

        for locale in ("zh-Hans", "en"):
            with self.subTest(locale=locale):
                self.assertEqual(pages.localize_honkit_chrome(html, locale), html)

    def test_browser_detection_includes_korean_before_other_locales(self):
        script = pages.LOCALE_SWITCH_SCRIPT
        korean = 'if (value.indexOf("ko") === 0) return "ko";'
        chinese = 'if (value.indexOf("zh") === 0) return "zh-Hans";'
        english = 'if (value.indexOf("en") === 0) return "en";'

        self.assertIn(korean, script)
        self.assertLess(script.index(korean), script.index(chinese))
        self.assertLess(script.index(chinese), script.index(english))
        self.assertIn('"ko": "ko"', script)
        self.assertNotIn('preferredLocale === "en"', script)

    def test_browser_locale_autodetection_preserves_current_site_root(self):
        expected_redirects = {
            "/": "/ko/",
            "/harness-books/": "/harness-books/ko/",
            "/harness-books/index.html": "/harness-books/ko/",
        }

        for pathname, expected_redirect in expected_redirects.items():
            with self.subTest(pathname=pathname):
                self.assertEqual(
                    run_locale_switch_script(pathname),
                    expected_redirect,
                )


class HonkitOutputTest(TestCase):
    def test_korean_locale_never_falls_back_to_root_build(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir) / "book1-claude-code"
            root_build = book_dir / "_book"
            root_build.mkdir(parents=True)
            (root_build / "index.html").write_text("Chinese", encoding="utf-8")

            self.assertEqual(pages.ensure_honkit_output(book_dir, "zh-Hans"), root_build)
            self.assertEqual(pages.ensure_honkit_output(book_dir, "en"), root_build)
            with self.assertRaisesRegex(SystemExit, "Missing Honkit output.*ko"):
                pages.ensure_honkit_output(book_dir, "ko")

    def test_non_default_locale_uses_its_own_build(self):
        with TemporaryDirectory() as temp_dir:
            book_dir = Path(temp_dir) / "book1-claude-code"
            korean_build = book_dir / "_book" / "ko"
            korean_build.mkdir(parents=True)
            (korean_build / "index.html").write_text("Korean", encoding="utf-8")

            self.assertEqual(pages.ensure_honkit_output(book_dir, "ko"), korean_build)


class BookOutputTest(TestCase):
    def test_existing_locales_keep_legacy_exported_payload(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            root_build = book_dir / "_book"
            root_build.mkdir(parents=True)
            (root_build / "index.html").write_text("Chinese", encoding="utf-8")
            exported_dir = book_dir / "exported"
            exported_dir.mkdir()
            for name in (
                "book.pdf",
                "book-en.pdf",
                "book-print.html",
                "book-en-print.html",
                "book-ko.pdf",
                "book-ko-print.html",
            ):
                (exported_dir / name).write_text(name, encoding="utf-8")

            target_dir = root / "dist" / book_dir.name
            pages.copy_book_output(
                book_dir,
                target_dir,
                "zh-Hans",
                "exported/book.pdf",
            )

            published = sorted(
                path.name
                for path in (target_dir / "exported").iterdir()
                if path.is_file()
            )
            self.assertEqual(
                published,
                [
                    "book-en-print.html",
                    "book-en.pdf",
                    "book-print.html",
                    "book.pdf",
                ],
            )

    def test_exported_print_html_stays_unchanged_through_reader_pipeline(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            root_build = book_dir / "_book"
            root_build.mkdir(parents=True)
            (root_build / "index.html").write_text(
                '<html><head><title>Reader</title>'
                '<meta name="description" content="reader"></head>'
                '<body><div class="book honkit-cloak"></div></body></html>',
                encoding="utf-8",
            )
            exported_dir = book_dir / "exported"
            exported_dir.mkdir()
            print_payload = (
                '<html><head><title>Print artifact</title>'
                '<meta name="description" content="print"></head>'
                '<body><main>preserved print payload</main></body></html>'
            )
            (exported_dir / "book-print.html").write_text(
                print_payload,
                encoding="utf-8",
            )

            dist_dir = root / "dist"
            target_dir = dist_dir / book_dir.name
            books = sample_books("zh-Hans")
            book = books[0]
            pages.copy_book_output(book_dir, target_dir, "zh-Hans")
            pages.inject_switcher(
                target_dir,
                book["slug"],
                books,
                "https://github.com/wquguru/harness-books",
                "zh-Hans",
            )
            pages.inject_agentway_cta(target_dir, book, "zh-Hans")
            pages.sync_page_titles(target_dir, book)
            pages.inject_book_social_meta(
                target_dir,
                book,
                "https://harness-books.agentway.dev",
                dist_dir,
            )

            published_print = target_dir / "exported" / "book-print.html"
            published_html = published_print.read_text(encoding="utf-8")
            self.assertEqual(published_html, print_payload)
            self.assertNotIn("hb-site-switcher", published_html)
            self.assertNotIn('data-hb-locale="ko"', published_html)
            self.assertIn(
                "hb-site-switcher",
                (target_dir / "index.html").read_text(encoding="utf-8"),
            )

    def test_existing_locales_exclude_korean_only_assets(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            root_build = book_dir / "_book"
            root_build.mkdir(parents=True)
            (root_build / "index.html").write_text("Chinese", encoding="utf-8")

            assets_dir = book_dir / "assets"
            assets_dir.mkdir()
            (assets_dir / "cover.svg").write_text("default", encoding="utf-8")
            (assets_dir / "cover-ko.svg").write_text("korean", encoding="utf-8")

            diagrams_dir = book_dir / "diagrams"
            diagrams_dir.mkdir()
            (diagrams_dir / "flow.png").write_text("default", encoding="utf-8")
            (diagrams_dir / "flow-ko.png").write_text("korean", encoding="utf-8")

            target_dir = root / "dist" / book_dir.name
            pages.copy_book_output(book_dir, target_dir, "zh-Hans")

            self.assertTrue((target_dir / "assets" / "cover.svg").is_file())
            self.assertFalse((target_dir / "assets" / "cover-ko.svg").exists())
            self.assertTrue((target_dir / "diagrams" / "flow.png").is_file())
            self.assertFalse((target_dir / "diagrams" / "flow-ko.png").exists())

    def test_existing_locale_keeps_legacy_payload_without_declared_pdf(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            root_build = book_dir / "_book"
            root_build.mkdir(parents=True)
            (root_build / "index.html").write_text("Chinese", encoding="utf-8")
            exported_dir = book_dir / "exported"
            exported_dir.mkdir()
            (exported_dir / "book.pdf").write_text("legacy", encoding="utf-8")

            target_dir = root / "dist" / book_dir.name
            pages.copy_book_output(
                book_dir,
                target_dir,
                "zh-Hans",
                "exported/missing.pdf",
            )

            self.assertTrue((target_dir / "exported" / "book.pdf").is_file())

    def test_only_declared_locale_pdf_is_published(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            korean_build = book_dir / "_book" / "ko"
            korean_build.mkdir(parents=True)
            (korean_build / "index.html").write_text("Korean", encoding="utf-8")
            exported_dir = book_dir / "exported"
            exported_dir.mkdir()
            for name in (
                "book.pdf",
                "book-en.pdf",
                "book-ko.pdf",
                "book-ko-print.html",
            ):
                (exported_dir / name).write_text(name, encoding="utf-8")

            target_dir = root / "dist" / "ko" / book_dir.name
            pages.copy_book_output(
                book_dir,
                target_dir,
                "ko",
                "exported/book-ko.pdf",
            )

            published = sorted(
                path.relative_to(target_dir).as_posix()
                for path in target_dir.rglob("*")
                if path.is_file()
            )
            self.assertEqual(
                published,
                ["exported/book-ko.pdf", "index.html"],
            )

    def test_missing_declared_pdf_fails_pages_build(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            korean_build = book_dir / "_book" / "ko"
            korean_build.mkdir(parents=True)
            (korean_build / "index.html").write_text("Korean", encoding="utf-8")

            with self.assertRaisesRegex(SystemExit, "Missing PDF output"):
                pages.copy_book_output(
                    book_dir,
                    root / "dist" / "ko" / book_dir.name,
                    "ko",
                    "exported/book-ko.pdf",
                )

    def test_pdf_path_must_stay_inside_exported_directory(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            book_dir = root / "book1-claude-code"
            korean_build = book_dir / "_book" / "ko"
            korean_build.mkdir(parents=True)
            (korean_build / "index.html").write_text("Korean", encoding="utf-8")
            (book_dir / "outside.pdf").write_text("outside", encoding="utf-8")

            with self.assertRaisesRegex(SystemExit, "Invalid PDF output path"):
                pages.copy_book_output(
                    book_dir,
                    root / "dist" / "ko" / book_dir.name,
                    "ko",
                    "outside.pdf",
                )


class SocialMetadataTest(TestCase):
    def test_project_site_path_is_preserved_in_metadata_and_sitemap(self):
        site_url = "https://jeonsworld.github.io/harness-books"
        with TemporaryDirectory() as temp_dir:
            dist_dir = Path(temp_dir) / "dist"
            book = sample_books("ko")[0]
            pages.write_root_files(
                dist_dir,
                [book],
                site_url,
                "",
                "https://github.com/jeonsworld/harness-books",
                "ko",
            )
            publish_dir = dist_dir / "ko" / "book1-claude-code"
            publish_dir.mkdir(parents=True)
            (publish_dir / "index.html").write_text(
                '<html><head><title>한국어 reader</title>'
                '<meta name="description" content="old"></head><body></body></html>',
                encoding="utf-8",
            )

            pages.inject_book_social_meta(publish_dir, book, site_url, dist_dir)
            pages.write_sitemap(dist_dir, site_url)

            html = (publish_dir / "index.html").read_text(encoding="utf-8")
            reader_url = f"{site_url}/ko/book1-claude-code/"
            self.assertIn(f'<link rel="canonical" href="{reader_url}">', html)
            self.assertIn(
                f'<meta property="og:url" content="{reader_url}">',
                html,
            )
            self.assertIn(f'"url": "{reader_url}"', html)
            self.assertIn(f'"item": "{site_url}/ko/"', html)
            for hreflang, url in (
                ("zh-Hans", f"{site_url}/book1-claude-code/"),
                ("en", f"{site_url}/en/book1-claude-code/"),
                ("ko", reader_url),
                ("x-default", f"{site_url}/book1-claude-code/"),
            ):
                self.assertIn(
                    f'<link rel="alternate" hreflang="{hreflang}" href="{url}">',
                    html,
                )

            sitemap = (dist_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn(f"<loc>{reader_url}</loc>", sitemap)
            self.assertNotIn("https://jeonsworld.github.io/ko/", html + sitemap)

    def test_existing_reader_locales_have_reciprocal_alternates(self):
        site_url = "https://harness-books.agentway.dev"
        expected_alternates = {
            "zh-Hans": f"{site_url}/book1-claude-code/chapter.html",
            "en": f"{site_url}/en/book1-claude-code/chapter.html",
            "ko": f"{site_url}/ko/book1-claude-code/chapter.html",
            "x-default": f"{site_url}/book1-claude-code/chapter.html",
        }
        for locale in ("zh-Hans", "en"):
            with self.subTest(locale=locale), TemporaryDirectory() as temp_dir:
                dist_dir = Path(temp_dir) / "dist"
                prefix = pages.locale_prefix(locale)
                publish_dir = (
                    dist_dir / prefix / "book1-claude-code"
                    if prefix
                    else dist_dir / "book1-claude-code"
                )
                publish_dir.mkdir(parents=True)
                chapter = publish_dir / "chapter.html"
                chapter.write_text(
                    '<html><head><title>Existing chapter</title>'
                    '<meta name="description" content="old"></head></html>',
                    encoding="utf-8",
                )

                pages.inject_book_social_meta(
                    publish_dir,
                    sample_books(locale)[0],
                    site_url,
                    dist_dir,
                )

                html = chapter.read_text(encoding="utf-8")
                self.assertIn(
                    f'<link rel="canonical" href="{expected_alternates[locale]}">',
                    html,
                )
                self.assertEqual(html.count('rel="alternate"'), 4)
                for hreflang, url in expected_alternates.items():
                    self.assertIn(
                        f'<link rel="alternate" hreflang="{hreflang}" '
                        f'href="{url}">',
                        html,
                    )
                self.assertIn(
                    f"{site_url}/og/book1-claude-code/chapter.svg",
                    html,
                )
                self.assertTrue(
                    (
                        dist_dir / "og" / "book1-claude-code" / "chapter.svg"
                    ).is_file()
                )

    def test_existing_home_locales_have_reciprocal_alternates_without_aria_regression(self):
        site_url = "https://harness-books.agentway.dev"
        expected_alternates = {
            "zh-Hans": f"{site_url}/",
            "en": f"{site_url}/en/",
            "ko": f"{site_url}/ko/",
            "x-default": f"{site_url}/",
        }
        for locale in ("zh-Hans", "en"):
            with self.subTest(locale=locale), TemporaryDirectory() as temp_dir:
                dist_dir = Path(temp_dir) / "dist"
                pages.write_root_files(
                    dist_dir,
                    sample_books(locale),
                    site_url,
                    "",
                    "https://github.com/wquguru/harness-books",
                    locale,
                )

                prefix = pages.locale_prefix(locale)
                index_path = (
                    dist_dir / prefix / "index.html"
                    if prefix
                    else dist_dir / "index.html"
                )
                html = index_path.read_text(encoding="utf-8")
                self.assertIn('aria-label="Official books"', html)
                self.assertIn('aria-label="Harness engineering guide"', html)
                self.assertIn(
                    f'<link rel="canonical" href="{expected_alternates[locale]}">',
                    html,
                )
                self.assertEqual(html.count('rel="alternate"'), 4)
                for hreflang, url in expected_alternates.items():
                    self.assertIn(
                        f'<link rel="alternate" hreflang="{hreflang}" '
                        f'href="{url}">',
                        html,
                    )
                self.assertIn(
                    '<meta property="og:image:alt" content="Harness Books preview">',
                    html,
                )

    def test_existing_reader_keeps_legacy_accessibility_labels(self):
        book = sample_books("zh-Hans")[0]
        cta = pages.build_agentway_cta(book, "zh-Hans")
        pager = pages.build_inline_pager(
            '<a href="next.html" class="navigation navigation-next" '
            'aria-label="Next page: 下一章"></a>',
            "zh-Hans",
        )
        index_html = pages.make_index_html(
            [book], "https://github.com/wquguru/harness-books", "zh-Hans"
        )

        self.assertIn('aria-label="Further Reading"', cta)
        self.assertIn('aria-label="Chapter navigation"', pager)
        self.assertIn('aria-label="Official books"', index_html)
        self.assertIn('aria-label="Harness engineering guide"', index_html)

    def test_existing_social_tags_are_upserted_with_alternates(self):
        with TemporaryDirectory() as temp_dir:
            dist_dir = Path(temp_dir) / "dist"
            publish_dir = dist_dir / "ko" / "book1-claude-code"
            publish_dir.mkdir(parents=True)
            chapter = publish_dir / "chapter.html"
            chapter.write_text(
                '<html><head><title>새 장</title>'
                '<meta name="description" content="old">'
                '<meta property="og:title" content="stale title">'
                '<meta name="twitter:title" content="stale title">'
                "</head><body></body></html>",
                encoding="utf-8",
            )

            pages.inject_book_social_meta(
                publish_dir,
                sample_books("ko")[0],
                "https://harness-books.agentway.dev",
                dist_dir,
            )

            html = chapter.read_text(encoding="utf-8")
            self.assertEqual(html.count('rel="canonical"'), 1)
            self.assertEqual(html.count('rel="alternate"'), 4)
            self.assertEqual(html.count('property="og:title"'), 1)
            self.assertIn('<meta property="og:title" content="새 장">', html)
            self.assertNotIn("stale title", html)

    def test_nested_indexes_have_directory_urls_and_distinct_og_paths(self):
        with TemporaryDirectory() as temp_dir:
            dist_dir = Path(temp_dir) / "dist"
            publish_dir = dist_dir / "ko" / "book1-claude-code"
            for section in ("part-a", "part-b"):
                section_dir = publish_dir / section
                section_dir.mkdir(parents=True)
                (section_dir / "index.html").write_text(
                    f'<html><head><title>{section}</title>'
                    '<meta name="description" content="old"></head></html>',
                    encoding="utf-8",
                )

            pages.inject_book_social_meta(
                publish_dir,
                sample_books("ko")[0],
                "https://harness-books.agentway.dev",
                dist_dir,
            )

            for section in ("part-a", "part-b"):
                html = (publish_dir / section / "index.html").read_text(
                    encoding="utf-8"
                )
                canonical = (
                    "https://harness-books.agentway.dev/ko/book1-claude-code/"
                    f"{section}/"
                )
                self.assertIn(f'<link rel="canonical" href="{canonical}">', html)
                for hreflang, prefix in (
                    ("zh-Hans", ""),
                    ("en", "en/"),
                    ("ko", "ko/"),
                    ("x-default", ""),
                ):
                    alternate = (
                        "https://harness-books.agentway.dev/"
                        f"{prefix}book1-claude-code/{section}/"
                    )
                    self.assertIn(
                        f'<link rel="alternate" hreflang="{hreflang}" '
                        f'href="{alternate}">',
                        html,
                    )
                self.assertTrue(
                    (
                        dist_dir
                        / "og"
                        / "ko"
                        / "book1-claude-code"
                        / section
                        / "index.svg"
                    ).is_file()
                )

    def test_reader_uses_locale_safe_og_path_and_route_alternates(self):
        with TemporaryDirectory() as temp_dir:
            dist_dir = Path(temp_dir) / "dist"
            publish_dir = dist_dir / "ko" / "book1-claude-code"
            publish_dir.mkdir(parents=True)
            chapter = publish_dir / "chapter-03-query-loop-heartbeat.html"
            chapter.write_text(
                '<html><head><title>제3장 Query Loop</title>'
                '<meta name="description" content="old"></head><body></body></html>',
                encoding="utf-8",
            )
            book = sample_books("ko")[0]

            pages.inject_book_social_meta(
                publish_dir,
                book,
                "https://harness-books.agentway.dev",
                dist_dir,
            )

            html = chapter.read_text(encoding="utf-8")
            expected_links = (
                (
                    "zh-Hans",
                    "https://harness-books.agentway.dev/book1-claude-code/"
                    "chapter-03-query-loop-heartbeat.html",
                ),
                (
                    "en",
                    "https://harness-books.agentway.dev/en/book1-claude-code/"
                    "chapter-03-query-loop-heartbeat.html",
                ),
                (
                    "ko",
                    "https://harness-books.agentway.dev/ko/book1-claude-code/"
                    "chapter-03-query-loop-heartbeat.html",
                ),
                (
                    "x-default",
                    "https://harness-books.agentway.dev/book1-claude-code/"
                    "chapter-03-query-loop-heartbeat.html",
                ),
            )
            for hreflang, url in expected_links:
                expected = (
                    f'<link rel="alternate" hreflang="{hreflang}" href="{url}">'
                )
                self.assertTrue(expected in html, f"missing reader alternate: {expected}")
            self.assertIn(
                '"position": 1, "name": "Harness Books", '
                '"item": "https://harness-books.agentway.dev/ko/"',
                html,
            )
            self.assertTrue(
                (
                    dist_dir
                    / "og"
                    / "ko"
                    / "book1-claude-code"
                    / "chapter-03-query-loop-heartbeat.svg"
                ).is_file()
            )

    def test_korean_home_has_canonical_and_all_locale_alternates(self):
        with TemporaryDirectory() as temp_dir:
            dist_dir = Path(temp_dir) / "dist"
            pages.write_root_files(
                dist_dir,
                sample_books("ko"),
                "https://harness-books.agentway.dev",
                "",
                "https://github.com/wquguru/harness-books",
                "ko",
            )

            html = (dist_dir / "ko" / "index.html").read_text(encoding="utf-8")
            self.assertIn(
                '<link rel="canonical" href="https://harness-books.agentway.dev/ko/">',
                html,
            )
            self.assertTrue((dist_dir / "og" / "ko" / "site-home.svg").is_file())
            self.assertIn(
                "https://harness-books.agentway.dev/og/ko/site-home.svg",
                html,
            )
            for hreflang, url in (
                ("zh-Hans", "https://harness-books.agentway.dev/"),
                ("en", "https://harness-books.agentway.dev/en/"),
                ("ko", "https://harness-books.agentway.dev/ko/"),
                ("x-default", "https://harness-books.agentway.dev/"),
            ):
                expected = (
                    f'<link rel="alternate" hreflang="{hreflang}" href="{url}">'
                )
                self.assertTrue(expected in html, f"missing home alternate: {expected}")
