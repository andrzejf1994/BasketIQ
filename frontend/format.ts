import { html } from "lit";
export type Row = Record<string, unknown>;
export const rows = (v: unknown): Row[] => (Array.isArray(v) ? v : []);
export const ratio = (v: unknown) =>
  typeof v === "object" && v && "numerator" in v
    ? Number(v.numerator) / Number((v as Row).denominator)
    : Number(v);
export function minor(raw: string) {
  const [whole, part = ""] = raw.replace(",", ".").split(".");
  if (!/^-?\d+(?:[.,]\d{1,2})?$/.test(raw)) throw Error("Invalid currency amount");
  return Number(whole + part.padEnd(2, "0"));
}
export function localDay(zone?: string) {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: zone }).format(new Date());
}
export function dateLabel(raw: unknown, zone?: string) {
  const v = String(raw ?? "");
  if (!/^\d{4}-\d\d-\d\d/.test(v)) return v || "—";
  if (/[Zz]$|[+-]\d\d:?\d\d$/.test(v) && Number.isFinite(Date.parse(v)))
    return new Intl.DateTimeFormat("pl-PL", {
      timeZone: zone,
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(v));
  return v.slice(0, 10).split("-").reverse().join(".") + (v.length > 10 ? " " + v.slice(11, 16) : "");
}
export function retailer(v: unknown) {
  return (
    (
      {
        lidl_plus: "Lidl Plus",
        biedronka: "Biedronka",
        rossmann: "Rossmann", dm:"dm", action:"Action", zabka:"Żabka",
        kaufland: "Kaufland",
        manual: "Zakupy ręczne",
      } as Record<string, string>
    )[String(v)] ?? String(v ?? "—")
  );
}
const icons: Record<string, string> = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  receipts: "M5 3h14v18l-3-2-4 2-4-2-3 2z M9 8h6 M9 12h6",
  products: "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M8 5l9 5",
  analytics: "M4 20V10m8 10V4m8 16v-7",
  coupons: "M3 3h10l9 9-10 10-9-9z M8 8h.1",
  shopping: "M2 4h3l3 12h11l3-9H6 M9 20h.1 M18 20h.1",
  settings: "M3 6h4m4 0h10M3 12h11m4 0h3M3 18h4m4 0h10M7 4h4v4H7zM14 10h4v4h-4zM7 16h4v4H7z",
  reload: "M20 5v6h-6 M20 11a8 8 0 1 0-1 6",
  search: "M17 17l5 5 M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0",
  wallet: "M20 7H4V5l13-3v5 M4 7v13h16V7 M20 12h-6v4h6",
};
export const icon = (name: string) =>
  html`<svg
    width="19"
    height="19"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.85"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d=${icons[name]} />
  </svg>`;
