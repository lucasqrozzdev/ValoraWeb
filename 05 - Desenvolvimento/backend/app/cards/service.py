from calendar import monthrange
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.cards.repository import CardsRepository
from app.money import validate_money_cents
from app.repositories import RepositoryValidationError


_CREATE_FIELDS = {
    "name",
    "institution_id",
    "credit_limit_cents",
    "closing_day",
    "due_day",
}
_CREATE_REQUIRED_FIELDS = _CREATE_FIELDS.copy()
_CREATE_FIELDS.add("closing_day_policy")
_CREATE_FIELDS.add("over_limit_policy")
_PARAMETER_FIELDS = {
    "credit_limit_cents",
    "closing_day",
    "due_day",
    "closing_day_policy",
    "over_limit_policy",
}
_PURCHASE_FIELDS = {
    "description",
    "purchase_date",
    "total_amount_cents",
    "installment_count",
    "category_id",
    "subcategory_id",
    "notes",
}
_PURCHASE_REQUIRED_FIELDS = _PURCHASE_FIELDS - {"subcategory_id", "notes"}
_SQLITE_INTEGER_MAX = 2**63 - 1
_MAX_INSTALLMENTS = 48


def _validate_day(values, field):
    value = values.get(field)
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 31:
        raise RepositoryValidationError(f"{field} deve ser um dia entre 1 e 31.")


def _validate_limit(values):
    validate_money_cents(values.get("credit_limit_cents"), label="O limite")


def _month_with_day(year, month, day):
    return date(year, month, min(day, monthrange(year, month)[1]))


def invoice_dates(competence, closing_day, due_day):
    try:
        year, month = (int(part) for part in competence.split("-"))
        closing = _month_with_day(year, month, closing_day)
    except (AttributeError, TypeError, ValueError) as error:
        raise RepositoryValidationError(
            "A competência da fatura não é válida."
        ) from error
    if due_day <= closing_day:
        due_month = month + 1
        due_year = year
        if due_month > 12:
            due_month = 1
            due_year += 1
    else:
        due_year, due_month = year, month
    due = _month_with_day(due_year, due_month, due_day)
    return closing.isoformat(), due.isoformat()


def next_closing_date(today, closing_day):
    candidate = _month_with_day(today.year, today.month, closing_day)
    if candidate < today:
        month = today.month + 1
        year = today.year
        if month > 12:
            month = 1
            year += 1
        candidate = _month_with_day(year, month, closing_day)
    return candidate


def _validate_positive_integer(values, field, maximum=_SQLITE_INTEGER_MAX):
    value = values.get(field)
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not 1 <= value <= maximum
    ):
        raise RepositoryValidationError(f"{field} deve ser um inteiro positivo válido.")


def _validate_purchase_date(value):
    if not isinstance(value, str):
        raise RepositoryValidationError("Informe uma data de compra válida.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError(
            "Informe uma data de compra válida no formato AAAA-MM-DD."
        ) from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError(
            "Informe uma data de compra válida no formato AAAA-MM-DD."
        )
    return parsed


def _month_offset(year, month, offset):
    month_index = year * 12 + month - 1 + offset
    target_year, target_month = divmod(month_index, 12)
    return target_year, target_month + 1


def _distribute_cents(total_cents, installment_count):
    base, remainder = divmod(total_cents, installment_count)
    return [
        base + (1 if index < remainder else 0)
        for index in range(installment_count)
    ]


