from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.money import validate_money_cents
from app.periods import validate_period
from app.recurrences import RECURRENCE_FREQUENCIES, next_occurrence
from app.repositories import FinancialRepository, RepositoryValidationError


INCOME_FIELDS = {
    "description",
    "amount_cents",
    "expected_date",
    "received_date",
    "category_id",
    "origin_id",
    "account_id",
    "status",
    "notes",
}
EDITABLE_FIELDS = INCOME_FIELDS - {"status", "received_date"}
SERIES_FIELDS = {
    "description",
    "amount_cents",
    "category_id",
    "origin_id",
    "account_id",
    "notes",
}
MAX_OCCURRENCES_PER_REQUEST = 5000


def _iso_date(value, field, optional=False):
    if optional and value in (None, ""):
        return None
    if not isinstance(value, str):
        raise RepositoryValidationError(f"{field} é obrigatória e deve ser uma data.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError(f"{field} deve ser uma data válida.") from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError(f"{field} deve ser uma data válida.")
    return value


def _positive_id(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise RepositoryValidationError(f"Selecione {field}.")
    return value


class IncomeService:
    def __init__(self, repository=None):
        self.repository = repository or FinancialRepository()

    def _today(self, user_id):
        user = self.repository.get("users", user_id, user_id)
        try:
            timezone_name = user.get("timezone") or "UTC"
            return datetime.now(ZoneInfo(timezone_name)).date().isoformat()
        except ZoneInfoNotFoundError as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    def _validate_references(self, user_id, values):
        category = self.repository.get("categories", user_id, values["category_id"])
        if category["nature"] != "income":
            raise RepositoryValidationError(
                "Selecione uma categoria de receita."
            )
        self.repository.get("income_origins", user_id, values["origin_id"])
        return self.repository.get("accounts", user_id, values["account_id"])

    def _validate_received_date(self, user_id, account, received_date):
        if received_date > self._today(user_id):
            raise RepositoryValidationError(
                "A data de recebimento não pode ser futura."
            )
        opening_date = account.get("opening_balance_date")
        if opening_date and received_date < opening_date:
            raise RepositoryValidationError(
                "A data de recebimento não pode ser anterior ao saldo inicial da conta."
            )

    def _clean_income(self, user_id, values, *, creating, current=None):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Os dados devem ser enviados como objeto.")
        allowed = INCOME_FIELDS | {
            "recurrence_frequency",
            "recurrence_end_date",
            "apply_to_future",
        }
        unknown = set(values) - allowed
        if unknown:
            raise RepositoryValidationError(
                "Campo(s) não permitido(s): " + ", ".join(sorted(unknown))
            )
        clean = dict(values)
        if "description" in clean or creating:
            description = clean.get(
                "description", current["description"] if current else ""
            )
            if not isinstance(description, str) or not description.strip():
                raise RepositoryValidationError("A descrição é obrigatória.")
            description = description.strip()
            if len(description) > 200:
                raise RepositoryValidationError(
                    "A descrição deve ter até 200 caracteres."
                )
            clean["description"] = description

        amount = clean.get("amount_cents", current["amount_cents"] if current else None)
        clean["amount_cents"] = validate_money_cents(
            amount, label="O valor da receita"
        )

        expected_date = clean.get(
            "expected_date", current["expected_date"] if current else None
        )
        clean["expected_date"] = _iso_date(expected_date, "A data prevista")

        for field, label in (
            ("category_id", "uma categoria"),
            ("origin_id", "uma origem"),
            ("account_id", "uma conta"),
        ):
            value = clean.get(field, current[field] if current else None)
            clean[field] = _positive_id(value, label)

        status = clean.get("status", current["status"] if current else "pending")
        if status not in {"pending", "received"}:
            raise RepositoryValidationError("Situação de receita inválida.")
        clean["status"] = status
        received_date = clean.get(
            "received_date", current["received_date"] if current else None
        )
        if status == "received":
            clean["received_date"] = _iso_date(received_date, "A data de recebimento")
        else:
            if received_date not in (None, ""):
                raise RepositoryValidationError(
                    "Receita pendente não pode ter data de recebimento."
                )
            clean["received_date"] = None

        if "notes" in clean:
            notes = clean["notes"]
            if notes is not None and not isinstance(notes, str):
                raise RepositoryValidationError("Observações devem ser um texto.")
            clean["notes"] = notes.strip() if notes else None
            if clean["notes"] and len(clean["notes"]) > 1000:
                raise RepositoryValidationError(
                    "As observações devem ter até 1.000 caracteres."
                )

        account = self._validate_references(user_id, clean)
        if status == "received":
            self._validate_received_date(
                user_id, account, clean["received_date"]
            )
        clean["competence"] = clean["expected_date"][:7]
        recurrence_frequency = clean.pop("recurrence_frequency", None)
        recurrence_end_date = clean.pop("recurrence_end_date", None)
        apply_to_future = clean.pop("apply_to_future", False)
        if not isinstance(apply_to_future, bool):
            raise RepositoryValidationError(
                "A opção de aplicar às ocorrências futuras é inválida."
            )
        if recurrence_frequency not in (None, "", *RECURRENCE_FREQUENCIES):
            raise RepositoryValidationError("Periodicidade da recorrência inválida.")
        recurrence_end_date = _iso_date(
            recurrence_end_date, "A data final da recorrência", optional=True
        )
        if recurrence_frequency in (None, "") and recurrence_end_date:
            raise RepositoryValidationError(
                "Selecione uma periodicidade para usar a data final."
            )
        if recurrence_end_date and recurrence_end_date < clean["expected_date"]:
            raise RepositoryValidationError(
                "A data final não pode ser anterior à data prevista."
            )
        return clean, recurrence_frequency or None, recurrence_end_date, apply_to_future

    def list_incomes(self, user_id, query):
        def filter_id(name):
            raw = query.get(name)
            if raw in (None, ""):
                return None
            try:
                value = int(raw)
            except (TypeError, ValueError) as error:
                raise RepositoryValidationError(f"Filtro {name} inválido.") from error
            return _positive_id(value, name)

        def filter_amount(name):
            raw = query.get(name)
            if raw in (None, ""):
                return None
            try:
                value = int(raw)
            except (TypeError, ValueError) as error:
                raise RepositoryValidationError(f"Filtro {name} inválido.") from error
            return validate_money_cents(value, label=f"Filtro {name}", allow_zero=True)

        if "inicio" in query or "fim" in query:
            date_from, date_to = validate_period(
                query.get("inicio"), query.get("fim")
            )
        else:
            date_from = _iso_date(query.get("from"), "A data inicial", optional=True)
            date_to = _iso_date(query.get("to"), "A data final", optional=True)
        advanced_date_from = _iso_date(
            query.get("advanced_from"), "A data inicial avançada", optional=True
        )
        advanced_date_to = _iso_date(
            query.get("advanced_to"), "A data final avançada", optional=True
        )
        if advanced_date_from and advanced_date_to:
            validate_period(advanced_date_from, advanced_date_to)
        status = query.get("status") or None
        if status not in (None, "pending", "received", "overdue"):
            raise RepositoryValidationError("Filtro de situação inválido.")
        description = query.get("description", "").strip()
        if len(description) > 200:
            raise RepositoryValidationError("A descrição deve ter até 200 caracteres.")
        min_amount_cents = filter_amount("min_amount_cents")
        max_amount_cents = filter_amount("max_amount_cents")
        if (
            min_amount_cents is not None
            and max_amount_cents is not None
            and min_amount_cents > max_amount_cents
        ):
            raise RepositoryValidationError(
                "O valor mínimo não pode ser maior que o valor máximo."
            )
        return self.repository.list_incomes(
            user_id,
            date_from=date_from,
            date_to=date_to,
            advanced_date_from=advanced_date_from,
            advanced_date_to=advanced_date_to,
            category_id=filter_id("category_id"),
            origin_id=filter_id("origin_id"),
            account_id=filter_id("account_id"),
            status=status,
            today=self._today(user_id),
            description=description,
            min_amount_cents=min_amount_cents,
            max_amount_cents=max_amount_cents,
        )

    def create_income(self, user_id, values):
        clean, frequency, end_date, _ = self._clean_income(
            user_id, values, creating=True
        )
        if frequency:
            next_date = next_occurrence(
                clean["expected_date"], frequency, clean["expected_date"]
            )
            return self.repository.create_income_with_recurrence(
                user_id,
                clean,
                {
                    "frequency": frequency,
                    "start_date": clean["expected_date"],
                    "end_date": end_date,
                    "next_generation_date": next_date,
                },
            )
        return self.repository.create("incomes", user_id, clean)

    def update_income(self, user_id, income_id, values):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Os dados devem ser enviados como objeto.")
        if "status" in values or "received_date" in values:
            raise RepositoryValidationError(
                "Use a confirmação de recebimento para alterar a situação."
            )
        current = self.repository.get("incomes", user_id, income_id)
        clean, frequency, end_date, apply_to_future = self._clean_income(
            user_id, values, creating=False, current=current
        )
        update_values = {
            field: clean[field]
            for field in set(values) & EDITABLE_FIELDS
        }
        if "expected_date" in update_values:
            update_values["competence"] = update_values["expected_date"][:7]
        recurrence_fields = {}
        if current["recurrence_id"] is not None:
            if "recurrence_frequency" in values:
                if not frequency:
                    raise RepositoryValidationError(
                        "A periodicidade de uma recorrência ativa não pode ficar vazia."
                    )
                recurrence_fields["frequency"] = frequency
            if "recurrence_end_date" in values:
                recurrence_fields["end_date"] = end_date
            if recurrence_fields:
                self.repository.update(
                    "recurrences",
                    user_id,
                    current["recurrence_id"],
                    recurrence_fields,
                )
        elif frequency:
            raise RepositoryValidationError(
                "Uma receita existente não pode iniciar uma série recorrente; "
                "cadastre uma nova receita recorrente."
            )

        updated = (
            self.repository.update("incomes", user_id, income_id, update_values)
            if update_values
            else current
        )
        if apply_to_future and current["recurrence_id"] is not None:
            today = self._today(user_id)
            future_values = {
                field: update_values[field]
                for field in set(update_values) & SERIES_FIELDS
            }
            self.repository.update_future_income_occurrences(
                user_id,
                current["recurrence_id"],
                income_id,
                future_values,
                today,
            )
        return updated

    def receive_income(self, user_id, income_id, values):
        if set(values) != {"received_date", "account_id"}:
            raise RepositoryValidationError(
                "Informe a data de recebimento e a conta."
            )
        current = self.repository.get("incomes", user_id, income_id)
        if current["status"] == "received":
            return current
        received_date = _iso_date(
            values.get("received_date"), "A data de recebimento"
        )
        account_id = _positive_id(values.get("account_id"), "uma conta")
        account = self.repository.get("accounts", user_id, account_id)
        self._validate_received_date(user_id, account, received_date)
        return self.repository.update(
            "incomes",
            user_id,
            income_id,
            {
                "status": "received",
                "received_date": received_date,
                "account_id": account_id,
            },
        )

    def delete_income(self, user_id, income_id):
        return self.repository.soft_delete("incomes", user_id, income_id)

    def generate_recurrences(self, user_id, through_date):
        through_date = _iso_date(through_date, "A data limite")
        generated = 0
        has_more = False
        recurrences = self.repository.list("recurrences", user_id, limit=500)
        for recurrence in recurrences:
            cursor = recurrence["next_generation_date"]
            last_date = min(
                filter(None, (through_date, recurrence["end_date"])),
            )
            count = 0
            while cursor <= last_date and count < MAX_OCCURRENCES_PER_REQUEST:
                next_date = next_occurrence(
                    cursor, recurrence["frequency"], recurrence["start_date"]
                )
                if self.repository.generate_income_occurrence(
                    user_id,
                    recurrence["id"],
                    cursor,
                    next_date,
                ):
                    generated += 1
                cursor = next_date
                count += 1
            if cursor <= last_date:
                has_more = True
        return {
            "generated_count": generated,
            "through_date": through_date,
            "has_more": has_more,
        }
