const MONTH_NAMES = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];

const PERIOD_QUERY_NAMES = {
  current: "atual",
  month: "mes",
  previous: "passado",
  next: "proximo",
  last12: "ultimos12",
  custom: "personalizado",
  today: "hoje",
  week: "semana",
  all: "todo",
};

function pad(value) {
  return String(value).padStart(2, "0");
}

function formatISODate(year, month, day) {
  return `${String(year).padStart(4, "0")}-${pad(month)}-${pad(day)}`;
}

function daysInMonth(year, month) {
  if (month === 2) {
    const leapYear = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    return leapYear ? 29 : 28;
  }
  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}

function parseISODate(value) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return null;
  }
  const [year, month, day] = value.split("-").map(Number);
  if (
    year < 1
    || month < 1
    || month > 12
    || day < 1
    || day > daysInMonth(year, month)
  ) {
    return null;
  }
  return { year, month, day };
}

function monthPeriod(year, month, preset = "month") {
  const monthIndex = year * 12 + month - 1;
  const normalizedYear = Math.floor(monthIndex / 12);
  const normalizedMonth = (monthIndex % 12) + 1;
  return {
    type: "month",
    preset,
    year: normalizedYear,
    month: normalizedMonth,
    start: formatISODate(normalizedYear, normalizedMonth, 1),
    end: formatISODate(
      normalizedYear,
      normalizedMonth,
      daysInMonth(normalizedYear, normalizedMonth),
    ),
  };
}

function datePartsInTimeZone(now, timeZone) {
  const parts = new Intl.DateTimeFormat("en-US", {
    day: "numeric",
    month: "numeric",
    timeZone: timeZone || "UTC",
    year: "numeric",
  }).formatToParts(now);
  return {
    year: Number(parts.find((part) => part.type === "year")?.value),
    month: Number(parts.find((part) => part.type === "month")?.value),
    day: Number(parts.find((part) => part.type === "day")?.value),
  };
}

function shiftCalendarDate(dateParts, offset) {
  const date = new Date(Date.UTC(
    dateParts.year,
    dateParts.month - 1,
    dateParts.day + offset,
  ));
  return {
    year: date.getUTCFullYear(),
    month: date.getUTCMonth() + 1,
    day: date.getUTCDate(),
  };
}

export function getPeriodKey(period) {
  return `${period.start}|${period.end}`;
}

export function getCurrentMonthPeriod(
  now = new Date(),
  timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone,
) {
  const { month, year } = datePartsInTimeZone(now, timeZone);
  return monthPeriod(year, month, "current");
}

export function shiftMonth(period, offset) {
  return monthPeriod(period.year, period.month + offset);
}

export function createPresetPeriod(
  preset,
  currentPeriod,
  now = new Date(),
  timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone,
) {
  if (preset === "today") {
    const today = datePartsInTimeZone(now, timeZone);
    const date = formatISODate(today.year, today.month, today.day);
    return { type: "day", preset, start: date, end: date };
  }
  if (preset === "week") {
    const today = datePartsInTimeZone(now, timeZone);
    const weekday = new Date(Date.UTC(today.year, today.month - 1, today.day))
      .getUTCDay();
    const daysSinceMonday = (weekday + 6) % 7;
    const monday = shiftCalendarDate(today, -daysSinceMonday);
    const sunday = shiftCalendarDate(monday, 6);
    return {
      type: "week",
      preset,
      start: formatISODate(monday.year, monday.month, monday.day),
      end: formatISODate(sunday.year, sunday.month, sunday.day),
    };
  }
  if (preset === "current") return getCurrentMonthPeriod(now, timeZone);
  if (preset === "all") {
    return { type: "all", preset, start: null, end: null };
  }
  if (preset === "previous") {
    return monthPeriod(currentPeriod.year, currentPeriod.month - 1, "previous");
  }
  if (preset === "next") {
    return monthPeriod(currentPeriod.year, currentPeriod.month + 1, "next");
  }
  if (preset === "last12") {
    const firstMonthIndex = currentPeriod.year * 12 + currentPeriod.month - 1 - 11;
    const year = Math.floor(firstMonthIndex / 12);
    const month = (firstMonthIndex % 12) + 1;
    return {
      type: "last12",
      preset: "last12",
      start: formatISODate(year, month, 1),
      end: currentPeriod.end,
    };
  }
  throw new Error("Período predefinido inválido.");
}