class CardService:
    def __init__(self, repository=None):
        self.repository = repository or CardsRepository()

    def list_cards(self, user_id):
        return self.repository.list_cards(user_id)

    def create_card(self, user_id, values):
        if (
            not isinstance(values, dict)
            or set(values) - _CREATE_FIELDS
            or _CREATE_REQUIRED_FIELDS - set(values)
        ):
            raise RepositoryValidationError(
                "Informe nome, instituição, limite, fechamento e vencimento."
            )
        name = values["name"]
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            raise RepositoryValidationError(
                "O nome do cartão deve ter de 1 a 120 caracteres."
            )
        institution_id = values["institution_id"]
        if (
            isinstance(institution_id, bool)
            or not isinstance(institution_id, int)
            or institution_id < 1
        ):
            raise RepositoryValidationError("Selecione uma instituição financeira.")
        _validate_limit(values)
        _validate_day(values, "closing_day")
        _validate_day(values, "due_day")
        closing_day_policy = values.get("closing_day_policy", "after_close")
        if not isinstance(closing_day_policy, str) or closing_day_policy not in {
            "on_close",
            "after_close",
        }:
            raise RepositoryValidationError(
                "A política do dia de fechamento não é válida."
            )
        over_limit_policy = values.get("over_limit_policy", "confirm")
        if (
            not isinstance(over_limit_policy, str)
            or over_limit_policy not in {"reject", "confirm"}
        ):
            raise RepositoryValidationError(
                "A política de limite excedido não é válida."
            )
        return self.repository.create_card(
            user_id,
            institution_id,
            {
                "name": name.strip(),
                "credit_limit_cents": values["credit_limit_cents"],
                "closing_day": values["closing_day"],
                "due_day": values["due_day"],
                "closing_day_policy": closing_day_policy,
                "over_limit_policy": over_limit_policy,
            },
        )

    def update_parameters(self, user_id, card_id, values):
        if (
            not isinstance(values, dict)
            or not values
            or set(values) - _PARAMETER_FIELDS
        ):
            raise RepositoryValidationError(
                "Atualize limite, dias ou políticas do cartão."
            )
        if "credit_limit_cents" in values:
            _validate_limit(values)
        if "closing_day" in values:
            _validate_day(values, "closing_day")
        if "due_day" in values:
            _validate_day(values, "due_day")
        if (
            "closing_day_policy" in values
            and (
                not isinstance(values["closing_day_policy"], str)
                or values["closing_day_policy"] not in {"on_close", "after_close"}
            )
        ):
            raise RepositoryValidationError(
                "A política do dia de fechamento não é válida."
            )
        if (
            "over_limit_policy" in values
            and (
                not isinstance(values["over_limit_policy"], str)
                or values["over_limit_policy"] not in {"reject", "confirm"}
            )
        ):
            raise RepositoryValidationError(
                "A política de limite excedido não é válida."
            )
        return self.repository.update_parameters(
            user_id,
            card_id,
            values,
            invoice_dates,
            self._today(user_id).isoformat(),
        )

    def list_purchases(self, user_id, card_id):
        return self.repository.list_purchases(user_id, card_id)

    def create_purchase(self, user_id, card_id, values):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Envie um objeto JSON válido.")
        over_limit_confirmed = values.get("over_limit_confirmed", False)
        if not isinstance(over_limit_confirmed, bool):
            raise RepositoryValidationError(
                "A confirmação de limite excedido é inválida."
            )
        clean = self._clean_purchase(
            {
                field: value
                for field, value in values.items()
                if field != "over_limit_confirmed"
            },
            creating=True,
        )
        return self.repository.create_purchase(
            user_id,
            card_id,
            clean,
            self._build_installment_plan,
            over_limit_confirmed=over_limit_confirmed,
        )

    def update_purchase(self, user_id, card_id, purchase_id, values):
        clean = self._clean_purchase(values, creating=False)
        return self.repository.update_purchase(
            user_id,
            card_id,
            purchase_id,
            clean,
            self._build_installment_plan,
        )

    def cancel_purchase(self, user_id, card_id, purchase_id):
        return self.repository.cancel_purchase(user_id, card_id, purchase_id)

    def list_invoices(self, user_id, card_id):
        return self.repository.list_invoices(
            user_id, card_id, self._today(user_id).isoformat()
        )

    def get_invoice(self, user_id, card_id, invoice_id):
        return self.repository.get_invoice(
            user_id, card_id, invoice_id, self._today(user_id).isoformat()
        )

    def pay_invoice(self, user_id, card_id, invoice_id, values):
        if not isinstance(values, dict) or set(values) != {
            "payment_date",
            "account_id",
        }:
            raise RepositoryValidationError(
                "Informe a data de pagamento e a conta."
            )
        payment_date = _validate_purchase_date(values["payment_date"]).isoformat()
        if payment_date > self._today(user_id).isoformat():
            raise RepositoryValidationError(
                "A data de pagamento não pode ser futura."
            )
        account_id = values["account_id"]
        _validate_positive_integer({"account_id": account_id}, "account_id")
        return self.repository.pay_invoice(
            user_id,
            card_id,
            invoice_id,
            payment_date,
            account_id,
            self._today(user_id).isoformat(),
        )

    @staticmethod
    def _clean_purchase(values, *, creating):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Envie um objeto JSON válido.")
        if set(values) - _PURCHASE_FIELDS:
            raise RepositoryValidationError("A compra contém campos não permitidos.")
        if creating and _PURCHASE_REQUIRED_FIELDS - set(values):
            raise RepositoryValidationError(
                "Informe descrição, data, valor, parcelas e categoria."
            )
        if not creating and not values:
            raise RepositoryValidationError("Informe ao menos um campo para atualizar.")

        clean = {}
        if "description" in values:
            description = values["description"]
            if (
                not isinstance(description, str)
                or not description.strip()
                or len(description.strip()) > 200
            ):
                raise RepositoryValidationError(
                    "A descrição deve ter de 1 a 200 caracteres."
                )
            clean["description"] = description.strip()
        if "purchase_date" in values:
            clean["purchase_date"] = _validate_purchase_date(
                values["purchase_date"]
            ).isoformat()
        if "total_amount_cents" in values:
            validate_money_cents(
                values["total_amount_cents"], label="O valor da compra"
            )
            clean["total_amount_cents"] = values["total_amount_cents"]
        if "installment_count" in values:
            _validate_positive_integer(
                values, "installment_count", _MAX_INSTALLMENTS
            )
            clean["installment_count"] = values["installment_count"]
        for field in ("category_id",):
            if field in values:
                _validate_positive_integer(values, field)
                clean[field] = values[field]
        if "subcategory_id" in values:
            subcategory_id = values["subcategory_id"]
            if subcategory_id is not None:
                _validate_positive_integer({"subcategory_id": subcategory_id}, "subcategory_id")
            clean["subcategory_id"] = subcategory_id
        if "notes" in values:
            notes = values["notes"]
            if notes is not None and (
                not isinstance(notes, str) or len(notes) > 1000
            ):
                raise RepositoryValidationError(
                    "As observações devem ter até 1.000 caracteres."
                )
            clean["notes"] = notes.strip() if isinstance(notes, str) else None

        total = clean.get("total_amount_cents")
        count = clean.get("installment_count")
        if creating and total < count:
            raise RepositoryValidationError(
                "O valor deve permitir ao menos um centavo em cada parcela."
            )
        return clean

    @staticmethod
    def _build_installment_plan(card, values, blocked_competences=()):
        purchase_day = _validate_purchase_date(values["purchase_date"])
        count = values["installment_count"]
        numbers = values.get("installment_numbers", list(range(1, count + 1)))
        amounts = _distribute_cents(values["total_amount_cents"], len(numbers))
        closing_day = card["closing_day"]
        closing_date = _month_with_day(
            purchase_day.year, purchase_day.month, closing_day
        )
        if purchase_day > closing_date or (
            purchase_day == closing_date
            and card["closing_day_policy"] == "after_close"
        ):
            start_year, start_month = _month_offset(
                purchase_day.year, purchase_day.month, 1
            )
        else:
            start_year, start_month = purchase_day.year, purchase_day.month

        blocked = set(blocked_competences)
        result = []
        used_competences = set(blocked)
        previous_cycle = None
        for index, installment_number in enumerate(numbers):
            year, month = _month_offset(
                start_year, start_month, installment_number - 1
            )
            while True:
                closing, due = invoice_dates(
                    f"{year:04d}-{month:02d}",
                    closing_day,
                    card["due_day"],
                )
                competence = due[:7]
                cycle = year * 12 + month
                if (
                    competence not in used_competences
                    and (previous_cycle is None or cycle > previous_cycle)
                ):
                    break
                year, month = _month_offset(year, month, 1)
            result.append(
                {
                    "installment_number": installment_number,
                    "amount_cents": amounts[index],
                    "competence": competence,
                    "closing_date": closing,
                    "due_date": due,
                }
            )
            used_competences.add(competence)
            previous_cycle = cycle
        return result

    def set_active(self, user_id, card_id, active):
        if not isinstance(active, bool):
            raise RepositoryValidationError("A situação do cartão é inválida.")
        return self.repository.set_active(user_id, card_id, active)

    def get_history(self, user_id, card_id):
        return self.repository.list_parameter_history(user_id, card_id)

    def _today(self, user_id):
        try:
            return datetime.now(
                ZoneInfo(self.repository.get_user_timezone(user_id))
            ).date()
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    def get_panel(self, user_id, card_id, competence=None):
        today = self._today(user_id)
        if competence in ("", None):
            competence = None
        elif (
            not isinstance(competence, str)
            or len(competence) != 7
            or competence[4] != "-"
        ):
            raise RepositoryValidationError(
                "A competência deve estar no formato AAAA-MM."
            )
        else:
            try:
                parsed_competence = date.fromisoformat(f"{competence}-01")
            except ValueError as error:
                raise RepositoryValidationError(
                    "A competência deve ser uma data válida no formato AAAA-MM."
                ) from error
            if parsed_competence.strftime("%Y-%m") != competence:
                raise RepositoryValidationError(
                    "A competência deve ser uma data válida no formato AAAA-MM."
                )
        data = self.repository.get_panel_data(
            user_id, card_id, today.isoformat(), competence
        )
        card = data["card"]
        next_close = next_closing_date(today, card["closing_day"])
        next_due = date.fromisoformat(
            invoice_dates(
                next_close.strftime("%Y-%m"),
                card["closing_day"],
                card["due_day"],
            )[1]
        )

        invoices = data.pop("invoices")
        current_index = next(
            (
                index
                for index, invoice in enumerate(invoices)
                if invoice["due_date"] >= today.isoformat()
            ),
            0 if invoices else None,
        )
        current_invoice = (
            invoices[current_index] if current_index is not None else None
        )
        future_invoices = (
            invoices[current_index + 1 :] if current_index is not None else []
        )
        limit_cents = card["credit_limit_cents"]
        used_cents = data["used_amount_cents"]
        utilization_tenths_percent = (
            (used_cents * 1000 + limit_cents // 2) // limit_cents
        )
        return {
            **data,
            "available_amount_cents": limit_cents - used_cents,
            "utilization_tenths_percent": utilization_tenths_percent,
            "current_invoice": current_invoice,
            "future_invoices": future_invoices,
            "next_closing_date": next_close.isoformat(),
            "next_due_date": next_due.isoformat(),
        }
