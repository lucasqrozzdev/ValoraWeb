from sqlalchemy import text

from app import db
from app.repositories import FinancialRepository, RecordNotFound
from app.repositories.financial import _utc_now


class GoalRepository:
    def __init__(self, financial_repository=None):
        self.financial = financial_repository or FinancialRepository()

    @staticmethod
    def _owner_id(user_id):
        return FinancialRepository._owner_id(user_id)

    @staticmethod
    def _get(connection, user_id, goal_id):
        row = connection.execute(
            text(
                """
                SELECT id, user_id, name, category, target_amount_cents,
                       accumulated_amount_cents, deadline, notes,
                       created_at, updated_at
                FROM financial_goals
                WHERE id = :goal_id AND user_id = :user_id AND deleted_at IS NULL
                """
            ),
            {"goal_id": goal_id, "user_id": user_id},
        ).mappings().first()
        if row is None:
            raise RecordNotFound("Meta não encontrada para este usuário.")
        return dict(row)

    def list_goals(self, user_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT id, user_id, name, category, target_amount_cents,
                           accumulated_amount_cents, deadline, notes,
                           created_at, updated_at
                    FROM financial_goals
                    WHERE user_id = :user_id AND deleted_at IS NULL
                    ORDER BY deadline, name COLLATE NOCASE, id
                    """
                ),
                {"user_id": owner_id},
            ).mappings()
            return [dict(row) for row in rows]

    def get_goal(self, user_id, goal_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            return self._get(connection, owner_id, goal_id)

    def create_goal(self, user_id, values):
        owner_id = self._owner_id(user_id)
        now = _utc_now()
        with db.engine.begin() as connection:
            result = connection.execute(
                text(
                    """
                    INSERT INTO financial_goals (
                        user_id, name, category, target_amount_cents,
                        accumulated_amount_cents, deadline, notes,
                        created_at, updated_at
                    ) VALUES (
                        :user_id, :name, :category, :target_amount_cents,
                        :accumulated_amount_cents, :deadline, :notes,
                        :created_at, :updated_at
                    )
                    """
                ),
                {
                    "user_id": owner_id,
                    **values,
                    "created_at": now,
                    "updated_at": now,
                },
            )
            goal = self._get(connection, owner_id, result.lastrowid)
            self.financial._audit(
                connection,
                owner_id,
                "financial_goals",
                goal["id"],
                "create",
                None,
                self.financial._snapshot(goal),
            )
            return goal

    def update_goal(self, user_id, goal_id, values):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            before = self._get(connection, owner_id, goal_id)
            updated = {**before, **values}
            updated_at = _utc_now()
            connection.execute(
                text(
                    """
                    UPDATE financial_goals
                    SET name = :name, category = :category,
                        target_amount_cents = :target_amount_cents,
                        accumulated_amount_cents = :accumulated_amount_cents,
                        deadline = :deadline, notes = :notes,
                        updated_at = :updated_at
                    WHERE id = :goal_id AND user_id = :user_id
                      AND deleted_at IS NULL
                    """
                ),
                {
                    **updated,
                    "updated_at": updated_at,
                    "goal_id": goal_id,
                    "user_id": owner_id,
                },
            )
            after = self._get(connection, owner_id, goal_id)
            self.financial._audit(
                connection,
                owner_id,
                "financial_goals",
                goal_id,
                "update",
                self.financial._snapshot(before),
                self.financial._snapshot(after),
            )
            return after

    def delete_goal(self, user_id, goal_id):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            before = self._get(connection, owner_id, goal_id)
            deleted_at = _utc_now()
            connection.execute(
                text(
                    """
                    UPDATE financial_goals
                    SET deleted_at = :deleted_at, updated_at = :deleted_at
                    WHERE id = :goal_id AND user_id = :user_id
                      AND deleted_at IS NULL
                    """
                ),
                {
                    "deleted_at": deleted_at,
                    "goal_id": goal_id,
                    "user_id": owner_id,
                },
            )
            after = {
                **before,
                "deleted_at": deleted_at,
                "updated_at": deleted_at,
            }
            self.financial._audit(
                connection,
                owner_id,
                "financial_goals",
                goal_id,
                "soft_delete",
                self.financial._snapshot(before),
                self.financial._snapshot(after),
            )
