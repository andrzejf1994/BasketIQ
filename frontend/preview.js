// Synthetic household for offline visual regression. Never imported by the panel.
export function preview(panel) {
  const shops = ["biedronka", "lidl_plus", "rossmann", "kaufland"];
  const accounts = shops.map((retailer, i) => ({
    retailer,
    id: "s" + i,
    name: ["Biedronka", "Lidl Plus", "Rossmann", "Kaufland"][i],
    enabled: true,
    activation: i < 2,
    sync: {
      status: "success",
      features: { receipts: { status: "success", last_success: "2026-12-13T16:30:00Z" } },
    },
  }));
  const categories = [
    "Nabiał i jaja",
    "Warzywa",
    "Mięso i wędliny",
    "Pieczywo",
    "Chemia gospodarcza",
    "Inne",
  ].map((name, i) => ({ name, id: "c" + i }));
  const amounts = [10212, 4582, 7780, 2620, 12398, 3750, 8140, 10380, 5940, 2800, 15100, 6370, 8320];
  const total = amounts.reduce((a, b) => a + b),
    currency = "PLN";
  const date = (i) => "2026-12-" + String(13 - i).padStart(2, "0");
  const receipts = amounts.map((total, i) => ({
    total,
    currency,
    purchased: date(i) + "T17:35:00+01:00",
    retailer: shops[i % 4],
    account: "s" + (i % 4),
    account_name: accounts[i % 4].name,
    store_name: ["Warszawa · Mokotów", "Warszawa · Wola", "Warszawa · Centrum", "Warszawa · Ursynów"][i % 4],
    complete: true,
    item_count: 5 + i,
    external: String(i),
    savings: 398 + i * 55,
  }));
  const names = ["Mleko 3,2%", "Chleb żytni", "Jaja z wolnego wybiegu", "Ser żółty gouda", "Kawa ziarnista"];
  const products = names.map((canonical_name, i) => ({
    canonical_name,
    canonical: "p" + i,
    name: ["ML MLEKO 3,2% 1L", "CHLEB ZYTNI 500G", "JAJA M 10 SZT", "SER GOUDA 250G", "KAWA ARABICA 1KG"][i],
    retailer: shops[i % 2],
    sample_item: "i" + i,
    occurrences: 16 - i,
    amount: [6384, 5480, 8290, 6850, 18990][i],
    currency,
    last_purchase: date(i),
  }));
  const series = shops.slice(0, 2).map((retailer, i) => {
    const prices = i ? [409, 419, 389, 399, 429, 399] : [399, 389, 419, 409, 399, 379];
    return {
      retailer,
      currency,
      name: products[0].name,
      unit: "l",
      last: prices[0],
      min: Math.min(...prices),
      max: Math.max(...prices),
      average: prices.reduce((s, n) => s + n) / 6,
      median: i ? 404 : 399,
      observations: 6,
      history: prices.map((price, j) => ({
        date: date(2 * j + i),
        price,
        account: "s" + i,
        external: String(j),
      })),
    };
  });
  const coupons = ["Masło ekstra 200 g", "Warzywa i owoce", "Kawa ziarnista 1 kg"].map((title, i) => ({
    title,
    kind: "coupon",
    status: i ? "active" : "available",
    account: "s0",
    retailer: shops[0],
    external: "e" + i,
    end: "2026-12-1" + (4 + i),
    free: true,
  }));
  const suggestions = ["Mleko", "Masło", "Chleb"].map((name, i) => ({
    id:"q"+i,equivalent:"g"+i,
    name,
    quantity: String(i + 1),
    unit: "szt.",
    status: "pending",
    predicted: "2026-12-1" + (4 + i),
  }));
  const data = {
    directory: {
      accounts,
      categories,
      products: products.map((r) => ({ name: r.canonical_name, id: r.canonical })),
    },
    overview: {
      currency_totals: [
        {
          currency,
          actual_paid: total,
          known_savings: receipts.reduce((s, r) => s + r.savings, 0),
          receipts: 13,
          average_basket: { numerator: total, denominator: 13 },
        },
      ],
      comparison: [
        {
          currency,
          change_percent: { numerator: 100 * (total - 111000), denominator: 111000 },
          previous_period: 111000,
          current: total,
        },
      ],
      daily: amounts.map((actual_paid, i) => ({ period: date(i), currency, actual_paid, receipts: 1 })),
      retailer: shops.map((target, i) => ({
        target,
        currency,
        amount: amounts.reduce((a, n, j) => a + (j % 4 === i ? n : 0), 0),
      })),
      category: categories.map(({ id: target }, i) => ({
        target,
        currency,
        amount: [25200, 21400, 18450, 14800, 11230, total - 91080][i],
      })),
    },
    budgets: [
      {
        name: "Budżet domowy",
        amount: 240000,
        currency,
        actual: total,
        remaining: 240000 - total,
        forecast: { numerator: total * 31, denominator: 13 },
        utilized_percent: { numerator: 100 * total, denominator: 240000 },
      },
    ],
    receipts,
    products,
    prices: series,
    coupons,
    suggestions,
    upcoming: { coupons, suggestions },
    receipt: {
      ...receipts[0],
      reconciliation: { status: "reconciled", difference: 0, product_expenditure: 10212 },
      items: products.map((r, i) => ({
        ...r,
        id: r.sample_item,
        price: [399, 599, 1299, 915, 6999][i],
        quantity: i ? "1" : "2",
        unit: i ? "piece" : "l",
        paid: [798, 599, 1299, 915, 6601][i],
        effective_price: [399, 599, 1299, 915, 6601][i],
        allocated: i === 4 ? 398 : null,
      })),
    },
  };
  const seen = [];
  panel.hass = {
    config: { time_zone: "Europe/Warsaw" },
    themes: { darkMode: false },
    language: "pl",
    states: {},
    callWS: async (message) => {
      seen.push(message);
      const value = data[message.view] ?? [];
      return Array.isArray(value) ? value.slice(0, message.limit ?? 25) : value;
    },
  };
  document.body.append(panel);
  return seen;
}
