import { useCallback, useEffect, useRef, useState } from "react";
import {
  getCurrentMonthPeriod,
  parsePeriodSearch,
  serializePeriod,
} from "./period";

function browserTimeZone() {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
}

function urlForPeriod(period) {
  return `${window.location.pathname}${serializePeriod(period)}${window.location.hash}`;
}

function replacePeriodUrl(period, replace) {
  if (typeof window === "undefined") return;
  const nextUrl = urlForPeriod(period);
  const currentUrl = `${window.location.pathname}${window.location.search}${window.location.hash}`;
  if (nextUrl === currentUrl) return;
  const method = replace ? "replaceState" : "pushState";
  window.history[method](window.history.state, "", nextUrl);
}

export default function usePeriod(preferredTimeZone) {
  const timeZone = preferredTimeZone || browserTimeZone();
  const initialParse = useRef(null);
  const [period, setPeriod] = useState(() => {
    const current = getCurrentMonthPeriod(new Date(), timeZone);
    const parsed = parsePeriodSearch(
      typeof window === "undefined" ? "" : window.location.search,
      current,
      new Date(),
      timeZone,
    );
    initialParse.current = parsed;
    return parsed.period;
  });
  const [error, setError] = useState(() => initialParse.current?.error ?? "");
  const isManualSelection = useRef(period.preset !== "current");
  const currentPeriod = getCurrentMonthPeriod(new Date(), timeZone);

  const selectPeriod = useCallback((nextPeriod) => {
    isManualSelection.current = nextPeriod.preset !== "current";
    setPeriod(nextPeriod);
    setError("");
    replacePeriodUrl(nextPeriod, false);
  }, []);

  useEffect(() => {
    const nextCurrent = getCurrentMonthPeriod(new Date(), timeZone);
    if (!isManualSelection.current) {
      setPeriod(nextCurrent);
      replacePeriodUrl(nextCurrent, true);
    } else {
      replacePeriodUrl(period, true);
    }
  }, [timeZone]);

  useEffect(() => {
    function syncFromUrl() {
      const current = getCurrentMonthPeriod(new Date(), timeZone);
      const parsed = parsePeriodSearch(
        window.location.search,
        current,
        new Date(),
        timeZone,
      );
      isManualSelection.current = parsed.period.preset !== "current";
      setPeriod(parsed.period);
      setError(parsed.error);
      if (parsed.error) replacePeriodUrl(parsed.period, true);
    }
    window.addEventListener("popstate", syncFromUrl);
    return () => window.removeEventListener("popstate", syncFromUrl);
  }, [timeZone]);

  useEffect(() => {
    function refreshCurrentPeriod() {
      if (
        document.visibilityState !== "visible"
        || isManualSelection.current
      ) return;
      const nextCurrent = getCurrentMonthPeriod(new Date(), timeZone);
      setPeriod(nextCurrent);
      replacePeriodUrl(nextCurrent, true);
    }
    document.addEventListener("visibilitychange", refreshCurrentPeriod);
    return () => document.removeEventListener("visibilitychange", refreshCurrentPeriod);
  }, [timeZone]);

  return { currentPeriod, error, period, selectPeriod, timeZone };
}
