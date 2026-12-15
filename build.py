#!/usr/bin/env python3
"""Build the static website from src/ and data/works.json.

Usage (from the repository root):

    python3 build.py

Writes the complete website into public/: one index.html per page (German at
the top level, English under en/), sitemap.xml, robots.txt, and every CSS,
JavaScript and image file the pages refer to. Upload the contents of public/
to the server, and nothing else.

public/ is deleted and recreated on every run, so never edit files in it:
edit src/, data/, main.css, js/ or images/ and run this script again.

Uses only the Python standard library.
"""
import html
import json
import re
import shutil
from pathlib import Path
from string import Template
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "public"
WORKS_FILE = ROOT / "data" / "works.json"
# Files to publish that no page links to.
EXTRA_FILES = ("robots.txt",)
SITE_URL = "https://gerhardstalze.at/"
LANGS = ("de", "en")
DEFAULT_LANG = "de"

# Every page of the site, in both languages. "path" is the URL path (and the
# output folder); "{count}" in a description is replaced by the number of works.
PAGES = {
    "home": {
        "og_type": "profile",
        "de": {"path": "", "label": "Gerhard Stalze",
               "title": "Gerhard Stalze – Komponist aus Wien",
               "description": "Gerhard Stalze, Komponist und Klavierlehrer aus Wien. "
                              "Über {count} Werke seit 1980: Klavier- und Kammermusik, "
                              "Solokonzerte, Orchesterwerke, Lieder und Oper."},
        "en": {"path": "en/", "label": "Gerhard Stalze",
               "title": "Gerhard Stalze – Composer from Vienna",
               "description": "Gerhard Stalze, composer and piano teacher from Vienna. "
                              "Over {count} works since 1980: piano and chamber music, "
                              "solo concertos, orchestral works, songs and opera."},
    },
    "works": {
        "og_type": "website",
        "de": {"path": "werke/", "label": "Werk",
               "title": "Werkverzeichnis – Gerhard Stalze",
               "description": "Alle {count} Kompositionen von Gerhard Stalze seit 1980, "
                              "nach Instrument filterbar: Klavier, Kammermusik, "
                              "Solokonzerte, Orchesterwerke, Lieder und Oper."},
        "en": {"path": "en/works/", "label": "Works",
               "title": "List of Works – Gerhard Stalze",
               "description": "All {count} compositions by Gerhard Stalze since 1980, "
                              "filterable by instrument: piano, chamber music, "
                              "solo concertos, orchestral works, songs and opera."},
    },
    "contact": {
        "og_type": "website",
        "de": {"path": "kontakt/", "label": "Kontakt",
               "title": "Kontakt – Gerhard Stalze",
               "description": "Kontakt zum Wiener Komponisten und Klavierlehrer "
                              "Gerhard Stalze: E-Mail und Telefon."},
        "en": {"path": "en/contact/", "label": "Contact",
               "title": "Contact – Gerhard Stalze",
               "description": "Get in touch with Vienna-based composer and piano "
                              "teacher Gerhard Stalze: email and phone."},
    },
    "bio": {
        "og_type": "profile",
        "de": {"path": "ueber-mich/", "label": "Über mich",
               "title": "Über mich – Gerhard Stalze, Komponist",
               "description": "Biografie des Wiener Komponisten Gerhard Stalze: geboren "
                              "1952, Klavierstudium am Prayner Konservatorium, komponiert "
                              "seit 1980, Förderungspreis des Theodor-Körner-Fonds 1998."},
        "en": {"path": "en/about/", "label": "About",
               "title": "About – Gerhard Stalze, Composer",
               "description": "Biography of Viennese composer Gerhard Stalze: born 1952, "
                              "studied piano at the Prayner Konservatorium, composing since "
                              "1980, Theodor Körner Fund award 1998."},
    },
}
NAV_ORDER = ("works", "contact", "bio")  # order of the links in the menu

LANG_INFO = {
    "de": {"og_locale": "de_AT", "toggle_label": "Navigation umschalten"},
    "en": {"og_locale": "en_GB", "toggle_label": "Toggle navigation"},
}

