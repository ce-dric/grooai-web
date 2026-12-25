#!/usr/bin/env python3
"""Tests for scripts/build_shortlinks.py (standard library only).

Run from the repository root:

    python3 -m unittest discover -s scripts -p "test_*.py" -v
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_shortlinks as sl  # noqa: E402

TARGET = "https://example.com/page"
UTM = {
    "utm_source": "grooai.dev",
    "utm_medium": "shortlink",
    "utm_campaign": "siru",
}
TARGET_WITH_UTM = (
    TARGET + "?utm_source=grooai.dev&utm_medium=shortlink&utm_campaign=siru"
)


def make_links(url: str = TARGET, **overrides) -> dict:
    entry = {"url": url, "title": "테스트 링크"}
    entry.update(overrides)
    return {"version": 1, "links": {"siru": entry}}


class PageCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: list[dict] = []
        self.meta_by_name: dict[str, str] = {}
        self.meta_by_property: dict[str, str] = {}
        self.refresh: str | None = None
        self.hrefs: list[str] = []
        self.scripts: list[str] = []
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta":
            self.meta.append(attrs)
            if "name" in attrs:
                self.meta_by_name[attrs["name"]] = attrs.get("content", "")
            if "property" in attrs:
                self.meta_by_property[attrs["property"]] = attrs.get("content", "")
            if attrs.get("http-equiv", "").lower() == "refresh":
                self.refresh = attrs.get("content", "")
        elif tag == "a" and "href" in attrs:
            self.hrefs.append(attrs["href"])
        elif tag == "link" and "href" in attrs:
            self.hrefs.append(attrs["href"])
        elif tag == "script":
            self._in_script = True
            self.scripts.append("")

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script and self.scripts:
            self.scripts[-1] += data


def parse_page(page: str) -> PageCollector:
    collector = PageCollector()
    collector.feed(page)
    collector.close()
    return collector


class TargetUrlTests(unittest.TestCase):
    def test_appends_utm_to_plain_url(self):
        self.assertEqual(sl.build_target_url(TARGET, UTM), TARGET_WITH_UTM)

    def test_keeps_existing_query_and_fragment(self):
        url = "https://example.com/page?x=1#top"
        self.assertEqual(
            sl.build_target_url(url, {"utm_source": "grooai.dev"}),
            "https://example.com/page?x=1&utm_source=grooai.dev#top",
        )

    def test_without_utm_returns_url_unchanged(self):
        url = "https://example.com/page?x=1#top"
        self.assertEqual(sl.build_target_url(url, {}), url)

    def test_encodes_utm_values(self):
        url = "https://example.com/page"
        result = sl.build_target_url(url, {"utm_campaign": "a b/c?"})
        self.assertEqual(result, "https://example.com/page?utm_campaign=a%20b%2Fc%3F")


class ValidationTests(unittest.TestCase):
    def test_valid_slugs(self):
        for slug in ("siru", "a", "abc-123", "a" * 64):
            self.assertEqual(sl.validate_slug(slug), slug)

    def test_invalid_slugs(self):
        for slug in ("", "../etc", "siru/x", "SIRU", "-siru", ".hidden", "a" * 65,
                     "siru.json", "si ru", None, 123):
            with self.subTest(slug=slug):
                with self.assertRaises(sl.ShortLinkError):
                    sl.validate_slug(slug)

    def test_allows_http_and_https(self):
        self.assertEqual(sl.validate_url("http://example.com/a", where="t"),
                         "http://example.com/a")
        self.assertEqual(sl.validate_url("https://example.com/a?b=1#c", where="t"),
                         "https://example.com/a?b=1#c")

    def test_rejects_dangerous_or_malformed_urls(self):
        bad = [
            "javascript:alert(1)",
            "JAVASCRIPT:alert(1)",
            " java\nscript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "data:text/html;base64,PHNjcmlwdD4=",
            "vbscript:msgbox(1)",
            "file:///etc/passwd",
            "ftp://example.com/x",
            "mailto:a@example.com",
            "//example.com/x",
            "https://",
            "http:///path",
            "https:example.com",
            "",
            " https://example.com",
            "https://example.com/a b",
            'https://example.com/"onmouseover="alert(1)',
            "https://example.com/<script>",
            "https://example.com/a>b",
            None,
        ]
        for url in bad:
            with self.subTest(url=url):
                with self.assertRaises(sl.ShortLinkError):
                    sl.validate_url(url, where="test")

    def test_require_https(self):
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_url("http://example.com/beacon", where="t", require_https=True)

    def test_links_requires_title_and_known_keys(self):
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links({"version": 1, "links": {"siru": {"url": TARGET}}})
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links(make_links(typo="x"))
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links({"version": 2, "links": {"siru": {"url": TARGET, "title": "t"}}})
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links({"version": 1, "links": {}})

    def test_links_rejects_dangerous_url(self):
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links(make_links(url="javascript:alert(1)"))

    def test_links_rejects_duplicate_utm_in_url(self):
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links(make_links(url=TARGET + "?utm_source=x", utm=UTM))
        # Without utm config the URL is left alone and may keep its own query.
        sl.validate_links(make_links(url=TARGET + "?utm_source=x"))

    def test_links_rejects_invalid_utm_and_created(self):
        for bad_utm in ("x", {"utm_term": "x"}, {"utm_source": ""}, {"utm_source": "<x>"}):
            with self.subTest(utm=bad_utm):
                with self.assertRaises(sl.ShortLinkError):
                    sl.validate_links(make_links(utm=bad_utm))
        with self.assertRaises(sl.ShortLinkError):
            sl.validate_links(make_links(created="25/12/2026"))

    def test_config_defaults_and_validation(self):
        self.assertEqual(sl.validate_config(None),
                         {"ga4_measurement_id": "", "beacon_url": ""})
        self.assertEqual(
            sl.validate_config({"ga4_measurement_id": "G-TEST123456",
                                "beacon_url": "https://collect.example.com/hit"}),
            {"ga4_measurement_id": "G-TEST123456",
             "beacon_url": "https://collect.example.com/hit"},
        )
        for bad in (
            {"ga4_measurement_id": "UA-1234-1"},
            {"ga4_measurement_id": "G-"},
            {"beacon_url": "http://collect.example.com/hit"},
            {"beacon_url": "javascript:alert(1)"},
            {"other": "x"},
            [],
        ):
            with self.subTest(config=bad):
                with self.assertRaises(sl.ShortLinkError):
                    sl.validate_config(bad)


class RenderTests(unittest.TestCase):
    def render(self, *, link=None, config=None) -> str:
        validated = sl.validate_links(make_links(**(link or {})))["siru"]
        cfg = sl.validate_config(config or {})
        return sl.render_page("siru", validated, cfg)

    def test_page_has_required_meta_and_redirect(self):
        page = self.render(link={"utm": UTM, "description": "설명입니다."})
        parsed = parse_page(page)
        self.assertEqual(parsed.meta_by_name.get("robots"), "noindex, nofollow")
        self.assertEqual(parsed.meta_by_property.get("og:title"), "테스트 링크")
        self.assertEqual(parsed.meta_by_property.get("og:description"), "설명입니다.")
        self.assertEqual(parsed.meta_by_property.get("og:url"), "https://grooai.dev/s/siru/")
        self.assertEqual(parsed.meta_by_name.get("description"), "설명입니다.")
        self.assertEqual(parsed.refresh, f"0;url={TARGET_WITH_UTM}")
        self.assertIn(TARGET_WITH_UTM, parsed.hrefs)  # manual link for no-JS visitors
        self.assertIn("https://grooai.dev/", parsed.hrefs)  # small GrooAI brand link
        self.assertIn("GrooAI", page)
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn(sl.GENERATOR_MARK, page)
        script = "\n".join(parsed.scripts)
        self.assertIn('location.replace("' + TARGET + "?utm_source=grooai.dev", script)
        self.assertIn("\\u0026utm_medium=shortlink\\u0026utm_campaign=siru", script)

    def test_description_is_optional(self):
        page = self.render()
        parsed = parse_page(page)
        self.assertNotIn("description", parsed.meta_by_name)
        self.assertNotIn("og:description", parsed.meta_by_property)
        self.assertNotIn('class="desc"', page)

    def test_no_tracking_means_no_external_requests(self):
        page = self.render()
        self.assertNotIn("googletagmanager", page)
        self.assertNotIn("sendBeacon", page)
        self.assertNotIn("fetch(", page)
        self.assertIn('content="0;url=', page)

    def test_ga4_tracking_emits_event_and_waits_for_script(self):
        page = self.render(config={"ga4_measurement_id": "G-ABC1234567"})
        script = "\n".join(parse_page(page).scripts)
        self.assertIn("https://www.googletagmanager.com/gtag/js?id=", script)
        self.assertIn("G-ABC1234567", script)
        self.assertIn("short_link_click", script)
        self.assertIn("transport_type: \"beacon\"", script)
        self.assertIn("location.replace(target)", script)
        self.assertIn('content="2;url=', page)
        self.assertNotIn("sendBeacon", script)  # no beacon URL configured

    def test_beacon_tracking_emits_send_beacon(self):
        page = self.render(config={"beacon_url": "https://collect.example.com/hit"})
        script = "\n".join(parse_page(page).scripts)
        self.assertIn('navigator.sendBeacon("https://collect.example.com/hit", payload)', script)
        self.assertIn("keepalive: true", script)
        self.assertIn("https://collect.example.com/hit", script)
        self.assertNotIn("googletagmanager", script)
        self.assertIn('content="2;url=', page)

    def test_title_is_html_escaped(self):
        nasty = '</title><script>alert("x")</script>'
        page = self.render(link={"title": nasty})
        self.assertNotIn("<script>alert", page)
        self.assertIn(
            "&lt;/title&gt;&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", page
        )
        self.assertEqual(parse_page(page).meta_by_property.get("og:title"), nasty)

    def test_js_string_cannot_break_out_of_script(self):
        raw = "</script><img src=x onerror=alert(1)>\u2028"
        literal = sl.js_string(raw)
        self.assertNotIn("<", literal)
        self.assertNotIn(">", literal)
        self.assertNotIn("\u2028", literal)
        self.assertEqual(json.loads(literal), raw)


class CliTests(unittest.TestCase):
    def write(self, root: Path, links: dict, config: dict | None = None) -> None:
        s_dir = root / "s"
        s_dir.mkdir(parents=True, exist_ok=True)
        (s_dir / "links.json").write_text(
            json.dumps(links, ensure_ascii=False), encoding="utf-8"
        )
        if config is not None:
            (s_dir / "config.json").write_text(json.dumps(config), encoding="utf-8")

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sl.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_build_is_reproducible_and_check_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, make_links(utm=UTM), {"ga4_measurement_id": "", "beacon_url": ""})
            code, out, _ = self.run_cli("--root", tmp)
            self.assertEqual(code, 0)
            self.assertIn("wrote s/siru/index.html", out)
            first = (root / "s" / "siru" / "index.html").read_text(encoding="utf-8")
            code, _, _ = self.run_cli("--root", tmp)
            self.assertEqual(code, 0)
            second = (root / "s" / "siru" / "index.html").read_text(encoding="utf-8")
            self.assertEqual(first, second)

            code, out, _ = self.run_cli("--root", tmp, "--check")
            self.assertEqual(code, 0)
            self.assertIn("ok:", out)

    def test_check_detects_out_of_date_and_missing_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, make_links())
            self.assertEqual(self.run_cli("--root", tmp)[0], 0)
            # change title without rebuilding -> check must fail
            self.write(root, make_links(title="바뀐 제목"))
            code, _, err = self.run_cli("--root", tmp, "--check")
            self.assertEqual(code, 1)
            self.assertIn("out of date s/siru/index.html", err)
            # rebuild fixes it
            self.assertEqual(self.run_cli("--root", tmp)[0], 0)
            self.assertEqual(self.run_cli("--root", tmp, "--check")[0], 0)
            # missing page is reported too
            (root / "s" / "siru" / "index.html").unlink()
            code, _, err = self.run_cli("--root", tmp, "--check")
            self.assertEqual(code, 1)
            self.assertIn("missing s/siru/index.html", err)

    def test_check_detects_stale_generated_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, make_links())
            self.assertEqual(self.run_cli("--root", tmp)[0], 0)
            stale = root / "s" / "old" / "index.html"
            stale.parent.mkdir(parents=True)
            stale.write_text(f"<!DOCTYPE html>\n{sl.GENERATOR_MARK}\n", encoding="utf-8")
            code, _, err = self.run_cli("--root", tmp, "--check")
            self.assertEqual(code, 1)
            self.assertIn("stale s/old/index.html", err)

    def test_invalid_input_exits_nonzero_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, make_links(url="javascript:alert(1)"))
            code, out, err = self.run_cli("--root", tmp)
            self.assertEqual(code, 1)
            self.assertEqual(out, "")
            self.assertIn("scheme must be http or https", err)
            self.assertFalse((root / "s" / "siru").exists())

    def test_committed_short_links_are_up_to_date(self):
        self.assertEqual(sl.check_pages(sl.REPO_ROOT), [])


if __name__ == "__main__":
    unittest.main()
