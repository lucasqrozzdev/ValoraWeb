import { useEffect, useLayoutEffect, useRef, useState } from "react";

const MAX_CENTS = 99_999_999_999n;
const MAX_AMOUNT_TEXT = "O valor máximo permitido é R$ 999.999.999,99.";

function integerWithSeparators(digits) {
  const normalized = digits.replace(/^0+(?=\d)/, "") || "0";
  return new Intl.NumberFormat("pt-BR").format(BigInt(normalized));
}

function parseMoneyText(value) {
  const source = String(value ?? "").trim();
  if (!source) return { reason: "empty" };
  if (/[-−]/.test(source)) return { reason: "negative" };

  const cleaned = source.replace(/[^\d.,]/g, "");
  if (!/\d/.test(cleaned)) return { reason: "invalid" };

  const commaIndex = cleaned.lastIndexOf(",");
  const dotIndex = cleaned.lastIndexOf(".");
  let integerText = cleaned;
  let fractionText = "";
  let hasDecimal = false;

  if (commaIndex >= 0) {
    integerText = cleaned.slice(0, commaIndex);
    fractionText = cleaned.slice(commaIndex + 1);
    hasDecimal = true;
  } else if (dotIndex >= 0) {
    const isGroupedInteger = /^\d{1,3}(?:\.\d{3})+$/.test(cleaned);
    if (!isGroupedInteger) {
      integerText = cleaned.slice(0, dotIndex);
      fractionText = cleaned.slice(dotIndex + 1);
      hasDecimal = true;
    }
  }

  const integerDigits = integerText.replace(/\D/g, "").replace(/^0+(?=\d)/, "") || "0";
  const fractionDigits = fractionText.replace(/\D/g, "").slice(0, 2);
  const cents = BigInt(integerDigits) * 100n
    + BigInt(fractionDigits.padEnd(2, "0") || "0");

  if (cents > MAX_CENTS) {
    return {
      reason: "maximum",
      integerDigits,
      fractionDigits,
      hasDecimal,
    };
  }
  return { cents, integerDigits, fractionDigits, hasDecimal };
}

function formatEditingText(value) {
  let integerDigits = "";
  let fractionDigits = "";
  let hasComma = false;

  for (const character of String(value ?? "")) {
    if (/\d/.test(character)) {
      if (hasComma) {
        if (fractionDigits.length < 2) fractionDigits += character;
      } else {
        integerDigits += character;
      }
    } else if (character === "," && !hasComma) {
      hasComma = true;
    }
  }

  if (!integerDigits && !fractionDigits && !hasComma) return "";
  if (hasComma && !integerDigits) integerDigits = "0";
  const integer = integerWithSeparators(integerDigits || "0");
  return `${integer}${hasComma ? `,${fractionDigits}` : ""}`;
}

function caretFromPrefix(formatted, prefix) {
  const normalizedPrefix = formatEditingText(prefix);
  const commaIndex = normalizedPrefix.indexOf(",");
  const integerDigits = (commaIndex < 0
    ? normalizedPrefix
    : normalizedPrefix.slice(0, commaIndex)
  ).replace(/\D/g, "").length;
  const decimalDigits = commaIndex < 0
    ? 0
    : normalizedPrefix.slice(commaIndex + 1).replace(/\D/g, "").length;
  const wantsComma = commaIndex >= 0;
  if (integerDigits === 0 && !wantsComma) return 0;
  let digitsSeen = 0;

  for (let index = 0; index < formatted.length; index += 1) {
    if (/\d/.test(formatted[index])) {
      digitsSeen += 1;
      if (digitsSeen === integerDigits && !wantsComma) return index + 1;
      if (digitsSeen === integerDigits && wantsComma) {
        const nextComma = formatted.indexOf(",", index + 1);
        return nextComma < 0
          ? index + 1
          : nextComma + 1 + decimalDigits;
      }
    }
  }
  return formatted.length;
}

function initialText(value) {
  if (value === null || value === undefined || value === "") return "";
  const cents = parseMoneyText(value).cents;
  return cents === undefined
    ? formatEditingText(value)
    : formatarCentavos(cents, false);
}