PERSON = {
    "de": {"jobTitle": ["Komponist", "Klavierlehrer"],
           "description": "Österreichischer Komponist und Klavierlehrer aus Wien.",
           "birthPlace": "Wien, Österreich", "nationality": "Österreich",
           "knowsAbout": ["Komposition", "Klavier", "Kammermusik", "Orchestermusik"]},
    "en": {"jobTitle": ["Composer", "Piano teacher"],
           "description": "Austrian composer and piano teacher from Vienna.",
           "birthPlace": "Vienna, Austria", "nationality": "Austria",
           "knowsAbout": ["Composition", "Piano", "Chamber music", "Orchestral music"]},
}


def esc(value):
    return html.escape(str(value), quote=True)


def page_url(key, lang):
    return SITE_URL + PAGES[key][lang]["path"]


def relative_root(path):
    """Prefix that leads from a page's folder back to the site root."""
    return "../" * path.count("/")


def link(root, key, lang):
    return root + PAGES[key][lang]["path"] or "./"


def load_works():
    works = json.loads(WORKS_FILE.read_text(encoding="utf-8"))
    for work in works:
        work["instruments"] = [i.strip() for i in work["instruments"] if i.strip()]
    return works


def format_date(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def works_rows(works):
    rows = []
    for number, work in enumerate(works, start=1):
        rows.append(
            f'            <tr data-instruments="{esc("|".join(work["instruments"]))}">'
            f'<td class="work-no">{number}</td>'
            f'<td class="work-name">{esc(work["name"])}</td>'
            f'<td class="work-instruments">{esc(work["instruments_text"])}</td>'
            f'<td class="work-date">{esc(format_date(work["date"]))}</td></tr>'
        )
    return "\n".join(rows)


def filter_items(works):
    instruments = sorted({i for w in works for i in w["instruments"]}, key=str.casefold)
    return "\n".join(
        f'          <a class="dropdown-item" href="#" data-instrument="{esc(i)}">{esc(i)}</a>'
        for i in instruments
    )


def nav_items(root, current, lang):
    other = "en" if lang == "de" else "de"
    items = []
    for key in NAV_ORDER:
        active_class = " active" if key == current else ""
        current_attr = ' aria-current="page"' if key == current else ""
        items.append(
            '            <li class="nav-item">'
            f'<a class="nav-link{active_class}" href="{esc(link(root, key, lang))}"{current_attr}>'
            f'{esc(PAGES[key][lang]["label"])}</a></li>'
        )
    # Language switch: goes to the same page in the other language.
    items.append(
        '            <li class="nav-item">'
        f'<a class="nav-link" href="{esc(link(root, current, other))}" hreflang="{other}" lang="{other}">'
        f"{other.upper()}</a></li>"
    )
    return "\n".join(items)


def hreflang_links(key):
    lines = [f'  <link rel="alternate" hreflang="{lang}" href="{page_url(key, lang)}">' for lang in LANGS]
    lines.append(f'  <link rel="alternate" hreflang="x-default" href="{page_url(key, DEFAULT_LANG)}">')
    return "\n".join(lines)


def person_jsonld(lang):
    p = PERSON[lang]
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "Gerhard Stalze",
        "url": SITE_URL,
        "image": SITE_URL + "images/gerhard-1200.jpg",
        "jobTitle": p["jobTitle"],
        "description": p["description"],
        "birthDate": "1952",
        "birthPlace": {"@type": "Place", "name": p["birthPlace"]},
        "nationality": {"@type": "Country", "name": p["nationality"]},
        "alumniOf": {"@type": "EducationalOrganization", "name": "Prayner Konservatorium"},
        "award": "Förderungspreis des Theodor-Körner-Fonds (1998)",
        "knowsAbout": p["knowsAbout"],
    }
    text = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return "\n".join("  " + line for line in text.splitlines())


