import re
from datetime import date

from app.repositories import RepositoryValidationError


def _parse_period_date(value, label):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value
    ):
        raise RepositoryValidationError(
            f"{label} deve usar o formato AAAA-MM-DD."
        )
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError(
            f"{label} deve ser uma data válida no formato AAAA-MM-DD."
        ) from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError(
            f"{label} deve ser uma data válida no formato AAAA-MM-DD."
        )
    return parsed


def validate_period(start, end):
    if not start or not end:
        raise RepositoryValidationError(
            "Informe as datas inicial e final do período."
        )
    start_date = _parse_period_date(start, "A data inicial")
    end_date = _parse_period_date(end, "A data final")
    if start_date > end_date:
        raise RepositoryValidationError(
            "A data inicial não pode ser posterior à data final."
        )

    if start_date.year > 9994:
        maximum_end = date.max
    else:
        try:
            maximum_end = start_date.replace(year=start_date.year + 5)
        except ValueError:
            maximum_end = start_date.replace(year=start_date.year + 5, day=28)
    if end_date > maximum_end:
        raise RepositoryValidationError(
            "O período máximo permitido é de cinco anos."
        )
    return start_date.isoformat(), end_date.isoformat()
