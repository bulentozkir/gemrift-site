"""Render the public Pages artifact from the HTML templates and translation catalogs."""

import json
import posixpath
import re
import shutil
import xml.etree.ElementTree as ET
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://bulentozkir.github.io/gemrift-site/"
PAGES = ("index.html", "gameplay.html", "support.html", "privacy.html", "copyright.html")
SHARED = ("styles.css", "i18n.js", "script.js", "milo.js", "support.js", "site.webmanifest")
BREADCRUMBS = {"gameplay.html": "k029", "support.html": "k030", "privacy.html": "k163", "copyright.html": "k136"}
FAQ_ITEMS = (
    ("ux.difficultyTitle", "ux.difficultyBody"),
    ("ux.miniMapTitle", "ux.miniMapBody"),
    ("ux.solutionsTitle", "ux.solutionsBody"),
    ("ux.gdashTitle", "ux.gdashBody"),
)
HOME_IMAGES = (
    "explorer-scene.jpg", "gameplay-cavern.jpg", "gameplay-roost.jpg",
    "gameplay-allotment.jpg", "explorer-ingame.png", "milo-poses.png",
)
SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"
IMAGE = "http://www.google.com/schemas/sitemap-image/1.1"
VIDEO = "http://www.google.com/schemas/sitemap-video/1.1"
XHTML = "http://www.w3.org/1999/xhtml"


def route(code, page):
    prefix = "" if code == "en" else f"{code.lower()}/"
    return prefix if page == "index.html" else prefix + page


def script_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


class HtmlWriter(HTMLParser):
    def __init__(self, asset_prefix):
        super().__init__(convert_charrefs=False)
        self.asset_prefix = asset_prefix
        self.parts = []

    def write_tag(self, tag, attrs, ending=">"):
        parts = [f"<{tag}"]
        for name, value in attrs.items():
            if value is None:
                parts.append(f" {name}")
                continue
            if name in {"href", "src", "poster"} and (value.startswith("assets/") or value in SHARED):
                value = self.asset_prefix + value
            parts.append(f' {name}="{escape(value, quote=True)}"')
        self.parts.append("".join(parts) + ending)

    def handle_starttag(self, tag, attrs):
        self.write_tag(tag, dict(attrs))

    def handle_startendtag(self, tag, attrs):
        self.write_tag(tag, dict(attrs), " />")

    def handle_endtag(self, tag):
        self.parts.append(f"</{tag}>")

    def handle_data(self, value):
        self.parts.append(value)

    def handle_decl(self, decl):
        self.parts.append(f"<!{decl}>")

    def handle_comment(self, comment):
        self.parts.append(f"<!--{comment}-->")

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")


