// Live GBP -> NGN transfer quotes for /send-money-to-nigeria.
// Runs on Netlify (not in the browser). Results are cached at Netlify's edge for an hour.
// Source 1 (needs no key): Wise's public quote for Wise itself.
// Source 2 (optional): Wise's comparison API, which estimates other providers' prices.
//   It needs a read-only Wise API token saved in Netlify as the environment variable WISE_API_TOKEN.
const AMOUNTS = [100, 500, 1000];
const WISE = "https://api.wise.com";

async function getJson(url, opts = {}) {
  const r = await fetch(url, { ...opts, signal: AbortSignal.timeout(8000) });
  if (!r.ok) throw new Error(`${url.split("?")[0]} -> HTTP ${r.status}`);
  return r.json();
}

async function wiseQuote(amount) {
  const q = await getJson(`${WISE}/v3/quotes/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sourceCurrency: "GBP", targetCurrency: "NGN", sourceAmount: amount }),
  });
  const opts = (q.paymentOptions || []).filter(o => !o.disabled && o.payOut === "BANK_TRANSFER");
  const best = opts.find(o => o.payIn === "BANK_TRANSFER") || opts[0];
  if (!best) throw new Error("no Wise payment option");
  return { alias: "wise", name: "Wise", received: best.targetAmount, fee: best.fee?.total ?? null,
           rate: q.rate, deliveryText: best.formattedEstimatedDelivery || null, collected: new Date().toISOString() };
}

function hours(iso) {
  if (!iso) return null;
  const m = /P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?/.exec(iso);
  return m ? (+(m[1] || 0)) * 24 + (+(m[2] || 0)) + (+(m[3] || 0)) / 60 : null;
}

async function comparison(amount, token) {
  const qs = `sourceCurrency=GBP&targetCurrency=NGN&sendAmount=${amount}&sourceCountry=GB&targetCountry=NG`;
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  let data;
  try { data = await getJson(`${WISE}/v4/comparisons/?${qs}`, { headers }); }
  catch (e) { if (!token) throw e; data = await getJson(`${WISE}/2026Q4/comparisons?${qs}`, { headers }); }
  const out = [];
  for (const p of data.providers || []) {
    const quotes = (p.quotes || []).filter(q => q && (q.receivedAmount ?? q.targetAmount) != null);
    if (!quotes.length) continue;
    quotes.sort((a, b) => (b.receivedAmount ?? b.targetAmount) - (a.receivedAmount ?? a.targetAmount));
    const q = quotes[0];
    const d = q.deliveryEstimation?.duration;
    out.push({ alias: p.alias, name: p.name, type: p.type, received: q.receivedAmount ?? q.targetAmount,
               fee: q.fee ?? null, rate: q.rate ?? null, collected: q.dateCollected || null,
               deliveryMaxHours: d ? hours(d.max) : null });
  }
  return out;
}

export default async () => {
  const token = process.env.WISE_API_TOKEN || "";
  const result = { updated: new Date().toISOString(), amounts: {}, sources: [], errors: [] };
  for (const amount of AMOUNTS) {
    let providers = [];
    try { providers = await comparison(amount, token); if (providers.length) result.sources.push("comparison"); }
    catch (e) { result.errors.push(`comparison ${amount}: ${e.message}`); }
    if (!providers.some(p => p.alias === "wise")) {
      try { providers.push(await wiseQuote(amount)); result.sources.push("wise-quote"); }
      catch (e) { result.errors.push(`wise quote ${amount}: ${e.message}`); }
    }
    providers.sort((a, b) => b.received - a.received);
    result.amounts[amount] = providers;
  }
  result.sources = [...new Set(result.sources)];
  if (result.errors.length) console.log("compare errors:", result.errors.join(" | "));
  console.log("compare ok:", AMOUNTS.map(a => `${a}:${result.amounts[a].length}`).join(" "));
  delete result.errors;
  const ok = Object.values(result.amounts).some(l => l.length);
  return new Response(JSON.stringify(result), {
    status: ok ? 200 : 502,
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "public, max-age=300",
      "Netlify-CDN-Cache-Control": ok ? "public, s-maxage=3600, stale-while-revalidate=3600" : "public, s-maxage=300",
    },
  });
};

export const config = { path: "/api/compare" };
