import { useEffect, useRef, useState } from "react";
import {
  clampCompletedDateParts,
  formatDateForInput,
  normalizeDateInput,
} from "./dateInput";

const INVALID_DATE_MESSAGE = "Informe uma data válida no formato DD/MM/AAAA.";

export default function DateField({
  id,
  value,
  onChange,
  required = false,
  disabled = false,
  min,
  max,
  inputRef: externalInputRef,
  ...inputProps
}) {
  const inputRef = useRef(null);
  const pickerRef = useRef(null);
  const [draft, setDraft] = useState(() => formatDateForInput(value));
  const [invalid, setInvalid] = useState(false);
  const lastEmittedValue = useRef(value);

  useEffect(() => {
    if (Object.is(value, lastEmittedValue.current)) return;
    setDraft(formatDateForInput(value));
    setInvalid(false);
    inputRef.current?.setCustomValidity("");
    lastEmittedValue.current = value;
  }, [value]);

  function emit(nextValue) {
    lastEmittedValue.current = nextValue;
    onChange(nextValue);
  }

  function updateDraft(rawValue, input) {
    const correctedPartial = clampCompletedDateParts(rawValue);
    if (correctedPartial !== null) {
      setDraft(correctedPartial);
      setInvalid(true);
      input.setCustomValidity(INVALID_DATE_MESSAGE);
      emit("");
      return;
    }

    const normalized = normalizeDateInput(rawValue);
    const outsideRange = normalized.valid
      && ((min && normalized.iso < min) || (max && normalized.iso > max));
    if (rawValue.trim() && normalized.valid && !outsideRange) {
      setDraft(normalized.display);
      setInvalid(false);
      input.setCustomValidity("");
      emit(normalized.iso);
      return;
    }

    setDraft(rawValue);
    setInvalid(Boolean(rawValue.trim()));
    input.setCustomValidity(
      rawValue.trim()
        ? outsideRange
          ? "A data está fora do período permitido."
          : INVALID_DATE_MESSAGE
        : "",
    );
    emit("");
  }

  function handleChange(event) {
    updateDraft(event.target.value, event.target);
  }

  function handlePickerChange(event) {
    if (!event.target.value) return;
    updateDraft(event.target.value, inputRef.current);
  }

  function openPicker() {
    if (typeof pickerRef.current?.showPicker === "function") {
      pickerRef.current.showPicker();
    } else {
      pickerRef.current?.click();
    }
  }

  return (
    <div className="date-field-control">
      <input
        {...inputProps}
        aria-invalid={invalid || inputProps["aria-invalid"] || undefined}
        autoComplete="off"
        disabled={disabled}
        id={id}
        inputMode="text"
        min={min}
        max={max}
        onChange={handleChange}
        placeholder="DD/MM/AAAA"
        ref={(node) => {
          inputRef.current = node;
          if (externalInputRef) externalInputRef.current = node;
        }}
        required={required}
        type="text"
        value={draft}
      />
      <button
        aria-label="Abrir calendário"
        className="date-field-picker-button"
        disabled={disabled}
        onClick={openPicker}
        type="button"
      >
        <svg aria-hidden="true" fill="none" viewBox="0 0 24 24">
          <rect height="17" rx="2" stroke="currentColor" strokeWidth="1.7" width="18" x="3" y="4" />
          <path d="M16 2v4M8 2v4M3 9h18" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
        </svg>
      </button>
      <input
        aria-hidden="true"
        className="date-field-native-picker"
        max={max}
        min={min}
        onChange={handlePickerChange}
        ref={pickerRef}
        tabIndex={-1}
        type="date"
        value={value || ""}
      />
    </div>
  );
}
