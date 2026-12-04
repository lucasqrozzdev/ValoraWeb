from app.repositories import RepositoryValidationError


MAX_MONEY_CENTS = 99_999_999_999


def validate_money_cents(value, *, label="O valor", allow_zero=False):
    minimum = 0 if allow_zero else 1
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not minimum <= value <= MAX_MONEY_CENTS
    ):
        qualifier = "não negativo" if allow_zero else "positivo"
        raise RepositoryValidationError(
            f"{label} deve ser {qualifier}, informado em centavos inteiros "
            "e não ultrapassar R$ 999.999.999,99."
        )
    return value
