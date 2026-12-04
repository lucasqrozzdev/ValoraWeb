from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.goals.repository import GoalRepository
from app.money import validate_money_cents
from app.repositories import FinancialRepository, RepositoryValidationError


_EDITABLE_FIELDS = {
    "name",
    "category",
    "target_amount_cents",
    "accumulated_amount_cents",
    "deadline",
    "notes",
}


def _positive_id(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise RepositoryValidationError("Meta não encontrada para este usuário.")
    return value


def _valid_date(value):
    if not isinstance(value, str):
        raise RepositoryValidationError("Informe uma data limite válida.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError("Informe uma data limite válida.") from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError("Informe uma data limite válida.")
    return value


def calculate_progress(goal, today):
    target = goal["target_amount_cents"]
    accumulated = goal["accumulated_amount_cents"]
    deadline = date.fromisoformat(goal["deadline"])
    remaining = max(0, target - accumulated)
    progress_basis_points = min(
        10_000,
        (accumulated * 10_000 + target // 2) // target,
    )
    month_difference = (
        (deadline.year - today.year) * 12 + deadline.month - today.month
    )
    months_remaining = (
        max(1, month_difference) if deadline >= today else 0
    )

    if accumulated >= target:
        status = "achieved"
    elif deadline < today:
        status = "expired"
    else:
        status = "in_progress"

    monthly_contribution = (
        (remaining + months_remaining - 1) // months_remaining
        if status == "in_progress"
        else 0
    )
    labels = {
        "in_progress": "Em progresso",
        "achieved": "Atingida",
        "expired": "Prazo expirado",
    }
    return {
        **goal,
        "remaining_cents": remaining,
        "progress_basis_points": progress_basis_points,
        "months_remaining": months_remaining,
        "monthly_contribution_cents": monthly_contribution,
        "status": status,
        "status_label": labels[status],
    }


class GoalService:
    def __init__(self, repository=None, financial_repository=None):
        self.financial = financial_repository or FinancialRepository()
        self.repository = repository or GoalRepository(self.financial)

    def _today(self, user_id):
        user = self.financial.get("users", user_id, user_id)
        try:
            return datetime.now(ZoneInfo(user.get("timezone") or "UTC")).date()
        except ZoneInfoNotFoundError as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    @staticmethod
    def _amount(value, field, minimum):
        label = (
            "O valor desejado"
            if field == "target_amount_cents"
            else "O valor acumulado"
        )
        return validate_money_cents(
            value, label=label, allow_zero=minimum == 0
        )

    @classmethod
    def _validated_values(cls, values, current=None):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Os dados da meta devem ser um objeto.")
        if set(values) - _EDITABLE_FIELDS:
            raise RepositoryValidationError("A meta contém campos inválidos.")
        if current is None and not {
            "name", "category", "target_amount_cents", "deadline"
        }.issubset(values):
            raise RepositoryValidationError(
                "Informe nome, categoria, valor desejado e data limite."
            )
        if current is not None and not values:
            raise RepositoryValidationError("Informe ao menos um campo para alteração.")

        merged = {**(current or {}), **values}
        name = merged.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
            raise RepositoryValidationError(
                "O nome da meta é obrigatório e deve ter até 100 caracteres."
            )
        category = merged.get("category")
        if (
            not isinstance(category, str)
            or not category.strip()
            or len(category.strip()) > 80
        ):
            raise RepositoryValidationError(
                "A categoria é obrigatória e deve ter até 80 caracteres."
            )
        target = cls._amount(
            merged.get("target_amount_cents"), "target_amount_cents", 1
        )
        accumulated = cls._amount(
            merged.get("accumulated_amount_cents", 0),
            "accumulated_amount_cents",
            0,
        )
        deadline = _valid_date(merged.get("deadline"))
        notes = merged.get("notes")
        if notes is not None:
            if not isinstance(notes, str) or len(notes) > 1000:
                raise RepositoryValidationError(
                    "As observações devem ter até 1.000 caracteres."
                )
            notes = notes.strip() or None

        return {
            "name": name.strip(),
            "category": category.strip(),
            "target_amount_cents": target,
            "accumulated_amount_cents": accumulated,
            "deadline": deadline,
            "notes": notes,
        }

    def list_goals(self, user_id, as_of=None):
        today = as_of or self._today(user_id)
        items = [
            calculate_progress(goal, today)
            for goal in self.repository.list_goals(user_id)
        ]
        return {"as_of_date": today.isoformat(), "items": items}

    def create_goal(self, user_id, values):
        clean = self._validated_values(values)
        today = self._today(user_id)
        goal = self.repository.create_goal(user_id, clean)
        return calculate_progress(goal, today)

    def update_goal(self, user_id, goal_id, values):
        _positive_id(goal_id)
        today = self._today(user_id)
        current = self.repository.get_goal(user_id, goal_id)
        clean = self._validated_values(values, current=current)
        goal = self.repository.update_goal(user_id, goal_id, clean)
        return calculate_progress(goal, today)

    def delete_goal(self, user_id, goal_id):
        _positive_id(goal_id)
        self.repository.delete_goal(user_id, goal_id)
