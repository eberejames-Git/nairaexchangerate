"""Build the static content pages (About, Contact, guides) and sitemap.xml.

Usage:  python3 scripts/build_pages.py
Source: content/*.html  - each file starts with a JSON comment:
        <!--{"title": "...", "description": "...", "path": "guides/slug", "updated": "YYYY-MM-DD",
             "kind": "guide|page", "summary": "card text for the guides index", "order": 1}-->
Writes: <path>.html for every source file, guides/index.html, sitemap.xml
"""
import json, os, re, glob, datetime, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.nairaexchangerate.com"
ADS = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1206574405796085" crossorigin="anonymous"></script>'
TP = """<script nowprocket data-noptimize="1" data-cfasync="false" data-wpfc-render="false" seraph-accel-crit="1" data-no-defer="1" data-cmp-ab="2">
  (function () {
      var script = document.createElement("script");
      script.async = 1;
      script.setAttribute("data-cmp-ab","2");
      script.src = 'https://emrldco.com/NjEwNjc3.js?t=610677';
      document.head.appendChild(script);
  })();
</script>"""
CF = """<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "6d101692571049ab806eddd168ceb165"}'></script><!-- End Cloudflare Web Analytics -->"""
ICON = 'data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 64 64%22%3E%3Crect width=%2264%22 height=%2264%22 rx=%2214%22 fill=%22%23c8102e%22/%3E%3Ctext x=%2232%22 y=%2246%22 font-size=%2240%22 font-family=%22Arial%22 font-weight=%22900%22 fill=%22white%22 text-anchor=%22middle%22%3E%E2%82%A6%3C/text%3E%3C/svg%3E'
NAV = [("/", "Rates"), ("/send-money-to-nigeria", "Compare transfers"), ("/pound-to-naira-today", "Pound to Naira today"), ("/flights", "Flights"), ("/guides/", "Guides"), ("/about", "About"), ("/contact", "Contact")]


def nice(d):
    return datetime.date.fromisoformat(d).strftime("%-d %B %Y")


def nav(current):
    return "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == current else ""}>{t}</a>' for h, t in NAV)


def footer():
    links = NAV + [("/privacy", "Privacy &amp; disclosures")]
    return ('<footer><div class="wrap"><nav aria-label="Footer">' + "".join(f'<a href="{h}">{t}</a>' for h, t in links) +
            '</nav><span>© NairaExchangeRate.com · run by PluxelSystems Limited, United Kingdom. Rates and guides are for '
            'information only and are not financial advice. We never hold, send or receive money for anyone.</span></div></footer>')


def page(meta, body, extra_head=""):
    url = SITE + "/" + ("" if meta["path"] == "index" else meta["path"].removesuffix("/index") + ("/" if meta["path"].endswith("index") else ""))
    current = "/guides/" if meta["path"].startswith("guides") else "/" + meta["path"]
    title = html.escape(meta["title"])
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{ADS}
{TP}
<title>{title} | NairaExchangeRate</title>
<meta name="description" content="{html.escape(meta['description'])}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{html.escape(meta['description'])}">
<meta property="og:url" content="{url}">
<meta property="og:type" content="{'article' if meta.get('kind') == 'guide' else 'website'}">
<meta property="og:site_name" content="NairaExchangeRate">
<link rel="icon" href="{ICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800;900&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
{extra_head}</head>
<body>
<header class="mast"><div class="wrap"><a class="logo" href="/"><i>₦</i>NairaExchangeRate</a><nav aria-label="Main">{nav(current)}</nav></div></header>
<main class="wrap">
<article class="card">
{body}
</article>
</main>
{footer()}
{CF}
</body>
</html>
"""


def load():
    items = []
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "*.html"))):
        src = open(f, encoding="utf-8").read()
        m = re.match(r"\s*<!--(\{.*?\})-->\s*", src, re.S)
        meta = json.loads(m.group(1))
        items.append((meta, src[m.end():]))
    return items


def guide_body(meta, body, guides):
    others = [g for g in guides if g["path"] != meta["path"]][:4]
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": meta["title"], "description": meta["description"],
          "datePublished": meta.get("published", meta["updated"]), "dateModified": meta["updated"],
          "author": {"@type": "Organization", "name": "NairaExchangeRate.com"},
          "publisher": {"@type": "Organization", "name": "PluxelSystems Limited"},
          "mainEntityOfPage": SITE + "/" + meta["path"]}
    rel = "".join(f'<li><a href="/{g["path"]}"><b>{g["title"]}</b><span>{g["summary"]}</span></a></li>' for g in others)
    head = (f'<p class="crumbs"><a href="/">Home</a> › <a href="/guides/">Guides</a></p>\n<h1>{meta["title"]}</h1>\n'
            f'<p class="meta">By the NairaExchangeRate team · Updated {nice(meta["updated"])} · {meta.get("read", 5)} min read</p>\n')
    tail = (f'\n<div class="note"><p>This guide is general information, not financial advice. Rates, fees and rules change, so always '
            f'check the current terms with your bank or provider before you send money. <a href="/">See today\'s naira rates</a>.</p></div>'
            f'\n<section class="related"><h2>More guides</h2><ul class="grid">{rel}</ul></section>')
    return head + body + tail, f'<script type="application/ld+json">{json.dumps(ld)}</script>\n'


def build():
    items = load()
    guides = sorted([m for m, _ in items if m.get("kind") == "guide"], key=lambda m: m.get("order", 99))
    out_paths = []
    for meta, body in items:
        extra = ""
        if meta.get("kind") == "guide":
            body, extra = guide_body(meta, body, guides)
        path = os.path.join(ROOT, meta["path"] + ".html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(page(meta, body, extra))
        out_paths.append((meta["path"], meta["updated"]))
    # guides index
    cards = "".join(f'<li><a href="/{g["path"]}"><b>{g["title"]}</b><span>{g["summary"]}</span></a></li>' for g in guides)
    idx_meta = {"title": "Naira money guides", "path": "guides/index", "kind": "page",
                "description": "Plain-English guides to sending money to Nigeria, naira exchange rates, the CBN and parallel markets, and avoiding currency scams."}
    body = ('<h1>Naira money guides</h1>\n<p class="lede">Plain-English guides for anyone sending, receiving or exchanging naira, '
            'written by the team behind NairaExchangeRate.com. We explain how the rates work, what transfers really cost and how to keep your money safe.</p>\n'
            f'<ul class="grid">{cards}</ul>')
    open(os.path.join(ROOT, "guides", "index.html"), "w", encoding="utf-8").write(page(idx_meta, body))
    latest = max(g["updated"] for g in guides)
    out_paths.append(("guides/", latest))
    # sitemap
    today = datetime.date.today().isoformat()
    urls = [("", today), ("send-money-to-nigeria", today), ("pound-to-naira-today", today), ("privacy", "2026-11-29")] + [
        (p.removesuffix("/index") + ("/" if p.endswith("index") else ""), u) for p, u in out_paths]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{SITE}/{p}</loc><lastmod>{u}</lastmod></url>\n" for p, u in urls) + "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(xml)
    print(f"built {len(items)} pages + guides index; sitemap has {len(urls)} urls")


if __name__ == "__main__":
    build()