class LocalizedPage(HtmlWriter):
    def __init__(self, page, language, languages, catalog):
        self.page = page
        self.code = language["code"]
        super().__init__("" if self.code == "en" else "../")
        self.language = language
        self.languages = languages
        self.catalog = catalog
        self.canonical = SITE_URL + route(self.code, page)
        self.skip_tag = None
        self.skip_depth = 0
        self.in_schema = False
        self.title = ""
        self.description = ""
        self.video = None

    def message(self, key):
        if key not in self.catalog:
            raise ValueError(f"{self.page} [{self.code}]: missing translation {key}")
        return self.catalog[key]

    def plain_text(self, key):
        raw = re.sub(r"<br\s*/?>", " ", self.message(key))
        return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", raw))).strip()

    def options(self):
        start = "." if self.code == "en" else self.code.lower()
        for lang in self.languages:
            code = lang["code"]
            destination = posixpath.relpath(route(code, self.page) or ".", start)
            if self.page == "index.html":
                destination += "/"
            selected = " selected" if code == self.code else ""
            yield f'<option value="{code}" lang="{code}" data-url="{destination}"{selected}>{escape(lang["name"])}</option>'

    def alternates(self):
        for code in ("x-default", *(lang["code"] for lang in self.languages)):
            url = SITE_URL + route("en" if code == "x-default" else code, self.page)
            yield f'\n  <link rel="alternate" hreflang="{code}" href="{url}">'

    def handle_starttag(self, tag, attrs):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth += 1
            return

        attrs = dict(attrs)
        key = attrs.pop("data-i18n", None)
        for pair in attrs.pop("data-i18n-attr", "").split(","):
            if pair:
                attr, message_key = pair.split(":", 1)
                attrs[attr] = unescape(self.message(message_key))

        if tag == "html":
            attrs.update(lang=self.code, dir="rtl" if self.language["rtl"] else "ltr")
        elif tag == "link" and attrs.get("rel") == "canonical":
            attrs["href"] = self.canonical
        elif tag == "meta":
            if attrs.get("name") == "description":
                self.description = attrs["content"]
            elif attrs.get("property") == "og:locale":
                attrs["content"] = self.language["ogLocale"]
            elif attrs.get("property") == "og:url":
                attrs["content"] = self.canonical
        elif tag == "script":
            self.in_schema = attrs.get("type") == "application/ld+json"
            if attrs.get("src") == "i18n.js":
                ui = {k: v for k, v in self.catalog.items() if k.startswith(("js.", "ui."))}
                ui.update({k: self.message(k) for k in ("k035", "ux.gems")})
                self.parts.append(f'<script type="application/json" id="locale-ui">{script_json(ui)}</script>\n  ')

        is_language_picker = tag == "select" and attrs.get("id") == "lang-select"
        if is_language_picker:
            attrs["aria-label"] = unescape(self.message("ui.language"))
        self.write_tag(tag, attrs)

        if tag == "link" and attrs.get("rel") == "canonical":
            self.parts.extend(self.alternates())
        if is_language_picker:
            self.parts.extend(self.options())
        elif key and tag == "title":
            self.title = unescape(self.message(key))
            self.parts.append(escape(self.title))
        elif key:
            fragment = HtmlWriter(self.asset_prefix)
            fragment.feed(self.message(key))
            fragment.close()
            self.parts.extend(fragment.parts)
        if is_language_picker or key:
            self.skip_tag, self.skip_depth = tag, 1

    def handle_endtag(self, tag):
        if self.skip_tag:
            if tag != self.skip_tag:
                return
            self.skip_depth -= 1
            if self.skip_depth:
                return
            self.skip_tag = None
        if tag == "script":
            self.in_schema = False
        super().handle_endtag(tag)

    def handle_data(self, value):
        if not self.skip_tag:
            if self.in_schema:
                value = "\n    " + script_json(self.localize_schema(json.loads(value))) + "\n  "
            super().handle_data(value)

    def handle_comment(self, comment):
        if not self.skip_tag:
            super().handle_comment(comment)

    def localize_schema(self, data):
        trailer_id = SITE_URL + route(self.code, "gameplay.html") + "#trailer"
        webpage_id = self.canonical + "#webpage"
        for node in data["@graph"]:
            kind = node["@type"]
            types = (kind,) if isinstance(kind, str) else kind
            if "WebSite" in types or "VideoGame" in types:
                node["inLanguage"] = [lang["code"] for lang in self.languages]
            if "VideoGame" in types:
                node.update(
                    mainEntityOfPage=self.canonical,
                    description=self.description,
                    keywords=unescape(self.message("seo.keywords")),
                    trailer={"@id": trailer_id},
                    featureList=[unescape(self.message(f"seo.feature{i}")) for i in range(1, 6)],
                )
                node["character"]["description"] = self.plain_text("k070")
                for source in node.get("isBasedOn", ()):
                    if source.get("name") == "GDash":
                        source["description"] = unescape(self.message("seo.gdashDesc"))
                for screenshot, key in zip(node["screenshot"], ("k010", "k020", "k021")):
                    screenshot["caption"] = unescape(self.message(key))
            elif kind in ("WebPage", "ContactPage"):
                node.update(url=self.canonical, name=self.title, description=self.description, inLanguage=self.code)
                node["@id"] = webpage_id
                if self.page == "gameplay.html":
                    node["mainEntity"] = {"@id": trailer_id}
            elif kind == "FAQPage":
                node.update(
                    inLanguage=self.code,
                    isPartOf={"@id": webpage_id},
                    mainEntity=[
                        {
                            "@type": "Question",
                            "name": self.plain_text(question_key),
                            "acceptedAnswer": {"@type": "Answer", "text": self.plain_text(answer_key)},
                        }
                        for question_key, answer_key in FAQ_ITEMS
                    ],
                )
                node["@id"] = self.canonical + "#faq"
            elif kind == "BreadcrumbList":
                node["@id"] = self.canonical + "#breadcrumb"
                home, current = node["itemListElement"]
                home["item"] = SITE_URL + route(self.code, "index.html")
                current.update(name=unescape(self.message(BREADCRUMBS[self.page])), item=self.canonical)
            elif kind == "VideoObject":
                node.update(
                    name=self.title,
                    description=self.description,
                    mainEntityOfPage=self.canonical,
                    embedUrl=self.canonical,
                    inLanguage=self.code,
                )
                node["@id"] = trailer_id
                self.video = node
        return data


