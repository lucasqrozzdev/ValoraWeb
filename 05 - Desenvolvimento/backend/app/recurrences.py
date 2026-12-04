from calendar import monthrange
from datetime import date, timedelta


RECURRENCE_FREQUENCIES = {"weekly", "monthly", "yearly"}


def next_occurrence(current_date, frequency, anchor_date):
    current = date.fromisoformat(current_date)
    anchor = date.fromisoformat(anchor_date)
    if frequency == "weekly":
        return (current + timedelta(days=7)).isoformat()
    if frequency == "monthly":
        month = current.month + 1
        year = current.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        day = min(anchor.day, monthrange(year, month)[1])
        return date(year, month, day).isoformat()
    if frequency == "yearly":
        year = current.year + 1
        day = min(anchor.day, monthrange(year, anchor.month)[1])
        return date(year, anchor.month, day).isoformat()
    raise ValueError(f"Periodicidade inválida: {frequency}")