export function formatPeriodDate(value) {
  const parsed = parseISODate(value);
  if (!parsed) return value;
  return `${pad(parsed.day)}/${pad(parsed.month)}/${String(parsed.year).padStart(4, "0")}`;
}

export function formatPeriodLabel(period) {
  if (period.preset === "today") return formatPeriodDate(period.start);
  if (period.preset === "week") {
    return `${formatPeriodDate(period.start)} - ${formatPeriodDate(period.end)}`;
  }
  if (period.preset === "all") return "Todo o período";
  if (period.type === "last12") return "Últimos 12 meses";
  if (period.type === "custom") {
    return `${formatPeriodDate(period.start)} a ${formatPeriodDate(period.end)}`;
  }
  const name = MONTH_NAMES[period.month - 1];
  return `${name[0].toLocaleUpperCase("pt-BR")}${name.slice(1)} de ${period.year}`;
}

export function validateCustomPeriod(start, end) {
  if (!start || !end) {
    return { valid: false, error: "Informe as datas inicial e final." };
  }
  const startDate = parseISODate(start);
  const endDate = parseISODate(end);
  if (!startDate || !endDate) {
    return { valid: false, error: "Informe datas válidas no formato DD/MM/AAAA." };
  }
  if (start > end) {
    return {
      valid: false,
      error: "A data inicial não pode ser posterior à data final.",
    };
  }
  const maximumYear = startDate.year + 5;
  const maximumDay = Math.min(
    startDate.day,
    daysInMonth(maximumYear, startDate.month),
  );
  const maximumEnd = formatISODate(
    maximumYear,
    startDate.month,
    maximumDay,
  );
  if (end > maximumEnd) {
    return { valid: false, error: "O período máximo permitido é de cinco anos." };
  }
  return { valid: true, error: "" };
}

export function createCustomPeriod(start, end) {
  const validation = validateCustomPeriod(start, end);
  if (!validation.valid) throw new Error(validation.error);
  return { type: "custom", preset: "custom", start, end };
}

export function serializePeriod(period) {
  const query = new URLSearchParams({
    periodo: PERIOD_QUERY_NAMES[period.preset] ?? "mes",
  });
  if (period.start) query.set("inicio", period.start);
  if (period.end) query.set("fim", period.end);
  return `?${query.toString()}`;
}

export function parsePeriodSearch(
  search,
  currentPeriod,
  now = new Date(),
  timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone,
) {
  const query = new URLSearchParams(search);
  const start = query.get("inicio");
  const end = query.get("fim");
  const preset = query.get("periodo");
  if (preset === "atual") return { period: currentPeriod, error: "" };
  if (preset === "passado") {
    return { period: createPresetPeriod("previous", currentPeriod), error: "" };
  }
  if (preset === "proximo") {
    return { period: createPresetPeriod("next", currentPeriod), error: "" };
  }
  if (preset === "ultimos12") {
    return { period: createPresetPeriod("last12", currentPeriod), error: "" };
  }
  if (preset === "hoje" || preset === "semana" || preset === "todo") {
    const selectedPreset = {
      hoje: "today",
      semana: "week",
      todo: "all",
    }[preset];
    return {
      period: createPresetPeriod(selectedPreset, currentPeriod, now, timeZone),
      error: "",
    };
  }
  if (!query.has("inicio") && !query.has("fim")) {
    return { period: currentPeriod, error: "" };
  }
  const validation = validateCustomPeriod(start, end);
  if (!validation.valid) return { period: currentPeriod, error: validation.error };

  if (preset === "mes") {
    const parsed = parseISODate(start);
    if (
      parsed.day === 1
      && parseISODate(end).day === daysInMonth(parsed.year, parsed.month)
    ) {
      return { period: monthPeriod(parsed.year, parsed.month), error: "" };
    }
  }
  return { period: createCustomPeriod(start, end), error: "" };
}