def build_page(layout, key, lang, works):
    info = PAGES[key][lang]
    root = relative_root(info["path"])
    other = "en" if lang == "de" else "de"
    count = len(works)

    content = Template((SRC / "pages" / lang / f"{key}.html").read_text(encoding="utf-8"))
    content = content.substitute(
        root=root,
        works_count=count,
        works_rows=works_rows(works) if key == "works" else "",
        filter_items=filter_items(works) if key == "works" else "",
    )
    scripts = f'  <script src="{root}js/works-filter.js"></script>' if key == "works" else ""

    page = layout.substitute(
        lang=lang,
        title=esc(info["title"]),
        description=esc(info["description"].format(count=count)),
        canonical=page_url(key, lang),
        hreflang_links=hreflang_links(key),
        root=root,
        og_type=PAGES[key]["og_type"],
        og_locale=LANG_INFO[lang]["og_locale"],
        og_locale_alt=LANG_INFO[other]["og_locale"],
        jsonld=person_jsonld(lang),
        home_url=esc(link(root, "home", lang)),
        home_active=" active" if key == "home" else "",
        home_current=' aria-current="page"' if key == "home" else "",
        toggle_label=LANG_INFO[lang]["toggle_label"],
        nav_items=nav_items(root, key, lang),
        content=content.rstrip("\n"),
        scripts=scripts,
    )
    out = OUT / info["path"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8", newline="\n")
    return out


def build_sitemap():
    entries = []
    for key in PAGES:
        for lang in LANGS:
            alternates = "\n".join(
                f'    <xhtml:link rel="alternate" hreflang="{alt}" href="{page_url(key, alt)}"/>'
                for alt in LANGS
            )
            entries.append(f"  <url>\n    <loc>{page_url(key, lang)}</loc>\n{alternates}\n  </url>")
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    (OUT / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")


# Matches src="...", href="..." and srcset="..." attributes in the generated HTML.
HTML_REF = re.compile(r'(?:src|href)="([^"]+)"|srcset="([^"]+)"')
# Matches url(...) in CSS.
CSS_REF = re.compile(r'url\(\s*[\'"]?([^\'")]+)[\'"]?\s*\)')
BASE = "https://build.invalid/"  # placeholder origin used to resolve relative links


def local_files(refs, from_path):
    """Turn links found in the file at from_path (relative to the site root) into
    the site files they point to. Skips other websites, mailto:/tel: links,
    #anchors and links to pages (which end in "/")."""
    files = set()
    for ref in refs:
        ref = html.unescape(ref).strip()
        if not ref or ref.startswith("#"):
            continue
        url = urlparse(urljoin(BASE + from_path, ref))
        if f"{url.scheme}://{url.netloc}/" != BASE or url.path.endswith("/"):
            continue
        files.add(url.path.lstrip("/"))
    return files


def html_references(page_file):
    rel = page_file.relative_to(OUT).as_posix()
    refs = []
    for plain, srcset in HTML_REF.findall(page_file.read_text(encoding="utf-8")):
        if plain:
            refs.append(plain)
        else:  # "a.jpg 900w, b.jpg 1600w" -> ["a.jpg", "b.jpg"]
            refs.extend(part.split()[0] for part in srcset.split(",") if part.strip())
    return local_files(refs, rel)


def css_references(rel):
    return local_files(CSS_REF.findall((ROOT / rel).read_text(encoding="utf-8")), rel)


def copy_assets(page_files):
    """Copy every file the pages (and their CSS) refer to, plus EXTRA_FILES,
    from the repository into public/. Stops if a referenced file is missing."""
    needed = {}  # site path -> what refers to it (for the error message)
    for page in page_files:
        for rel in html_references(page):
            needed.setdefault(rel, page.relative_to(OUT).as_posix())
    for rel in [r for r in needed if r.endswith(".css")]:
        for ref in css_references(rel):
            needed.setdefault(ref, rel)
    for rel in EXTRA_FILES:
        needed.setdefault(rel, "EXTRA_FILES in build.py")

    for rel, referrer in sorted(needed.items()):
        source = ROOT / rel
        if not source.is_file():
            raise SystemExit(f"error: {referrer} refers to {rel}, which does not exist")
        target = OUT / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return sorted(needed)


def main():
    # Start from an empty public/ so files that are no longer used disappear.
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    layout = Template((SRC / "layout.html").read_text(encoding="utf-8"))
    works = load_works()
    page_files = []
    for key in PAGES:
        for lang in LANGS:
            out = build_page(layout, key, lang, works)
            page_files.append(out)
            print("wrote ", out.relative_to(ROOT).as_posix())
    build_sitemap()
    print("wrote  public/sitemap.xml")
    for rel in copy_assets(page_files):
        print("copied public/" + rel)
    print(f"{len(works)} works")


if __name__ == "__main__":
    main()
