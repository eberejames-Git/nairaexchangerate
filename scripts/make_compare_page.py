"""Build /send-money-to-nigeria (compare transfer providers) from the site data.

Usage:  python3 scripts/make_compare_page.py   (update_site.py runs it automatically)
The daily part (benchmark from the CBN rate) is written here; live provider quotes are
loaded in the visitor's browser from /api/compare (netlify/functions/compare.mjs).
"""
import json, re, os, datetime, sys, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pages import page, nice

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.loads(re.search(r'id="site-data">(.*?)</script>', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(), re.S).group(1))
cbn = D["cbn"]
mid = cbn["rates"]["gbp"]["middle"]
today = datetime.date.today()
P = {p["name"]: p for p in D.get("partners", []) if p.get("url")}


def link(name, home, label=None):
    """Partner link (sponsored) if we have one, otherwise a plain link to the provider."""
    label = label or name
    if name in P:
        url = P[name]["url"].replace("pubref:partner-panel", "pubref:compare")
        return f'<a href="{H.escape(url)}" target="_blank" rel="sponsored noopener">{label}</a>'
    return f'<a href="{home}" target="_blank" rel="nofollow noopener">{label}</a>'


# Provider directory: facts kept general on purpose; live prices come from the table above it.
PROVIDERS = [
    ("Wise", "https://wise.com/gb/send-money/send-money-to-nigeria", "Online / app", "Nigerian bank account",
     "Shows the fee and exchange rate upfront before you pay."),
    ("LemFi", "https://lemfi.com", "App", "Nigerian bank account",
     "Built for the African diaspora." + (f" New users: code <strong>{P['LemFi']['code']}</strong>." if P.get("LemFi", {}).get("code") else "")),
    ("Taptap Send", "https://www.taptapsend.com", "App", "Nigerian bank account",
     "Advertises no transfer fee; its margin is in the exchange rate." + (f" New users: code <strong>{P['Taptap Send']['code']}</strong>." if P.get("Taptap Send", {}).get("code") else "")),
    ("Remitly", "https://www.remitly.com/gb/en/nigeria", "App / online", "Bank account, cash pickup", "Choice of faster or cheaper delivery options."),
    ("WorldRemit", "https://www.worldremit.com/en/nigeria", "App / online", "Bank account, cash pickup", "Wide range of payout options."),
    ("Western Union", "https://www.westernunion.com/gb/en/send-money-to-nigeria.html", "Online / agents", "Bank account, cash pickup",
     "Large agent network for cash collection."),
    ("MoneyGram", "https://www.moneygram.com/gbr/en/send-money-to-nigeria", "Online / agents", "Bank account, cash pickup",
     "Cash pickup at agent locations."),
    ("UK high-street bank", None, "Branch / online banking", "Nigerian bank account (SWIFT)",
     "Usually slowest and most expensive; intermediary banks may take a cut."),
]

rows = ""
for name, home, how, payout, note in PROVIDERS:
    cell = link(name, home) if home else name
    tag = ' <span class="tag">Partner</span>' if name in P else ""
    rows += f"<tr><td><strong>{cell}</strong>{tag}</td><td>{how}</td><td>{payout}</td><td>{note}</td></tr>"

bench = ""
for amt in (100, 500, 1000):
    perfect = amt * mid
    bench += (f'<tr><td>£{amt:,}</td><td class="n">₦{perfect:,.0f}</td><td class="n">₦{perfect*0.99:,.0f}+</td>'
              f'<td class="n">below ₦{perfect*0.97:,.0f}</td></tr>')

partner_links = {n: (p["url"].replace("pubref:partner-panel", "pubref:compare")) for n, p in P.items()}
DIR = [{"name": n, "partner": n in P, "payout": payout,
        "url": (P[n]["url"].replace("pubref:partner-panel", "pubref:compare") if n in P else home)}
       for n, home, how, payout, note in PROVIDERS]
ALIASES = {"wise": "Wise", "lemfi": "LemFi", "taptap-send": "Taptap Send", "taptapsend": "Taptap Send"}

