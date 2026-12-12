"""Deterministic tests for TOHEŞAR curated-news rendering; no network or main writes."""
import copy
from datetime import date, timedelta
import json
from pathlib import Path
import tempfile
import unittest

from news_pipeline import (
    PublicationError, canonical_source, expected_html, render_pages,
    validate, render, select_front, editorial_today,
)


def fixture_item(identifier="new-porsche", title="새로운 자동차 소식", **changes):
    today = editorial_today().isoformat()
    item = {
        "id": identifier,
        "title": title,
        "published_at": today,
        "manufacturer": "Porsche",
        "topic": "design",
        "source": "Porsche Newsroom",
        "source_title": "Porsche model announcement",
        "url": f"https://newsroom.porsche.com/en/{identifier}",
        "summary": "제조사의 공식 발표를 바탕으로 정리한 한국어 자동차 소식입니다.",
        "image": None,
        "image_usage": "외부 보도 사진은 사용하지 않음",
        "status": "published",
        "fact_check_status": "verified",
        "verification": "공식 출처에서 내용과 날짜를 확인한 편집 기록",
        "registered_at": today,
        "verified_at": today,
    }
    item.update(changes)
    return item


FRONT = ('<!doctype html><html lang="ko"><head><title>Home</title></head>'
         '<body><main><div data-limit="1" class="news-list">'
         '<!-- NEWS:START --><!-- NEWS:END --></div>'
         '<p>원문 확인 2026.10.28 · 선별한 0건의 기록</p>'
         '<footer id="unchanged">Historic footer</footer></main></body></html>')
