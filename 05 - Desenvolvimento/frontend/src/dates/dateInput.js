function invalidDate(value) {
  return { valid: false, display: value, iso: "" };
}

function daysInMonth(year, month) {
  if (month === 2) {
    const leapYear = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    return leapYear ? 29 : 28;
  }
  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}

export function formatDateForInput(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value ?? ""));
  return match ? `${match[3]}/${match[2]}/${match[1]}` : String(value ?? "");
}

export function clampCompletedDateParts(value) {
  const source = String(value ?? "");
  const dayOnly = /^(\d{2})(\/?)$/.exec(source);
  if (dayOnly && Number(dayOnly[1]) > 31) return `31${dayOnly[2]}`;

  const dayAndMonth = /^(\d{2})\/(\d{2})$/.exec(source);
  if (dayAndMonth) {
    const day = Math.min(Number(dayAndMonth[1]), 31);
    const month = Math.min(Number(dayAndMonth[2]), 12);
    if (day !== Number(dayAndMonth[1]) || month !== Number(dayAndMonth[2])) {
      return `${String(day).padStart(2, "0")}/${String(month).padStart(2, "0")}`;
    }
  }
  return null;
}

export function normalizeDateInput(value) {
  const source = String(value ?? "").trim();
  if (!source) return invalidDate(source);

  const isoMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(source);
  const localMatch = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(source);
  const digits = source.replace(/\D/g, "");
  let year;
  let month;
  let day;

  if (isoMatch) {
    [, year, month, day] = isoMatch;
    year = Number(year);
    month = Number(month);
    day = Number(day);
  } else if (localMatch) {
    day = Number(localMatch[1]);
    month = Number(localMatch[2]);
    year = Number(localMatch[3]);
  } else if (digits.length === 8) {
    day = Number(digits.slice(0, 2));
    month = Number(digits.slice(2, 4));
    year = Number(digits.slice(4, 8));
  } else {
    return invalidDate(source);
  }

  if (year < 1 || month < 1 || day < 1) return invalidDate(source);

  month = Math.min(month, 12);
  day = Math.min(day, 31, daysInMonth(year, month));
  const iso = `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;

  return {
    valid: true,
    display: `${String(day).padStart(2, "0")}/${String(month).padStart(2, "0")}/${String(year).padStart(4, "0")}`,
    iso,
  };
}
