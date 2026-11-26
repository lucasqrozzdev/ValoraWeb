import calendar
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.debts.repository import DebtRepository
from app.money import validate_money_cents
from app.repositories import FinancialRepository, RepositoryValidationError


def _positive_id(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise RepositoryValidationError(f"Selecione {field}.")
    return value


def _iso_date(value, field):
    if not isinstance(value, str):
        raise RepositoryValidationError(f"Informe {field}.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError(f"{field} inválida.") from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError(f"{field} inválida.")
    return parsed


def _month_date(start, month_offset, day):
    month_index = start.year * 12 + start.month - 1 + month_offset
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    return date(year, month, min(day, calendar.monthrange(year, month)[1])).isoformat()


class DebtService:
    def __init__(self, repository=None, financial_repository=None):
        self.repository = repository or DebtRepository()
        self.financial = financial_repository or FinancialRepository()

    def _today(self, user_id):
        user = self.financial.get("users", user_id, user_id)
        try:
            return datetime.now(ZoneInfo(user.get("timezone") or "UTC")).date()
        except ZoneInfoNotFoundError as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    def _decorate(self, user_id, debt):
        today = self._today(user_id)
        paid = debt["opening_paid_installment_count"] + sum(
            installment["status"] == "paid"
            for installment in debt["installments"]
        )
        paid = min(paid, debt["installment_count"])
        remaining_count = max(debt["installment_count"] - paid, 0)
        pending = [
            installment
            for installment in debt["installments"]
            if installment["status"] == "pending"
        ]
        for installment in debt["installments"]:
            due_date = date.fromisoformat(installment["due_date"])
            installment["overdue"] = (
                installment["status"] == "pending" and due_date < today
            )
            installment["due_soon"] = (
                installment["status"] == "pending"
                and today <= due_date <= today + timedelta(days=7)
            )
        overdue_count = sum(item["overdue"] for item in debt["installments"])
        debt.update(
            {
                "paid_installment_count": paid,
                "remaining_installment_count": remaining_count,
                "amortized_amount_cents": paid
                * debt["installment_amount_cents"],
                "debt_balance_cents": remaining_count
                * debt["installment_amount_cents"],
                "next_due_date": min(
                    (item["due_date"] for item in pending), default=None
                ),
                "overdue_installment_count": overdue_count,
                "alert": (
                    "overdue"
                    if overdue_count
                    else "due_soon"
                    if any(item["due_soon"] for item in pending)
                    else "settled"
                    if remaining_count == 0
                    else "none"
                ),
            }
        )
        return debt

    def list_debts(self, user_id):
        return {
            "items": [
                self._decorate(user_id, debt)
                for debt in self.repository.list_debts(user_id)
            ]
        }

    def create_debt(self, user_id, values):
        allowed = {
            "name",
            "creditor",
            "original_amount_cents",
            "installment_amount_cents",
            "installment_count",
            "opening_paid_installment_count",
            "due_day",
        }
        if set(values) != allowed:
            raise RepositoryValidationError(
                "Informe os dados da dívida, o dia de vencimento e as parcelas já pagas."
            )
        clean = {}
        for field, max_length in (("name", 160), ("creditor", 120)):
            value = values[field]
            if not isinstance(value, str) or not value.strip():
                raise RepositoryValidationError(
                    "O nome da dívida e o credor são obrigatórios."
                )
            value = value.strip()
            if len(value) > max_length:
                raise RepositoryValidationError(
                    f"{field} deve ter até {max_length} caracteres."
                )
            clean[field] = value
        for field in ("original_amount_cents", "installment_amount_cents"):
            clean[field] = validate_money_cents(
                values[field],
                label=(
                    "O valor original"
                    if field == "original_amount_cents"
                    else "O valor da parcela"
                ),
            )
        count = values["installment_count"]
        paid = values["opening_paid_installment_count"]
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 600:
            raise RepositoryValidationError(
                "A quantidade de parcelas deve estar entre 1 e 600."
            )
        if isinstance(paid, bool) or not isinstance(paid, int) or not 0 <= paid <= count:
            raise RepositoryValidationError(
                "As parcelas já pagas devem estar entre zero e o total contratado."
            )
        due_day = values["due_day"]
        if isinstance(due_day, bool) or not isinstance(due_day, int) or not 1 <= due_day <= 31:
            raise RepositoryValidationError(
                "O dia de vencimento deve estar entre 1 e 31."
            )
        clean.update(
            {
                "installment_count": count,
                "opening_paid_installment_count": paid,
                "due_day": due_day,
            }
        )
        today = self._today(user_id)
        month_offset = 0 if today.day <= due_day else 1
        return self._decorate(
            user_id,
            self.repository.create_debt(user_id, clean, lambda offset: _month_date(
                today, month_offset + offset, due_day
            )),
        )

    def pay_installment(self, user_id, debt_id, installment_id, values):
        if set(values) != {"paid_date", "account_id"}:
            raise RepositoryValidationError(
                "Informe a data de pagamento e a conta."
            )
        paid_date = _iso_date(values["paid_date"], "a data de pagamento")
        if paid_date > self._today(user_id):
            raise RepositoryValidationError(
                "A data de pagamento não pode ser futura."
            )
        account_id = _positive_id(values["account_id"], "uma conta")
        account = self.financial.get("accounts", user_id, account_id)
        if not account["active"]:
            raise RepositoryValidationError("Selecione uma conta ativa.")
        if account.get("opening_balance_date") and paid_date.isoformat() < account[
            "opening_balance_date"
        ]:
            raise RepositoryValidationError(
                "A data de pagamento não pode ser anterior ao saldo inicial da conta."
            )
        debt = self.repository.pay_installment(
            user_id,
            _positive_id(debt_id, "uma dívida"),
            _positive_id(installment_id, "uma parcela"),
            paid_date.isoformat(),
            account_id,
        )
        return self._decorate(user_id, debt)