export function formatarCentavos(centavos, incluirMoeda = true) {
  const value = typeof centavos === "bigint" ? centavos : BigInt(centavos);
  const negative = value < 0n;
  const absolute = negative ? -value : value;
  const whole = integerWithSeparators(String(absolute / 100n));
  const fraction = String(absolute % 100n).padStart(2, "0");
  const currency = `${negative ? "-" : ""}${incluirMoeda ? "R$ " : ""}`;
  return `${currency}${whole},${fraction}`;
}

export function converterParaCentavos(texto) {
  const parsed = parseMoneyText(texto);
  if (parsed.cents === undefined) return null;
  return Number(parsed.cents);
}

export default function MoneyField({
  id,
  label,
  value,
  onChange,
  required = false,
  error = "",
  disabled = false,
}) {
  const [displayValue, setDisplayValue] = useState(() => initialText(value));
  const [localError, setLocalError] = useState("");
  const inputRef = useRef(null);
  const pendingCaret = useRef(null);
  const lastEmittedValue = useRef(value);
  const visibleError = localError || error;
  const errorId = `${id}-error`;

  useEffect(() => {
    if (Object.is(value, lastEmittedValue.current)) return;
    const nextValue = initialText(value);
    setDisplayValue(nextValue);
    lastEmittedValue.current = value;
  }, [value]);

  useLayoutEffect(() => {
    if (pendingCaret.current === null || !inputRef.current) return;
    inputRef.current.setSelectionRange(pendingCaret.current, pendingCaret.current);
    pendingCaret.current = null;
  }, [displayValue]);

  function updateValue(nextValue, caret = null) {
    lastEmittedValue.current = nextValue;
    setDisplayValue(nextValue);
    onChange(nextValue);
    if (caret !== null) pendingCaret.current = caret;
    const parsed = parseMoneyText(nextValue);
    setLocalError(parsed.reason === "maximum" ? MAX_AMOUNT_TEXT : "");
  }

  function handleChange(event) {
    const raw = event.target.value;
    if (/[-−]/.test(raw)) {
      setLocalError("Valores negativos não são permitidos.");
      return;
    }
    const caret = event.target.selectionStart ?? raw.length;
    const prefix = raw.slice(0, caret);
    const formatted = formatEditingText(raw);
    updateValue(formatted, caretFromPrefix(formatted, prefix));
  }

  function handlePaste(event) {
    event.preventDefault();
    const pasted = event.clipboardData.getData("text");
    const parsed = parseMoneyText(pasted);
    if (parsed.reason === "negative") {
      setLocalError("Valores negativos não são permitidos.");
      return;
    }
    if (parsed.cents !== undefined) {
      updateValue(formatarCentavos(parsed.cents, false), null);
      return;
    }
    if (parsed.reason === "maximum") {
      const integer = integerWithSeparators(parsed.integerDigits);
      const fraction = parsed.fractionDigits.padEnd(2, "0");
      updateValue(`${integer},${fraction}`, null);
      setLocalError(MAX_AMOUNT_TEXT);
      return;
    }
    if (parsed.reason === "invalid" || parsed.reason === "empty") {
      updateValue("", null);
    }
  }

  function handleBlur() {
    if (!displayValue) {
      setLocalError("");
      return;
    }
    const parsed = parseMoneyText(displayValue);
    if (parsed.reason === "maximum") {
      setLocalError(MAX_AMOUNT_TEXT);
      return;
    }
    if (parsed.cents === undefined) return;
    updateValue(formatarCentavos(parsed.cents, false), null);
  }

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        aria-describedby={visibleError ? errorId : undefined}
        aria-invalid={Boolean(visibleError)}
        autoComplete="off"
        disabled={disabled}
        id={id}
        inputMode="decimal"
        onBlur={handleBlur}
        onChange={handleChange}
        onPaste={handlePaste}
        ref={inputRef}
        required={required}
        type="text"
        value={displayValue}
      />
      {visibleError && (
        <span className="field-error" id={errorId} role="alert">
          {visibleError}
        </span>
      )}
    </div>
  );
}
