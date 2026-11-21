import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from build import IMAGE, ROOT, SITE_URL, SITEMAP, VIDEO, build


class Page(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.tags = []
        self.text = {"h1": "", "title": ""}
        self.schema = {}
        self.capture = None
        self.feed(filename.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag in self.text:
            self.capture = tag
        elif tag == "script" and attrs.get("type") == "application/ld+json":
            self.capture = "schema"

    def handle_data(self, data):
        if self.capture in self.text:
            self.text[self.capture] += data
        elif self.capture == "schema":
            self.schema = json.loads(data)

    def handle_endtag(self, tag):
        if tag == self.capture or (tag == "script" and self.capture == "schema"):
            self.capture = None

    def attrs(self, tag, **filters):
        return [
            attrs for name, attrs in self.tags
            if name == tag and all(attrs.get(key) == value for key, value in filters.items())
        ]


class PublishedSeoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory(prefix="gemrift-seo-test-")
        cls.addClassCleanup(temporary.cleanup)
        cls.output = Path(temporary.name)
        build(cls.output)
        sitemap = ET.parse(cls.output / "sitemap.xml")
        cls.urls = {entry.findtext(f"{{{SITEMAP}}}loc"): entry for entry in sitemap.getroot()}
        cls.languages = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))

    def page(self, url):
        path = url.removeprefix(SITE_URL)
        return Page(self.output / (path + "index.html" if not path or path.endswith("/") else path))

    def test_localized_html_is_indexable_without_javascript(self):
        en = self.page(SITE_URL)
        self.assertIn("Cave Puzzle Game for Windows", en.text["title"])
        for code, path in (("de", "de/"), ("ar", "ar/"), ("pt-BR", "pt-br/")):
            with self.subTest(code=code):
                page = self.page(SITE_URL + path)
                catalog = json.loads((ROOT / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
                self.assertEqual(page.text["h1"], unescape(re.sub(r"<[^>]*>", "", catalog["k041"])))
                self.assertEqual(page.text["title"], catalog["k023"])
                self.assertEqual(page.attrs("html")[0], {"lang": code, "dir": "rtl" if code == "ar" else "ltr"})
                self.assertEqual(page.attrs("meta", name="description")[0]["content"], catalog["k001"])

    def test_sitemap_and_page_alternates_agree_and_links_resolve(self):
        language_codes = {lang["code"] for lang in self.languages}
        self.assertEqual(len(self.urls), 5 * len(language_codes))
        self.assertNotIn(SITE_URL + "404.html", self.urls)
        self.assertTrue(self.urls[SITE_URL].findall(f"{{{IMAGE}}}image"))
        pages = {url: self.page(url) for url in self.urls}
        for url, page in pages.items():
            with self.subTest(url=url):
                self.assertNotIn("?", url)
                self.assertEqual([el["href"] for el in page.attrs("link", rel="canonical")], [url])
                self.assertEqual(page.attrs("meta", property="og:url")[0]["content"], url)
                alternates = {el["hreflang"]: el["href"] for el in page.attrs("link", rel="alternate")}
                self.assertEqual(set(alternates), language_codes | {"x-default"})
                self.assertEqual(alternates["en"], alternates["x-default"])
                for alt in alternates.values():
                    self.assertIn(alt, pages)
                    self.assertIn(url, [el["href"] for el in pages[alt].attrs("link", rel="alternate")])
                self.assertEqual(
                    {el["value"]: urljoin(url, el["data-url"]) for el in page.attrs("option") if "data-url" in el},
                    {code: destination for code, destination in alternates.items() if code != "x-default"},
                )
                for _, element in page.tags:
                    for attr in ("href", "src", "poster"):
                        value = element.get(attr)
                        if not value or urlsplit(value).scheme:
                            continue
                        target = urlsplit(urljoin(url, value))._replace(fragment="").geturl()
                        if target not in pages:
                            self.assertTrue(target.startswith(SITE_URL), value)
                            self.assertTrue((self.output / target.removeprefix(SITE_URL)).is_file(), (url, value))

    def test_watch_pages_publish_visible_video_and_consistent_metadata(self):
        watch_entries = {url: entry.find(f"{{{VIDEO}}}video") for url, entry in self.urls.items()}
        self.assertEqual({url for url, node in watch_entries.items() if node is not None},
                         {url for url in self.urls if url.endswith("/gameplay.html")})
        for prefix in ("", "de/", "ar/"):
            url = SITE_URL + prefix + "gameplay.html"
            with self.subTest(url=url):
                page = self.page(url)
                self.assertEqual(page.attrs("dialog"), [])
                (player,) = page.attrs("video")
                self.assertIn("controls", player)
                self.assertNotIn("hidden", player)
                video = next(node for node in page.schema["@graph"] if node["@type"] == "VideoObject")
                self.assertEqual(video["name"], page.text["title"])
                self.assertEqual(video["mainEntityOfPage"], url)
                self.assertEqual(video["contentUrl"], urljoin(url, player["src"]))
                self.assertEqual(video["thumbnailUrl"], urljoin(url, player["poster"]))
                self.assertEqual(watch_entries[url].findtext(f"{{{VIDEO}}}content_loc"), video["contentUrl"])
                self.assertEqual(watch_entries[url].findtext(f"{{{VIDEO}}}thumbnail_loc"), video["thumbnailUrl"])
                home = self.page(SITE_URL + prefix)
                links = [a["href"] for a in home.attrs("a") if "data-watch" in a]
                self.assertTrue(links)
                self.assertEqual({urljoin(SITE_URL + prefix, href) for href in links}, {url})