body = f"""<p class="crumbs"><a href="/">Home</a> › Compare money transfers</p>
<h1>Compare ways to send money from the UK to Nigeria</h1>
<p class="meta">Updated {today.strftime('%A %-d %B %Y')} · Benchmark uses the official CBN rate of {nice(cbn['date'])}</p>
<p class="lede">The cheapest way to send money is the one where the most naira arrives. Compare providers by the <strong>final amount received</strong>, not by the fee alone.</p>

<section id="live" class="live" aria-live="polite">
  <h2>Live quotes</h2>
  <div class="amts" role="group" aria-label="Amount to send">
    <button type="button" data-a="100">Send £100</button><button type="button" data-a="500" aria-pressed="true">Send £500</button><button type="button" data-a="1000">Send £1,000</button>
  </div>
  <div id="liveBody"><p class="muted">Loading today's quotes…</p></div>
</section>

<h2>Is my quote fair? Today's benchmark</h2>
<p>Use these figures to judge any quote you are offered. They are based on today's official CBN rate of <strong>₦{mid:,.2f} per £1</strong>, which is close to the mid-market rate. The amounts are what should arrive after all fees.</p>
<div class="tablewrap"><table>
<thead><tr><th>You send</th><th class="n">Perfect (no fees)</th><th class="n">Good deal</th><th class="n">Expensive</th></tr></thead>
<tbody>{bench}</tbody></table></div>
<p class="muted">"Good deal" means a total cost under 1%; "Expensive" means you are losing more than 3%. See <a href="/guides/true-cost-of-a-transfer">how to work out the true cost of a transfer</a>.</p>

<h2>Providers at a glance</h2>
<div class="tablewrap"><table class="dir">
<thead><tr><th>Provider</th><th>How you send</th><th>Recipient gets it in</th><th>Worth knowing</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p class="muted">Payout options and offers change; check in the provider's app before you send. Before you use any provider, check it on the <a href="https://register.fca.org.uk" target="_blank" rel="noopener">FCA register</a>.</p>

<h2>How to choose</h2>
<ul>
<li><strong>For the most naira:</strong> compare the amount received from two or three providers at the same time, for the amount you actually plan to send.</li>
<li><strong>For speed:</strong> transfer apps usually pay into Nigerian bank accounts within minutes once your account is verified. Bank SWIFT transfers can take days.</li>
<li><strong>For cash collection:</strong> choose a provider with cash pickup, such as Western Union, MoneyGram, Remitly or WorldRemit.</li>
<li><strong>For large amounts:</strong> small differences in the rate matter more than fixed fees. Check limits and whether you will need to show where the money came from.</li>
<li><strong>First transfer offers</strong> can be generous, but check the normal rate for next time.</li>
</ul>
<p>Since May 2026, CBN rules require licensed money transfer operators to pay out in naira. Read our guide to <a href="/guides/send-money-uk-to-nigeria">sending money from the UK to Nigeria</a> and <a href="/guides/avoid-currency-exchange-scams">how to avoid scams</a>.</p>

<div class="note"><p><strong>How this comparison works.</strong> Live quotes are estimates for a bank transfer from a UK account to a Nigerian bank account. They come from Wise's public pricing and, where shown, Wise's comparison data, which Wise collects from other providers' websites about once an hour. Wise is one of the providers compared and is one of our partners. Providers marked <span class="tag">Partner</span> may pay us if you sign up through our link, at no extra cost to you. This never changes the order: quotes are sorted only by how much naira arrives. NairaExchangeRate.com is run by PluxelSystems Limited, which is not authorised by the FCA, does not give financial advice and never handles money. Always confirm the final amount in the provider's app before you pay.</p></div>
"""

style = """<style>
.live{background:var(--page);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:20px 0}
.live h2{margin-top:0}
.amts{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 12px}
.amts button{font:inherit;font-weight:700;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);border-radius:999px;padding:6px 14px;cursor:pointer}
.amts button[aria-pressed="true"]{background:var(--red);border-color:var(--red);color:#fff}
.muted{color:var(--muted);font-size:.9rem}
.tag{display:inline-block;font-size:.7rem;font-weight:800;text-transform:uppercase;letter-spacing:.05em;background:var(--red-soft);color:var(--red);border-radius:999px;padding:1px 8px;vertical-align:middle}
.badge{display:inline-block;font-size:.72rem;font-weight:800;background:#0a7a3d;color:#fff;border-radius:999px;padding:1px 8px;margin-left:6px}
table.dir td{font-size:.92rem}
.go{white-space:nowrap}
.live tr.divider td{background:var(--red-soft);font-size:.8rem;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.badge{white-space:nowrap}
.sub{display:none;font-size:.82rem;color:var(--muted);margin-top:4px}
@media (max-width:600px){.live .wide{display:none}.sub{display:block}.go{white-space:normal}.live td,.live th{padding:8px 6px}}
</style>"""

