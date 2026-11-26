from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.money import validate_money_cents
from app.investments.repository import InvestmentRepository
from app.repositories import FinancialRepository, RepositoryValidationError


def _positive_id(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise RepositoryValidationError(f"Selecione {field}.")
    return value


def _iso_date(value):
    if not isinstance(value, str):
        raise RepositoryValidationError("Informe a data da movimentação.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError("A data da movimentação é inválida.") from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError("A data da movimentação é inválida.")
    return value


class InvestmentService:
    def __init__(self, repository=None, financial_repository=None):
        self.repository = repository or InvestmentRepository()
        self.financial = financial_repository or FinancialRepository()

    def _today(self, user_id):
        user = self.financial.get("users", user_id, user_id)
        try:
            return datetime.now(ZoneInfo(user.get("timezone") or "UTC")).date()
        except ZoneInfoNotFoundError as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    def list_investments(self, user_id):
        result = self.repository.list_investments(user_id)
        today = self._today(user_id).isoformat()
        result["as_of_date"] = today
        return result

    def create_investment(self, user_id, values):
        required = {"type_id", "institution_id", "description"}
        allowed = required | {"opening_balance_cents"}
        if not required.issubset(values) or set(values) - allowed:
            raise RepositoryValidationError(
                "Informe tipo, instituição e descrição; saldo inicial é opcional."
            )
        description = values["description"]
        if not isinstance(description, str) or not description.strip():
            raise RepositoryValidationError("A descrição é obrigatória.")
        description = description.strip()
        if len(description) > 160:
            raise RepositoryValidationError("A descrição deve ter até 160 caracteres.")
        opening = values.get("opening_balance_cents", 0)
        opening = validate_money_cents(
            opening, label="O saldo inicial", allow_zero=True
        )
        clean = {
            "type_id": _positive_id(values["type_id"], "um tipo de investimento"),
            "institution_id": _positive_id(
                values["institution_id"], "uma instituição"
            ),
            "description": description,
            "opening_balance_cents": opening,
        }
        return self.repository.create_investment(user_id, clean)

    def _movement(self, user_id, values, current=None):
        allowed = {"movement_type", "movement_date", "amount_cents", "account_id", "notes"}
        if set(values) - allowed:
            raise RepositoryValidationError("A movimentação contém campos inválidos.")
        merged = {**(current or {}), **values}
        movement_type = merged.get("movement_type")
        if movement_type not in {"deposit", "withdrawal", "earnings"}:
            raise RepositoryValidationError("Selecione aporte, resgate ou rendimento.")
        amount = merged.get("amount_cents")
        amount = validate_money_cents(
            amount, label="O valor da movimentação"
        )
        movement_date = _iso_date(merged.get("movement_date"))
        if movement_date > self._today(user_id).isoformat():
            raise RepositoryValidationError(
                "A data da movimentação não pode ser futura."
            )

        account_id = merged.get("account_id")
        if movement_type == "earnings":
            if account_id not in (None, ""):
                raise RepositoryValidationError(
                    "Rendimentos não podem movimentar uma conta."
                )
            account_id = None
        else:
            account_id = _positive_id(account_id, "uma conta")
            account = self.financial.get("accounts", user_id, account_id)
            if not account["active"]:
                raise RepositoryValidationError("Selecione uma conta ativa.")
            opening_date = account.get("opening_balance_date")
            if opening_date and movement_date < opening_date:
                raise RepositoryValidationError(
                    "A data não pode ser anterior ao saldo inicial da conta."
                )

        notes = merged.get("notes")
        if notes is not None:
            if not isinstance(notes, str) or len(notes) > 1000:
                raise RepositoryValidationError(
                    "As observações devem ter até 1.000 caracteres."
                )
            notes = notes.strip() or None

        return {
            "movement_type": movement_type,
            "movement_date": movement_date,
            "amount_cents": amount,
            "account_id": account_id,
            "notes": notes,
        }

    def create_movement(self, user_id, investment_id, values):
        _positive_id(investment_id, "um investimento")
        return self.repository.create_movement(
            user_id, investment_id, self._movement(user_id, values)
        )

    def update_movement(self, user_id, investment_id, movement_id, values):
        _positive_id(investment_id, "um investimento")
        _positive_id(movement_id, "uma movimentação")
        current = self.repository.get_movement(
            user_id, investment_id, movement_id
        )
        if not values or "movement_type" in values:
            raise RepositoryValidationError(
                "Edite somente data, valor, conta ou observações."
            )
        clean = self._movement(user_id, values, current=current)
        clean.pop("movement_type")
        return self.repository.update_movement(
            user_id, investment_id, movement_id, clean
        )

    def delete_movement(self, user_id, investment_id, movement_id):
        _positive_id(investment_id, "um investimento")
        _positive_id(movement_id, "uma movimentação")
        self.repository.delete_movement(user_id, investment_id, movement_id)
