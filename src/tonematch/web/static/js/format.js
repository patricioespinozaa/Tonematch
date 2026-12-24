/* Numbers, file sizes and names as the views show them (Spanish format). */

export const nf1 = new Intl.NumberFormat("es", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const nf2 = new Intl.NumberFormat("es", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const nf0 = new Intl.NumberFormat("es", { maximumFractionDigits: 0 });
/** One decimal and its sign, with no sign for what rounds to zero. */
export function signed(v) {
  const text = nf1.format(Math.abs(v));
  return text === "0,0" ? text : (v > 0 ? "+" : "−") + text;
}
export const clamp01 = (x) => Math.max(0, Math.min(1, x));
export const pct = (x) => `${(clamp01(x) * 100).toFixed(2)}%`;

export function fileSize(bytes) {
  if (bytes < 1024 * 1024) return `${nf0.format(bytes / 1024)} KB`;
  return `${nf1.format(bytes / 1024 / 1024)} MB`;
}

export function stem(name) { return name.replace(/\.[^.]+$/, ""); }