script = """<script>
(function(){
  var PARTNER = __PARTNER__, ALIAS = __ALIAS__, MID = __MID__, DIR = __DIR__;
  var data = null, amt = 500;
  function fmt(n){ return "₦" + Math.round(n).toLocaleString("en-GB"); }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]; }); }
  function speed(p){
    if (p.deliveryText) return esc(p.deliveryText);
    var h = p.deliveryMaxHours; if (h == null) return "—";
    if (h <= 1) return "Within an hour"; if (h <= 24) return "Within a day"; return "Up to " + Math.ceil(h/24) + " days";
  }
  function key(s){ return String(s || "").toLowerCase().replace(/[^a-z0-9]/g, ""); }
  function render(){
    var box = document.getElementById("liveBody");
    var list = ((data && data.amounts && data.amounts[amt]) || []).slice().sort(function(a, b){ return b.received - a.received; });
    var perfect = amt * MID, fastest = null, seen = {};
    list.forEach(function(p){ if (p.deliveryMaxHours != null && (fastest == null || p.deliveryMaxHours < fastest.deliveryMaxHours)) fastest = p; });
    function dirFor(p){
      var n = key(ALIAS[p.alias] || p.name);
      for (var i = 0; i < DIR.length; i++) if (key(DIR[i].name) === n) return DIR[i];
      return null;
    }
    var rows = list.map(function(p, i){
      var d = dirFor(p), name = d ? d.name : (ALIAS[p.alias] || p.name), url = d && d.url;
      if (d) seen[d.name] = 1;
      var cost = (perfect - p.received) / perfect * 100;
      var badges = (i === 0 && list.length > 1 ? '<span class="badge">Most naira</span>' : "") + (fastest === p && list.length > 1 ? '<span class="badge">Fastest</span>' : "");
      var fee = p.fee != null ? "£" + Number(p.fee).toFixed(2) : "—", c = isFinite(cost) ? cost.toFixed(1) + "%" : "—";
      return "<tr><td><strong>" + esc(name) + "</strong>" + (d && d.partner ? ' <span class="tag">Partner</span>' : "") + badges +
        '<span class="sub">Fee ' + fee + " · " + speed(p) + "</span></td>" +
        '<td class="n"><strong>' + fmt(p.received) + "</strong></td>" +
        '<td class="n wide">' + fee + "</td>" +
        '<td class="n wide">' + c + "</td>" +
        '<td class="wide">' + speed(p) + "</td>" +
        '<td class="go">' + (url ? '<a href="' + esc(url) + '" target="_blank" rel="' + (d.partner ? "sponsored" : "nofollow") + ' noopener">Get quote →</a>' : "") + "</td></tr>";
    }).join("");
    var rest = DIR.filter(function(d){ return !seen[d.name]; });
    if (rest.length){
      rows += '<tr class="divider"><td colspan="6">' + (list.length ? "No live quote yet: check the amount in their app" : "Live quotes are loading or unavailable: check each provider for today’s amount") + "</td></tr>";
      rows += rest.map(function(d){
        return "<tr><td><strong>" + esc(d.name) + "</strong>" + (d.partner ? ' <span class="tag">Partner</span>' : "") +
          '<span class="sub">' + esc(d.payout) + "</span></td>" +
          '<td class="n muted">—</td><td class="n wide muted">—</td><td class="n wide muted">—</td><td class="wide muted">' + esc(d.payout) + "</td>" +
          '<td class="go">' + (d.url ? '<a href="' + esc(d.url) + '" target="_blank" rel="' + (d.partner ? "sponsored" : "nofollow") + ' noopener">Check today’s rate →</a>' : "") + "</td></tr>";
      }).join("");
    }
    var note = list.length ? 'Live figures are estimates for a bank-to-bank transfer of £' + amt.toLocaleString("en-GB") + ", checked " +
      new Date(data.updated).toLocaleString("en-GB", {day:"numeric", month:"short", hour:"2-digit", minute:"2-digit"}) +
      '. Sorted by naira received. \"Cost vs CBN\" compares with the official CBN rate, so a provider can be slightly above or below it.' : "Compare the amount received in each app against today’s benchmark below.";
    box.innerHTML = '<div class="tablewrap"><table><thead><tr><th>Provider</th><th class="n">Recipient gets</th><th class="n wide">Fee</th><th class="n wide">Cost vs CBN</th><th class="wide">Speed / payout</th><th></th></tr></thead><tbody>' + rows + "</tbody></table></div>" +
      '<p class="muted">' + note + "</p>";
  }
  document.querySelectorAll(".amts button").forEach(function(b){
    b.addEventListener("click", function(){
      amt = +b.getAttribute("data-a");
      document.querySelectorAll(".amts button").forEach(function(x){ x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      render();
    });
  });
  fetch("/api/compare").then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ data = j; render(); }).catch(function(){ render(); });
})();
</script>"""
script = (script.replace("__PARTNER__", json.dumps(partner_links)).replace("__ALIAS__", json.dumps(ALIASES))
          .replace("__MID__", json.dumps(mid)).replace("__DIR__", json.dumps(DIR)))

ld = {"@context": "https://schema.org", "@type": "WebPage", "name": "Compare ways to send money from the UK to Nigeria",
      "dateModified": today.isoformat(), "publisher": {"@type": "Organization", "name": "PluxelSystems Limited"}}
meta = {"title": "Compare money transfers to Nigeria from the UK (today)",
        "description": f"Compare Wise, LemFi, Taptap Send, Remitly, WorldRemit, Western Union and more for sending money to Nigeria. Live quotes and today's fair-rate benchmark, updated {today.strftime('%-d %B %Y')}.",
        "path": "send-money-to-nigeria", "kind": "page"}
out = page(meta, body, style + f'\n<script type="application/ld+json">{json.dumps(ld)}</script>\n').replace("</body>", script + "\n</body>")
open(os.path.join(ROOT, "send-money-to-nigeria.html"), "w", encoding="utf-8").write(out)
print("wrote send-money-to-nigeria.html")
