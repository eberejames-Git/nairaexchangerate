"""Build /pound-to-naira-today from the site data in index.html.

Usage:  python3 scripts/make_today_page.py
Run after update_site.py in the daily task (and after any rate patch).
"""
import json, re, os, datetime, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pages import page, nice

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.loads(re.search(r'id="site-data">(.*?)</script>', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(), re.S).group(1))
cbn, par = D["cbn"], D["parallel"]
g = cbn["rates"]["gbp"]
hist = sorted((d, v["gbp"]) for d, v in D.get("cbnHistory", {}).items() if "gbp" in v)
today = datetime.date.today()


def m(v, dp=2):
    return f"₦{v:,.{dp}f}"


def change(a, b):
    """describe move from b (old) to a (new)"""
    diff = a - b
    pct = diff / b * 100
    if abs(pct) < 0.05:
        return "little changed", diff, pct
    return ("weaker" if diff > 0 else "stronger"), diff, pct


mid = g["middle"]
prev = [v for d, v in hist if d < cbn["date"]]
week = [v for d, v in hist if datetime.date.fromisoformat(d) <= datetime.date.fromisoformat(cbn["date"]) - datetime.timedelta(days=7)]
last30 = [v for d, v in hist if datetime.date.fromisoformat(d) > datetime.date.fromisoformat(cbn["date"]) - datetime.timedelta(days=30)] or [mid]

summary = []
if prev:
    word, diff, pct = change(mid, prev[-1])
    if word == "little changed":
        summary.append("The naira was little changed against the pound from the previous official fixing.")
    else:
        summary.append(f"The naira was {word} against the pound than at the previous official fixing: "
                       f"£1 now buys {m(abs(diff))} {'more' if diff > 0 else 'less'} ({pct:+.2f}%).")
if week:
    word, diff, pct = change(mid, week[-1])
    summary.append(f"Over the past week the official rate has moved {pct:+.2f}%" + (", meaning the naira has weakened." if diff > 0 and word != 'little changed' else ", meaning the naira has strengthened." if word != 'little changed' else ", so the naira is broadly flat."))
summary.append(f"Over the last 30 days the official GBP rate has ranged from {m(min(last30))} to {m(max(last30))}.")
gap = (par["send"] - mid) / mid * 100
summary.append(f"UK dealers are paying {m(par['send'], 0)} per pound for transfers to Nigeria, about {abs(gap):.1f}% "
               f"{'above' if gap >= 0 else 'below'} the official central rate.")

amounts = [50, 100, 200, 500, 1000, 2000]
conv = "".join(f'<tr><td>£{a:,}</td><td class="n">{m(a * mid, 0)}</td><td class="n">{m(a * par["send"], 0)}</td></tr>' for a in amounts)
rows = []
for i, (d, v) in enumerate(reversed(hist[-10:])):
    older = hist[-10:][::-1][i + 1][1] if i + 1 < len(hist[-10:]) else None
    ch = f"{(v - older) / older * 100:+.2f}%" if older else "—"
    rows.append(f'<tr><td>{datetime.date.fromisoformat(d).strftime("%a %-d %b %Y")}</td><td class="n">{m(v)}</td><td class="n">{ch}</td></tr>')
upd = par["updated"]
upd_s = datetime.date.fromisoformat(upd[:10]).strftime("%-d %B %Y") + (f", {upd[11:16]}" if len(upd) > 10 else "")

faq = [
    ("What is the pound to naira rate today?", f"The official Central Bank of Nigeria central rate is {m(mid)} per £1 (published {nice(cbn['date'])}). UK dealers are paying about {m(par['send'], 0)} per £1 for transfers to Nigeria."),
    ("Why is the parallel rate different from the CBN rate?", "The CBN rate comes from trading between banks in the official market. The parallel rate is quoted by informal dealers and reflects cash supply and demand on the day. Read our guide to the official and parallel rates."),
    ("Which rate will I get if I send money with an app?", "Regulated transfer apps pay out in naira at their own rate, which is based on the official market rate minus their margin. Compare the final naira amount from two or three providers before you send."),
]
ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}

body = f"""<p class="crumbs"><a href="/">Home</a> › Pound to Naira today</p>
<h1>Pound to Naira today: {today.strftime('%A %-d %B %Y')}</h1>
<p class="meta">Updated {today.strftime('%-d %B %Y')} · Official CBN rate published {nice(cbn['date'])} · UK parallel rate updated {upd_s}</p>
<div class="tablewrap"><table>
<thead><tr><th>Rate</th><th class="n">Naira per £1</th></tr></thead>
<tbody>
<tr><td><strong>CBN central (official)</strong></td><td class="n"><strong>{m(mid)}</strong></td></tr>
<tr><td>CBN buying</td><td class="n">{m(g['buy'])}</td></tr>
<tr><td>CBN selling</td><td class="n">{m(g['sell'])}</td></tr>
<tr><td><strong>UK parallel: send £1, get</strong></td><td class="n"><strong>{m(par['send'], 0)}</strong></td></tr>
<tr><td>UK parallel: buy £1 for</td><td class="n">{m(par['buy'], 0)}</td></tr>
</tbody></table></div>

<h2>Today's summary</h2>
<p>{' '.join(summary)}</p>

<h2>How much is my money worth?</h2>
<div class="tablewrap"><table>
<thead><tr><th>You send</th><th class="n">At CBN rate</th><th class="n">At UK parallel rate</th></tr></thead>
<tbody>{conv}</tbody></table></div>
<p>These figures are before fees. A transfer provider will apply its own exchange rate and may charge a fee, so the amount that arrives will be lower. Use the <a href="/#converter">converter</a> for other amounts and currencies, and see <a href="/guides/true-cost-of-a-transfer">how to work out the true cost of a transfer</a>.</p>

<h2>Official GBP/NGN rate: recent days</h2>
<div class="tablewrap"><table>
<thead><tr><th>CBN date</th><th class="n">Central rate</th><th class="n">Change</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p>A positive change means each pound buys more naira (the naira weakened). See the <a href="/#history">30-day chart</a> on our rates page.</p>

<h2>Which rate should I use?</h2>
<p>The <strong>CBN central rate</strong> is the official benchmark used by banks and by licensed money transfer operators when they pay out in Nigeria. The <strong>UK parallel rate</strong> shows what informal dealers are quoting for pounds. Dealing with unregulated dealers carries real risk, so most people are better off comparing regulated transfer apps. Our guide to <a href="/guides/cbn-rate-vs-parallel-rate">the official and parallel rates</a> explains the difference.</p>

<h2>Questions</h2>
{''.join(f'<h3>{q}</h3><p>{a}</p>' for q, a in faq)}

<div class="note"><p>Rates are for information only and are not an offer to buy or sell currency, or financial advice. Always confirm the rate and fees with your provider before you send money. NairaExchangeRate.com never handles money.</p></div>
"""

meta = {"title": f"Pound to Naira today ({today.strftime('%-d %b %Y')}): GBP to NGN rate",
        "description": f"Pound to naira rate today, {today.strftime('%-d %B %Y')}: official CBN GBP/NGN rate {m(mid)}, UK parallel rate {m(par['send'], 0)}, recent history and conversions.",
        "path": "pound-to-naira-today", "kind": "page"}
open(os.path.join(ROOT, "pound-to-naira-today.html"), "w", encoding="utf-8").write(
    page(meta, body, f'<script type="application/ld+json">{json.dumps(ld)}</script>\n'))
print("wrote pound-to-naira-today.html:", " ".join(summary))