def write_sitemap(output, pages, languages):
    for prefix, namespace in (("", SITEMAP), ("image", IMAGE), ("video", VIDEO), ("xhtml", XHTML)):
        ET.register_namespace(prefix, namespace)

    def element(parent, namespace, name, text=None, **attrib):
        node = ET.SubElement(parent, f"{{{namespace}}}{name}", attrib)
        node.text = text
        return node

    urlset = ET.Element(f"{{{SITEMAP}}}urlset")
    for page, path, video in pages:
        entry = element(urlset, SITEMAP, "url")
        element(entry, SITEMAP, "loc", SITE_URL + path)
        for code in ("x-default", *(lang["code"] for lang in languages)):
            alt_url = SITE_URL + route("en" if code == "x-default" else code, page)
            element(entry, XHTML, "link", rel="alternate", hreflang=code, href=alt_url)
        if page == "index.html":
            for filename in HOME_IMAGES:
                image = element(entry, IMAGE, "image")
                element(image, IMAGE, "loc", SITE_URL + "assets/" + filename)
        if video:
            clip = element(entry, VIDEO, "video")
            for tag, key in (
                ("thumbnail_loc", "thumbnailUrl"), ("title", "name"),
                ("description", "description"), ("content_loc", "contentUrl"),
            ):
                element(clip, VIDEO, tag, video[key])
            duration = re.fullmatch(r"PT(\d+)S", video["duration"])
            if not duration:
                raise ValueError(f"Expected a whole-second duration for the trailer: {video['duration']}")
            element(clip, VIDEO, "duration", duration[1])
            element(clip, VIDEO, "publication_date", video["uploadDate"])
            element(clip, VIDEO, "family_friendly", "yes" if video["isFamilyFriendly"] else "no")
    ET.indent(urlset, space="  ")
    ET.ElementTree(urlset).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)


def build(output):
    languages = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))
    templates = {page: (ROOT / page).read_text(encoding="utf-8") for page in PAGES}
    pages = []
    for language in languages:
        code = language["code"]
        catalog = json.loads((ROOT / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
        for page, template in templates.items():
            renderer = LocalizedPage(page, language, languages, catalog)
            renderer.feed(template)
            renderer.close()
            if not renderer.title or not renderer.description or (page == "gameplay.html" and renderer.video is None):
                raise ValueError(f"{page} [{code}]: missing search metadata")
            path = route(code, page)
            destination = output / (path + "index.html" if page == "index.html" else path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text("".join(renderer.parts), encoding="utf-8")
            pages.append((page, path, renderer.video))

    for name in (*SHARED, "404.html", "robots.txt"):
        shutil.copyfile(ROOT / name, output / name)
    shutil.copytree(ROOT / "assets", output / "assets", dirs_exist_ok=True)
    write_sitemap(output, pages, languages)
    (output / ".nojekyll").touch()
    return len(pages)


if __name__ == "__main__":
    print(f"Built {build(ROOT / '_site')} localized pages and sitemap in _site")
