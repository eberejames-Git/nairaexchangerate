# nairaexchangerate

Daily Naira exchange rates website (nairaexchangerate.com), hosted on Netlify.

## How it works
- `index.html` is the whole site. Netlify publishes it on every push to `main`.
- Mid-market rates for 15 currencies load live in the visitor's browser each day.
- The editable data (official CBN rates, UK dealer rate, news, partner links) lives in the
  `<script id="site-data">` block inside `index.html`.

## Updating the data
Write a small JSON patch and run:

    python3 scripts/update_site.py patch.json

Keys: `cbn`, `parallel`, `news`, `partners`, `whatsappChannel` (see the script for formats).

## Daily update
- CBN rates: published each business day around 18:00 Lagos time.
- UK dealer rate: from the daily "NAIRA RATE" email in Gmail.
- News: the 6 latest Nigerian economy and money headlines, summarised in our own words and linked to the source.

## Content pages (added 3 Dec 2026)
- `content/*.html` are the sources for About, Contact and the guides. Run `python3 scripts/build_pages.py` to rebuild `about.html`, `contact.html`, `guides/` and `sitemap.xml`.
- `pound-to-naira-today.html` is generated from the site data by `scripts/make_today_page.py`.
- `scripts/update_site.py` runs both automatically after every data patch, so a scheduled update that commits with `git commit -a` will also include the refreshed `pound-to-naira-today.html` and `sitemap.xml`. These changes are expected.

## Compare transfers page (added 3 Dec 2026)
- `send-money-to-nigeria.html` is built by `scripts/make_compare_page.py` (benchmark from the CBN GBP rate, provider directory, partner links). `update_site.py` rebuilds it with every data patch.
- Live quotes load in the browser from `/api/compare`, a Netlify Function in `netlify/functions/compare.mjs`, cached at Netlify's edge for an hour. It uses Wise's public quote and, if the Netlify environment variable `WISE_API_TOKEN` (a read-only Wise API token) is set, Wise's comparison data for other providers.
