from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.money import validate_money_cents
from app.periods import validate_period
from app.recurrences import RECURRENCE_FREQUENCIES, next_occurrence
from app.repositories import FinancialRepository, RepositoryValidationError


EXPENSE_FIELDS = {
    "description",
    "amount_cents",
    "transaction_date",
    "due_date",
    "paid_date",
    "category_id",
    "subcategory_id",
    "expense_type",
    "payment_method_id",
    "account_id",
    "status",
    "notes",
}
EDITABLE_FIELDS = EXPENSE_FIELDS - {"status", "paid_date"}
SERIES_FIELDS = {
    "description",
    "amount_cents",
    "category_id",
    "subcategory_id",
    "expense_type",
    "payment_method_id",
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


class ExpenseService:
    def __init__(self, repository=None):
        self.repository = repository or FinancialRepository()

    def _today(self, user_id):
        user = self.repository.get("users", user_id, user_id)
        try:
            return datetime.now(ZoneInfo(user.get("timezone") or "UTC")).date().isoformat()
        except ZoneInfoNotFoundError as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    def _validate_references(self, user_id, values):
        category = self.repository.get("categories", user_id, values["category_id"])
        if category["nature"] != "expense":
            raise RepositoryValidationError("Selecione uma categoria de despesa.")
        if values["subcategory_id"] is not None:
            subcategory = self.repository.get(
                "subcategories", user_id, values["subcategory_id"]
            )
            if subcategory["category_id"] != values["category_id"]:
                raise RepositoryValidationError(
                    "A subcategoria não pertence à categoria selecionada."
                )
        payment_method = self.repository.get(
            "payment_methods", user_id, values["payment_method_id"]
        )
        if payment_method["is_credit_card"]:
            raise RepositoryValidationError(
                "Compras no cartão devem ser registradas pelo módulo de cartões."
            )
        return self.repository.get("accounts", user_id, values["account_id"])

    def _validate_paid_date(self, user_id, account, paid_date):
        if paid_date > self._today(user_id):
            raise RepositoryValidationError("A data de pagamento não pode ser futura.")
        opening_date = account.get("opening_balance_date")
        if opening_date and paid_date < opening_date:
            raise RepositoryValidationError(
                "A data de pagamento não pode ser anterior ao saldo inicial da conta."
            )

    def _clean_expense(self, user_id, values, *, creating, current=None):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Os dados devem ser enviados como objeto.")
        allowed = EXPENSE_FIELDS | {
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
            amount, label="O valor da despesa"
        )

        for field, label in (
            ("transaction_date", "A data do lançamento"),
            ("due_date", "O vencimento"),
        ):
            value = clean.get(field, current[field] if current else None)
            clean[field] = _iso_date(value, label)

        clean["category_id"] = _positive_id(
            clean.get("category_id", current["category_id"] if current else None),
            "uma categoria",
        )
        raw_subcategory_id = clean.get(
            "subcategory_id", current["subcategory_id"] if current else None
        )
        clean["subcategory_id"] = (
            None
            if raw_subcategory_id in (None, "")
            else _positive_id(raw_subcategory_id, "uma subcategoria")
        )
        clean["payment_method_id"] = _positive_id(
            clean.get(
                "payment_method_id",
                current["payment_method_id"] if current else None,
            ),
            "uma forma de pagamento",
        )
        clean["account_id"] = _positive_id(
            clean.get("account_id", current["account_id"] if current else None),
            "uma conta",
        )

        expense_type = clean.get(
            "expense_type", current["expense_type"] if current else None
        )
        if expense_type not in {"fixed", "variable"}:
            raise RepositoryValidationError("Selecione o tipo fixo ou variável.")
        clean["expense_type"] = expense_type

        status = clean.get("status", current["status"] if current else "pending")
        if status not in {"pending", "overdue", "paid"}:
            raise RepositoryValidationError("Situação de despesa inválida.")
        if creating and status == "overdue":
            raise RepositoryValidationError(
                "A situação atrasada é calculada automaticamente pelo vencimento."
            )
        clean["status"] = status
        paid_date = clean.get(
            "paid_date", current["paid_date"] if current else None
        )
        if status == "paid":
            clean["paid_date"] = _iso_date(paid_date, "A data de pagamento")
        else:
            if paid_date not in (None, ""):
                raise RepositoryValidationError(
                    "Despesa não paga não pode ter data de pagamento."
                )
            clean["paid_date"] = None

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
        if status == "paid":
            self._validate_paid_date(user_id, account, clean["paid_date"])

        clean["competence"] = clean["transaction_date"][:7]
        frequency = clean.pop("recurrence_frequency", None)
        end_date = _iso_date(
            clean.pop("recurrence_end_date", None),
            "A data final da recorrência",
            optional=True,
        )
        apply_to_future = clean.pop("apply_to_future", False)
        if not isinstance(apply_to_future, bool):
            raise RepositoryValidationError(
                "A opção de aplicar às ocorrências futuras é inválida."
            )
        if frequency not in (None, "", *RECURRENCE_FREQUENCIES):
            raise RepositoryValidationError("Periodicidade da recorrência inválida.")
        if frequency in (None, "") and end_date:
            raise RepositoryValidationError(
                "Selecione uma periodicidade para usar a data final."
            )
        if end_date and end_date < clean["due_date"]:
            raise RepositoryValidationError(
                "A data final não pode ser anterior ao vencimento."
            )
        return clean, frequency or None, end_date, apply_to_future

    @staticmethod
    def _filter_id(query, name):
        raw = query.get(name)
        if raw in (None, ""):
            return None
        try:
            value = int(raw)
        except (TypeError, ValueError) as error:
            raise RepositoryValidationError(f"Filtro {name} inválido.") from error
        return _positive_id(value, name)

    def list_expenses(self, user_id, query):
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

        def filter_amount(name):
            raw = query.get(name)
            if raw in (None, ""):
                return None
            try:
                value = int(raw)
            except (TypeError, ValueError) as error:
                raise RepositoryValidationError(f"Filtro {name} inválido.") from error
            return validate_money_cents(value, label=f"Filtro {name}", allow_zero=True)

        status = query.get("status") or None
        expense_type = query.get("expense_type") or None
        origin = query.get("origin") or None
        if origin not in (None, "manual", "card", "debt"):
            raise RepositoryValidationError("Filtro de origem inválido.")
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
        return self.repository.list_expenses(
            user_id,
            self._today(user_id),
            date_from=date_from,
            date_to=date_to,
            advanced_date_from=advanced_date_from,
            advanced_date_to=advanced_date_to,
            category_id=self._filter_id(query, "category_id"),
            subcategory_id=self._filter_id(query, "subcategory_id"),
            expense_type=expense_type,
            payment_method_id=self._filter_id(query, "payment_method_id"),
            account_id=self._filter_id(query, "account_id"),
            status=status,
            origin=origin,
            description=description,
            min_amount_cents=min_amount_cents,
            max_amount_cents=max_amount_cents,
        )

    def create_expense(self, user_id, values):
        clean, frequency, end_date, _ = self._clean_expense(
            user_id, values, creating=True
        )
        clean["origin"] = "manual"
        clean["purchase_installment_id"] = None
        clean["debt_installment_id"] = None
        if frequency:
            next_date = next_occurrence(
                clean["due_date"], frequency, clean["due_date"]
            )
            return self.repository.create_expense_with_recurrence(
                user_id,
                clean,
                {
                    "frequency": frequency,
                    "start_date": clean["due_date"],
                    "end_date": end_date,
                    "next_generation_date": next_date,
                },
            )
        return self.repository.create("expenses", user_id, clean)

    def update_expense(self, user_id, expense_id, values):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Os dados devem ser enviados como objeto.")
        if "status" in values or "paid_date" in values:
            raise RepositoryValidationError(
                "Use a confirmação de pagamento para alterar a situação."
            )
        current = self.repository.get("expenses", user_id, expense_id)
        if current["origin"] != "manual":
            raise RepositoryValidationError(
                "Despesas geradas por cartão ou dívida devem ser alteradas na origem."
            )
        clean, frequency, end_date, apply_to_future = self._clean_expense(
            user_id, values, creating=False, current=current
        )
        update_values = {
            field: clean[field] for field in set(values) & EDITABLE_FIELDS
        }
        if "transaction_date" in update_values:
            update_values["competence"] = update_values["transaction_date"][:7]
        recurrence_fields = {}
        if current["recurrence_id"] is not None:
            if "recurrence_frequency" in values:
                if not frequency:
                    raise RepositoryValidationError(
                        "A periodicidade de uma recorrência ativa não pode ficar vazia."
                    )
                recurrence_fields["frequency"] = frequency
                recurrence = self.repository.get(
                    "recurrences", user_id, current["recurrence_id"]
                )
                latest = self.repository.get_expense_recurrence_template(
                    user_id, current["recurrence_id"]
                )
                recurrence_fields["next_generation_date"] = next_occurrence(
                    latest["due_date"],
                    frequency,
                    recurrence["start_date"],
                )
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
                "Uma despesa existente não pode iniciar uma série recorrente; "
                "cadastre uma nova despesa recorrente."
            )

        updated = (
            self.repository.update("expenses", user_id, expense_id, update_values)
            if update_values
            else current
        )
        if apply_to_future and current["recurrence_id"] is not None:
            today = self._today(user_id)
            future_values = {
                field: update_values[field]
                for field in set(update_values) & SERIES_FIELDS
            }
            self.repository.update_future_expense_occurrences(
                user_id,
                current["recurrence_id"],
                expense_id,
                future_values,
                today,
            )
        return updated

    def pay_expense(self, user_id, expense_id, values):
        if not isinstance(values, dict) or set(values) != {"paid_date", "account_id"}:
            raise RepositoryValidationError(
                "Informe a data de pagamento e a conta."
            )
        paid_date = _iso_date(values.get("paid_date"), "A data de pagamento")
        account_id = _positive_id(values.get("account_id"), "uma conta")
        current = self.repository.get("expenses", user_id, expense_id)
        if current["origin"] == "card":
            raise RepositoryValidationError(
                "Parcelas de cartão só são pagas ao quitar a fatura."
            )
        if current["status"] == "paid":
            return current
        account = self.repository.get("accounts", user_id, account_id)
        self._validate_paid_date(user_id, account, paid_date)
        return self.repository.pay_expense(
            user_id, expense_id, paid_date, account_id
        )

    def delete_expense(self, user_id, expense_id):
        current = self.repository.get("expenses", user_id, expense_id)
        if current["origin"] != "manual":
            raise RepositoryValidationError(
                "Despesas geradas por cartão ou dívida não podem ser excluídas aqui."
            )
        return self.repository.soft_delete("expenses", user_id, expense_id)

    def generate_recurrences(self, user_id, through_date):
        through_date = _iso_date(through_date, "A data limite")
        generated = 0
        has_more = False
        recurrences = self.repository.list_expense_recurrences(user_id)
        for recurrence in recurrences:
            cursor = recurrence["next_generation_date"]
            last_date = min(
                filter(None, (through_date, recurrence["end_date"])),
            )
            template = self.repository.get_expense_recurrence_template(
                user_id, recurrence["id"]
            )
            date_offset = (
                date.fromisoformat(template["due_date"])
                - date.fromisoformat(template["transaction_date"])
            )
            count = 0
            while cursor <= last_date and count < MAX_OCCURRENCES_PER_REQUEST:
                next_date = next_occurrence(
                    cursor, recurrence["frequency"], recurrence["start_date"]
                )
                transaction_date = (
                    date.fromisoformat(cursor) - date_offset
                ).isoformat()
                if self.repository.generate_expense_occurrence(
                    user_id,
                    recurrence["id"],
                    transaction_date,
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
