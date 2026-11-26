export function formatPercentageTenths(tenths) {
  const value = BigInt(tenths);
  const sign = value < 0n ? "-" : "";
  const absolute = value < 0n ? -value : value;
  const whole = new Intl.NumberFormat("pt-BR").format(absolute / 10n);
  return `${sign}${whole},${absolute % 10n}%`;
}