ARCHIVE = ('<!doctype html><html lang="ko"><head><title>News</title></head>'
           '<body><main><p id="news-count">0개의 기록</p>'
           '<div class="news-list"><!-- NEWS:START --><!-- NEWS:END --></div>'
           '</main></body></html>')


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        data = self.root / "journal/data"
        data.mkdir(parents=True)
        (self.root / "journal/news").mkdir()
        (self.root / "journal/index.html").write_text(FRONT, encoding="utf-8")
        (self.root / "journal/news/index.html").write_text(ARCHIVE, encoding="utf-8")
        self.save([fixture_item()])

    def tearDown(self):
        self.temp.cleanup()

    def save(self, items):
        (self.root / "journal/data/news.json").write_text(
            json.dumps({"schema_version": 1, "items": items}, ensure_ascii=False), encoding="utf-8"
        )

    def test_build_then_check_is_repeatable_and_preserves_non_news(self):
        entries = validate(self.root)
        self.assertEqual(render_pages(self.root, entries, check=False), 2)
        self.assertEqual(render_pages(self.root, entries, check=True), 0)
        self.assertEqual(render_pages(self.root, entries, check=False), 0)
        page = (self.root / "journal/index.html").read_text()
        self.assertIn('footer id="unchanged">Historic footer', page)
        self.assertIn("새로운 자동차 소식", page)

    def test_unreviewed_candidate_never_rendered(self):
        self.save([fixture_item(), fixture_item(
            "pending-news", "아직 검증되지 않은 소식",
            status="review", fact_check_status="pending",
        )])
        entries = validate(self.root)
        self.assertEqual(len(entries), 1)
        self.assertNotIn("pending-news", "".join(map(render, entries)))
        self.assertNotIn("아직 검증되지 않은 소식", expected_html(ARCHIVE, Path("journal/news/index.html"), entries))

    def test_published_unverified_is_blocked(self):
        self.save([fixture_item(fact_check_status="pending")])
        with self.assertRaisesRegex(PublicationError, "unverified"):
            validate(self.root)

    def test_duplicate_url_ignores_tracking_parameters(self):
        original = fixture_item()
        copy_item = fixture_item(
            "new-porsche-duplicate", "두 번째 제목",
            url=original["url"] + "?utm_source=tracking",
        )
        self.save([original, copy_item])
        with self.assertRaisesRegex(PublicationError, "Duplicate source"):
            validate(self.root)

    def test_title_duplicate_ignores_spaces_and_punctuation(self):
        self.save([fixture_item(), fixture_item("other", "새로운! 자동차 소식")])
        with self.assertRaisesRegex(PublicationError, "Duplicate news title"):
            validate(self.root)

    def test_blocks_private_and_non_https_sources(self):
        for url in ("http://newsroom.porsche.com/abc",
                    "https://localhost/latest",
                    "https://127.0.0.1/latest",
                    "https://newsroom.porsche.com@evil.test/a",
                    "https://newsroom.porsche.com:8080/a"):
            with self.subTest(url=url):
                self.save([fixture_item(url=url)])
                with self.assertRaises(PublicationError):
                    validate(self.root)

    def test_rejects_future_published_date(self):
        tomorrow = (editorial_today() + timedelta(days=1)).isoformat()
        self.save([fixture_item(published_at=tomorrow)])
        with self.assertRaisesRegex(PublicationError, "future date"):
            validate(self.root)

    def test_render_escapes_untrusted_display_fields(self):
        item = fixture_item(title='포르쉐 <script>alert("x")</script>',
                            summary='<img src=x onerror="alert(1)">')
        rendered = render(item)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<img", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("&lt;img", rendered)

    def test_fail_closed_if_one_page_loses_markers(self):
        news_file = self.root / "journal/news/index.html"
        news_file.write_text("<html><body>unexpected layout</body></html>")
        original = (self.root / "journal/index.html").read_bytes()
        with self.assertRaisesRegex(PublicationError, "markers"):
            render_pages(self.root, validate(self.root), check=False)
        self.assertEqual(original, (self.root / "journal/index.html").read_bytes())

    def test_check_detects_stale_html_without_writing(self):
        original = (self.root / "journal/index.html").read_bytes()
        with self.assertRaisesRegex(PublicationError, "out of sync"):
            render_pages(self.root, validate(self.root), check=True)
        self.assertEqual(original, (self.root / "journal/index.html").read_bytes())

    def test_cover_rebuilds_the_journal_in_place(self):
        front = self.root / "journal/index.html"
        front.write_text(
            '<body><header class="site-header"><a href="/journal/#design">Design</a></header>'
            '<main id="content">' + FRONT + '</main></body>', encoding="utf-8")
        cover = self.root / "index.html"
        cover.write_text(
            '<section id="cover">Opening</section><!-- COVER:JOURNAL:START -->'
            'old article<!-- COVER:JOURNAL:END -->', encoding="utf-8")
        self.save([fixture_item()])
        items = validate(self.root)
        render_pages(self.root, items, check=False)
        html = cover.read_text(encoding="utf-8")
        self.assertIn('Opening</section>', html)
        self.assertIn('href="#design"', html)
        self.assertIn(items[0]["title"], html)
        self.assertNotIn("old article", html)
        self.assertEqual(render_pages(self.root, items, check=True), 0)

    def test_home_uses_distinct_manufacturers(self):
        items = [fixture_item("a"), fixture_item("b"),
                 fixture_item("c", manufacturer="Ferrari")]
        self.assertEqual([i["id"] for i in select_front(items, 2)], ["a", "c"])

    def test_image_licence_required_for_a_published_news_image(self):
        self.save([fixture_item(image="/assets/unlicensed.jpg")])
        with self.assertRaisesRegex(PublicationError, "image rights"):
            validate(self.root)

    def test_bad_date_and_bad_id_are_blocked(self):
        self.save([fixture_item(id="Not A Slug")])
        with self.assertRaises(PublicationError):
            validate(self.root)

    def test_verified_stories_are_generated_and_manual_changes_are_detected(self):
        item = fixture_item(
            article_page=True, announcement_date=editorial_today().isoformat(),
            story_cover={"youtube": "MID3Vy8aL54", "caption": "제조사 공식 영상"},
            references={"official": {"label": "공식 발표", "url": "https://example.org/news/article"}},
            body_sections=[
                {"heading": "현장 발표", "text": "확인한 소식입니다.", "kind": "reporting", "sources": ["official"]},
                {"heading": "형태를 읽다", "text": "저널의 관찰입니다.", "kind": "analysis", "sources": ["official"]},
            ],
        )
        self.save([item])
        entries = validate(self.root)
        self.assertEqual(render_pages(self.root, entries, check=False), 3)
        article = self.root / "journal/news/new-porsche/index.html"
        original = article.read_text(encoding="utf-8")
        self.assertIn('/journal/news/story.css', original)
        self.assertLess(original.index('class="story-visual"'), original.index('class="story-lead"'))
        self.assertEqual(render_pages(self.root, entries, check=True), 0)
        self.assertIn('class="journal-index"', original)
        self.assertIn('href="/journal/news/new-porsche/"', render(item))
        self.assertIn('loading="lazy"', render(item))
        self.assertIn('fetchpriority="high"', render(item, illustrated=True))
        newer = dict(item, id="newer", title="다음 기사", url="https://example.org/news/newer")
        self.save([newer, item])
        self.assertEqual(render_pages(self.root, validate(self.root), check=False), 3)
        newer_page = (self.root / "journal/news/newer/index.html").read_text(encoding="utf-8")
        self.assertIn('class="story-next" href="/journal/news/new-porsche/"', newer_page)
        self.assertIn('/journal/assets/journal-motion.js', newer_page)
        self.assertEqual(original, article.read_text(encoding="utf-8"))
        observation = item["body_sections"][-1]
        observation["cover_detail"] = {"caption": "바퀴", "x": 25, "y": 40, "zoom": 2}
        self.save([item])
        with self.assertRaisesRegex(PublicationError, "missing local photograph"):
            validate(self.root)
        del observation["cover_detail"]
        item["body_sections"][0]["plate"] = {"image": "/journal/news/new-porsche/missing.jpg"}
        self.save([item])
        with self.assertRaisesRegex(PublicationError, "attributed cover"):
            validate(self.root)
        article.write_text(original.replace("확인한 소식입니다.", "다른 내용입니다."), encoding="utf-8")
        with self.assertRaisesRegex(PublicationError, "new-porsche"):
            render_pages(self.root, entries, check=True)

    def test_article_data_cannot_silently_publish_as_an_external_link(self):
        self.save([fixture_item(body_sections=[])])
        with self.assertRaisesRegex(PublicationError, "own page"):
            validate(self.root)

    def test_article_without_an_attributed_cover_is_rejected(self):
        self.save([fixture_item(
            article_page=True, announcement_date=editorial_today().isoformat(),
            references={"official": {"label": "공식 발표", "url": "https://example.org/news/article"}},
            body_sections=[
                {"heading": "현장", "text": "확인한 소식입니다.", "kind": "reporting", "sources": ["official"]},
                {"heading": "형태", "text": "저널의 관찰입니다.", "kind": "analysis", "sources": ["official"]},
            ],
        )])
        with self.assertRaisesRegex(PublicationError, "attributed cover"):
            validate(self.root)


if __name__ == "__main__":
    unittest.main()
