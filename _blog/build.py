#!/usr/bin/env python3
"""Build SEO blog pages of yumyummy.ai from JSON content files.

Content: _blog/pages/<slug>/<lang>.json  (lang = en | es | ru)
Output:  guides/<slug>/index.html (en), es/guides/<slug>/index.html, ru/guides/<slug>/index.html
Also:    sitemap.xml entries and the «latest articles» block on the three /guides/ hubs.

The page shell (head scripts, header, footer, styles) is copied from the existing
guide guides/restaurant-calories in the same language, so nav, pixels and analytics
stay identical to the rest of the site.

Usage:  python3 _blog/build.py            # build every page
        python3 _blog/build.py --check    # build + run the template checks, non-zero exit on a problem
Folders starting with "_" are not published by GitHub Pages (Jekyll), so _blog/ stays private to the repo.
"""
import html, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, "_blog", "pages")
SITE = "https://yumyummy.ai"
STORE = "https://apps.apple.com/app/id6785363037"
LANGS = ("en", "es", "ru")

UI = {
    "en": {"updated": "Updated {m} · YumYummy", "faq": "Common questions", "related": "Related guides",
           "cta_title": "Count it in YumYummy", "cta_btn": "Get YumYummy on the App Store",
           "src": "Source", "checked": "checked", "latest": "Latest articles",
           "months": ["January","February","March","April","May","June","July","August","September","October","November","December"]},
    "es": {"updated": "Actualizado en {m} · YumYummy", "faq": "Preguntas frecuentes", "related": "Guías relacionadas",
           "cta_title": "Cuéntalo en YumYummy", "cta_btn": "Descarga YumYummy en el App Store",
           "src": "Fuente", "checked": "consultada", "latest": "Artículos nuevos",
           "months": ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]},
    "ru": {"updated": "Обновлено: {m} · YumYummy", "faq": "Частые вопросы", "related": "Читайте также",
           "cta_title": "Посчитайте в YumYummy", "cta_btn": "Скачать YumYummy в App Store",
           "src": "Источник", "checked": "проверено", "latest": "Новые статьи",
           "months": ["январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]},
}
LANG_NAME = {"en": "English", "es": "Español", "ru": "Русский"}


def page_path(lang, slug=None):
    base = "/guides/" if lang == "en" else "/%s/guides/" % lang
    return base + (slug + "/" if slug else "")


def esc(s):
    return html.escape(s, quote=True)


def load_pages():
    out = []
    for slug in sorted(os.listdir(PAGES)):
        d = os.path.join(PAGES, slug)
        if not os.path.isdir(d):
            continue
        for lang in LANGS:
            f = os.path.join(d, lang + ".json")
            if os.path.exists(f):
                with open(f, encoding="utf-8") as fh:
                    p = json.load(fh)
                p["slug"], p["lang"] = slug, lang
                out.append(p)
    return out


def shell(lang):
    src = os.path.join(ROOT, page_path(lang, "restaurant-calories").lstrip("/"), "index.html")
    with open(src, encoding="utf-8") as fh:
        return fh.read()


def store_link(slug, location):
    # ct = App Store Connect campaign name, so App Analytics can show installs from the blog.
    return '%s?ct=blog_%s&amp;mt=8" data-store data-cta-id="app_store" data-cta-location="%s' % (STORE, slug.replace("-", "_")[:40], location)


def render(p, all_pages):
    lang, slug, ui = p["lang"], p["slug"], UI[p["lang"]]
    langs = [q["lang"] for q in all_pages if q["slug"] == slug]
    url = SITE + page_path(lang, slug)
    xdef = "en" if "en" in langs else langs[0]
    alts = "".join('  <link rel="alternate" hreflang="%s" href="%s%s">\n' % (l, SITE, page_path(l, slug)) for l in langs)
    alts += '  <link rel="alternate" hreflang="x-default" href="%s%s">\n' % (SITE, page_path(xdef, slug))
    y, m, _ = p["date_modified"].split("-")
    month = "%s %s" % (ui["months"][int(m) - 1], y)
    article = {"@context": "https://schema.org", "@type": "Article", "headline": p["h1"], "description": p["description"],
               "url": url, "inLanguage": lang, "datePublished": p.get("date_published", p["date_modified"]),
               "dateModified": p["date_modified"], "author": {"@type": "Organization", "name": "YumYummy", "url": SITE + "/"},
               "publisher": {"@type": "Organization", "name": "YumYummy", "url": SITE + "/"},
               "about": {"@type": "MobileApplication", "name": "YumYummy: AI Calorie Tracker", "operatingSystem": "iOS", "installUrl": STORE}}
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", q["a"])}} for q in p["faq"]]}
    head = (
        '  <title>%s | YumYummy</title>\n' % esc(p["title"]) +
        '  <meta name="description" content="%s">\n' % esc(p["description"]) +
        '  <link rel="canonical" href="%s">\n' % url + alts +
        '  <meta property="og:type" content="article">\n  <meta property="og:site_name" content="YumYummy">\n' +
        '  <meta property="og:url" content="%s">\n' % url +
        '  <meta property="og:title" content="%s">\n' % esc(p["h1"]) +
        '  <meta property="og:description" content="%s">\n' % esc(p["description"]) +
        '  <meta property="og:image" content="https://yumyummy.ai/assets/og.png?v=1.3">\n' +
        '  <link rel="stylesheet" href="/assets/styles.css" />\n')
    switch = " · ".join(
        ('<span aria-current="page">%s</span>' % l.upper()) if l == lang else
        '<a href="%s" hreflang="%s" lang="%s" title="%s">%s</a>' % (page_path(l, slug), l, l, LANG_NAME[l], l.upper())
        for l in LANGS if l in langs)
    meta = '<p class="meta" style="display:flex;flex-wrap:wrap;gap:4px 16px"><span>%s</span>%s</p>' % (
        ui["updated"].format(m=month), ("<span>%s</span>" % switch) if len(langs) > 1 else "")
    faq = "<h2>%s</h2><dl>%s</dl>" % (ui["faq"], "".join("<dt>%s</dt><dd>%s</dd>" % (esc(q["q"]), q["a"]) for q in p["faq"]))
    titles = {(q["slug"], q["lang"]): q["h1"] for q in all_pages}
    rel_items = []
    for r in p.get("related", []):
        t = r.get("title") or titles.get((r["slug"], lang))
        rel_items.append('<li><a href="%s">%s</a></li>' % (page_path(lang, r["slug"]), esc(t)))
    related = '<div class="related"><h2>%s</h2><ul>%s</ul></div>' % (ui["related"], "".join(rel_items))
    cta = ('<div class="app-box"><p class="app-box-title">%s</p><p>%s</p>'
           '<p><a class="cta" href="%s">%s</a></p></div>') % (
        ui["cta_title"], p["app_box"], store_link(slug, "blog_" + slug), ui["cta_btn"])
    sources = ""
    if p.get("sources"):
        sources = "<h2>%s</h2><ul class=\"sources\">%s</ul>" % (
            {"en": "Sources", "es": "Fuentes", "ru": "Источники"}[lang],
            "".join('<li><a href="%s" target="_blank" rel="noopener">%s</a>%s</li>' % (
                esc(s["url"]), esc(s["name"]), (", %s %s" % (ui["checked"], s["checked"])) if s.get("checked") else "")
                for s in p["sources"]))
    main = ("<main>\n  <h1>%s</h1>\n  %s\n  <div class=\"answer\">%s</div>\n%s\n%s\n%s\n%s\n%s\n</main>" % (
        esc(p["h1"]), meta, p["answer"], p["body"], cta, faq, sources, related))
    s = shell(lang)
    s = re.sub(r"  <title>.*?<link rel=\"stylesheet\" href=\"/assets/styles.css\" />\n", lambda _: head, s, count=1, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda _: '<script type="application/ld+json">%s</script>\n  <script type="application/ld+json">%s</script>' % (
        json.dumps(article, ensure_ascii=False), json.dumps(faq_ld, ensure_ascii=False)), s, count=1, flags=re.S)
    s = s.replace("main dl dd{margin:4px 0 0}", "main dl dd{margin:4px 0 0}\n" + EXTRA_CSS)
    s = re.sub(r"<main>.*?</main>", lambda _: main, s, count=1, flags=re.S)
    s = s.replace('<script defer src="/assets/analytics.js"></script>', '<script defer src="/assets/analytics.js"></script>\n  <script defer src="/assets/site.js"></script>', 1) if "/assets/site.js" not in s else s
    return s


EXTRA_CSS = """  main div.answer{font-size:18px;line-height:1.6;background:#fff;border:1px solid var(--n200);border-radius:16px;padding:20px 22px;margin:18px 0 8px}
  main div.answer p{margin:0 0 10px}main div.answer p:last-child{margin:0}
  main .table-wrap{overflow-x:auto;margin:16px 0}
  main table{border-collapse:collapse;width:100%;font-size:15px}
  main th,main td{border-bottom:1px solid var(--n200);padding:8px 10px;text-align:left;vertical-align:top}
  main th{font-weight:600;background:#faf7f2}
  main td.num,main th.num{text-align:right;white-space:nowrap}
  main .note{font-size:14px;color:var(--n600,#666)}
  main .app-box{margin:32px 0;padding:20px 22px;border-radius:16px;background:#fff4ec;border:1px solid #ffd9bf}
  main .app-box-title{font-weight:700;font-size:18px;margin:0 0 6px}
  main ul.sources{font-size:14px}"""


def update_sitemap(pages):
    path = os.path.join(ROOT, "sitemap.xml")
    with open(path, encoding="utf-8") as fh:
        sm = fh.read()
    sm = re.sub(r"\n  <!-- blog:start -->.*?<!-- blog:end -->", "", sm, flags=re.S)
    by_slug = {}
    for p in pages:
        by_slug.setdefault(p["slug"], []).append(p)
    block = ["  <!-- blog:start -->"]
    for slug, ps in sorted(by_slug.items()):
        langs = [p["lang"] for p in ps]
        xdef = "en" if "en" in langs else langs[0]
        for p in ps:
            block.append('  <url><loc>%s%s</loc><lastmod>%s</lastmod>' % (SITE, page_path(p["lang"], slug), p["date_modified"]))
            if len(langs) > 1:
                for l in langs:
                    block.append('    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % (l, SITE, page_path(l, slug)))
                block.append('    <xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>' % (SITE, page_path(xdef, slug)))
            block.append("  </url>")
    block.append("  <!-- blog:end -->")
    sm = sm.replace("</urlset>", "\n".join(block) + "\n</urlset>")
    # drop duplicate <loc> outside the blog block if a blog page reuses an old address
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(sm)


def update_hubs(pages):
    for lang in LANGS:
        hub = os.path.join(ROOT, page_path(lang).lstrip("/"), "index.html")
        with open(hub, encoding="utf-8") as fh:
            s = fh.read()
        s = re.sub(r"\n  <!-- blog:start -->.*?<!-- blog:end -->", "", s, flags=re.S)
        mine = sorted([p for p in pages if p["lang"] == lang], key=lambda p: p.get("date_published", p["date_modified"]), reverse=True)
        if mine:
            items = "".join('<li><a href="%s">%s</a></li>' % (page_path(lang, p["slug"]), esc(p["h1"])) for p in mine)
            block = '\n  <!-- blog:start -->\n  <h2>%s</h2>\n  <ul class="guide-list">%s</ul>\n  <!-- blog:end -->' % (UI[lang]["latest"], items)
            s = re.sub(r'(<p class="answer">.*?</p>)', lambda mt: mt.group(1) + block, s, count=1, flags=re.S)
        with open(hub, "w", encoding="utf-8") as fh:
            fh.write(s)


def check(pages):
    """Template checks. Facts are checked by the independent checker, not here."""
    problems = []
    slugs = {(p["slug"], p["lang"]) for p in pages}
    existing = set()
    for lang in LANGS:
        d = os.path.join(ROOT, page_path(lang).lstrip("/"))
        existing |= {(x, lang) for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))}
    for p in pages:
        tag = "%s/%s" % (p["slug"], p["lang"])
        if not (25 <= len(p["title"]) <= 70): problems.append("%s: title length %d (25–70)" % (tag, len(p["title"])))
        if not (70 <= len(p["description"]) <= 170): problems.append("%s: description length %d (70–170)" % (tag, len(p["description"])))
        words = len(re.sub("<[^>]+>", " ", p["answer"] + p["body"]).split())
        if not (500 <= words <= 1500): problems.append("%s: %d words (500–1500)" % (tag, words))
        if not (3 <= len(p["faq"]) <= 5): problems.append("%s: %d FAQ (3–5)" % (tag, len(p["faq"])))
        if len(p.get("related", [])) < 3: problems.append("%s: fewer than 3 related links" % tag)
        for r in p.get("related", []):
            if (r["slug"], p["lang"]) not in existing | slugs: problems.append("%s: related page %s does not exist in %s" % (tag, r["slug"], p["lang"]))
        if not p.get("sources"): problems.append("%s: no sources" % tag)
        for bad in ("google.com/url", "lorem", "TODO", "XX"):
            if bad in json.dumps(p, ensure_ascii=False): problems.append("%s: contains %r" % (tag, bad))
    return problems


def main():
    pages = load_pages()
    for p in pages:
        out = os.path.join(ROOT, page_path(p["lang"], p["slug"]).lstrip("/"), "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(render(p, pages))
        print("built", page_path(p["lang"], p["slug"]))
    update_sitemap(pages)
    update_hubs(pages)
    if "--check" in sys.argv:
        problems = check(pages)
        for x in problems:
            print("PROBLEM", x)
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
