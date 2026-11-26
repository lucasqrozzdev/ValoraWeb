import { formatDate } from "../configuration/formatting";

export { formatDate };

export function formatPercentBasisPoints(value) {
  if (value === null || value === undefined) return "Não aplicável";
  const sign = value < 0 ? "-" : "";
  const absolute = Math.abs(value);
  const integer = Math.floor(absolute / 100);
  const fraction = String(absolute % 100).padStart(2, "0");
  return `${sign}${integer.toLocaleString("pt-BR")},${fraction}%`;
}

export function formatMonth(value) {
  const [year, month] = value.split("-");
  const monthNames = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
  ];
  return `${monthNames[Number(month) - 1]} de ${year}`;
}
