from collections import defaultdict

from sqlalchemy import text

from app import db
from app.repositories import FinancialRepository, RecordNotFound, RepositoryValidationError
from app.repositories.financial import _utc_now


class InvestmentRepository:
    def __init__(self, financial_repository=None):
        self.financial = financial_repository or FinancialRepository()

    @staticmethod
    def _owner_id(user_id):
        return FinancialRepository._owner_id(user_id)

    def _get_investment(self, connection, user_id, investment_id):
        row = connection.execute(
            text(
                """
                SELECT * FROM investments
                WHERE id = :id AND user_id = :user_id AND active = 1
                """
            ),
            {"id": investment_id, "user_id": user_id},
        ).mappings().first()
        if row is None:
            raise RecordNotFound("Investimento não encontrado para este usuário.")
        return dict(row)

    def _get_movement(self, connection, user_id, investment_id, movement_id):
        row = connection.execute(
            text(
                """
                SELECT * FROM investment_movements
                WHERE id = :id AND user_id = :user_id
                  AND investment_id = :investment_id AND deleted_at IS NULL
                """
            ),
            {
                "id": movement_id,
                "user_id": user_id,
                "investment_id": investment_id,
            },
        ).mappings().first()
        if row is None:
            raise RecordNotFound("Movimentação não encontrada para este usuário.")
        return dict(row)

    def _validate_timeline(
        self, connection, user_id, investment, candidate=None, excluded_id=None
    ):
        rows = connection.execute(
            text(
                """
                SELECT id, movement_type, movement_date, amount_cents
                FROM investment_movements
                WHERE user_id = :user_id AND investment_id = :investment_id
                  AND deleted_at IS NULL
                """
            ),
            {"user_id": user_id, "investment_id": investment["id"]},
        ).mappings()
        timeline = [dict(row) for row in rows if row["id"] != excluded_id]
        if candidate is not None:
            timeline = [row for row in timeline if row["id"] != candidate.get("id")]
            timeline.append(candidate)
        timeline.sort(key=lambda row: (row["movement_date"], row.get("id") or 2**63))

        position = investment["opening_balance_cents"]
        for movement in timeline:
            if movement["movement_type"] == "withdrawal":
                position -= movement["amount_cents"]
            else:
                position += movement["amount_cents"]
            if position < 0:
                raise RepositoryValidationError(
                    "O resgate não pode exceder a posição disponível na data da movimentação."
                )

    def create_investment(self, user_id, values):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            for entity, field in (
                ("investment_types", "type_id"),
                ("institutions", "institution_id"),
            ):
                row = connection.execute(
                    text(
                        f"""
                        SELECT id FROM {entity}
                        WHERE id = :id AND user_id = :user_id AND active = 1
                        """
                    ),
                    {"id": values[field], "user_id": owner_id},
                ).first()
                if row is None:
                    raise RepositoryValidationError(
                        "Selecione um tipo e uma instituição ativos."
                    )

            result = connection.execute(
                text(
                    """
                    INSERT INTO investments (
                        user_id, type_id, institution_id, description,
                        opening_balance_cents
                    ) VALUES (
                        :user_id, :type_id, :institution_id, :description,
                        :opening_balance_cents
                    )
                    """
                ),
                {"user_id": owner_id, **values},
            )
            investment = self._get_investment(
                connection, owner_id, result.lastrowid
            )
            self.financial._audit(
                connection,
                owner_id,
                "investments",
                investment["id"],
                "create",
                None,
                self.financial._snapshot(investment),
            )
            return investment

    def create_movement(self, user_id, investment_id, values):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            investment = self._get_investment(connection, owner_id, investment_id)
            self._validate_timeline(
                connection,
                owner_id,
                investment,
                {
                    **values,
                    "id": None,
                },
            )
            if values["account_id"] is not None:
                account = connection.execute(
                    text(
                        """
                        SELECT id FROM accounts
                        WHERE id = :id AND user_id = :user_id AND active = 1
                        """
                    ),
                    {"id": values["account_id"], "user_id": owner_id},
                ).first()
                if account is None:
                    raise RepositoryValidationError("Selecione uma conta ativa.")

            result = connection.execute(
                text(
                    """
                    INSERT INTO investment_movements (
                        user_id, investment_id, movement_type, movement_date,
                        amount_cents, account_id, notes
                    ) VALUES (
                        :user_id, :investment_id, :movement_type, :movement_date,
                        :amount_cents, :account_id, :notes
                    )
                    """
                ),
                {
                    "user_id": owner_id,
                    "investment_id": investment_id,
                    **values,
                },
            )
            movement = self._get_movement(
                connection, owner_id, investment_id, result.lastrowid
            )
            self.financial._audit(
                connection,
                owner_id,
                "investment_movements",
                movement["id"],
                "create",
                None,
                self.financial._snapshot(movement),
            )
            return movement

    def get_movement(self, user_id, investment_id, movement_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            self._get_investment(connection, owner_id, investment_id)
            return self._get_movement(
                connection, owner_id, investment_id, movement_id
            )

    def update_movement(self, user_id, investment_id, movement_id, values):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            investment = self._get_investment(connection, owner_id, investment_id)
            before = self._get_movement(
                connection, owner_id, investment_id, movement_id
            )
            candidate = {**before, **values}
            self._validate_timeline(
                connection, owner_id, investment, candidate=candidate
            )
            if candidate["account_id"] is not None:
                account = connection.execute(
                    text(
                        """
                        SELECT id FROM accounts
                        WHERE id = :id AND user_id = :user_id AND active = 1
                        """
                    ),
                    {"id": candidate["account_id"], "user_id": owner_id},
                ).first()
                if account is None:
                    raise RepositoryValidationError("Selecione uma conta ativa.")
            connection.execute(
                text(
                    """
                    UPDATE investment_movements
                    SET movement_date = :movement_date,
                        amount_cents = :amount_cents,
                        account_id = :account_id,
                        notes = :notes,
                        updated_at = :updated_at
                    WHERE id = :id AND user_id = :user_id
                      AND investment_id = :investment_id AND deleted_at IS NULL
                    """
                ),
                {
                    **candidate,
                    "updated_at": _utc_now(),
                    "user_id": owner_id,
                    "investment_id": investment_id,
                },
            )
            after = self._get_movement(
                connection, owner_id, investment_id, movement_id
            )
            self.financial._audit(
                connection,
                owner_id,
                "investment_movements",
                movement_id,
                "update",
                self.financial._snapshot(before),
                self.financial._snapshot(after),
            )
            return after

    def delete_movement(self, user_id, investment_id, movement_id):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            investment = self._get_investment(connection, owner_id, investment_id)
            before = self._get_movement(
                connection, owner_id, investment_id, movement_id
            )
            self._validate_timeline(
                connection,
                owner_id,
                investment,
                excluded_id=movement_id,
            )
            now = _utc_now()
            connection.execute(
                text(
                    """
                    UPDATE investment_movements
                    SET deleted_at = :deleted_at, updated_at = :updated_at
                    WHERE id = :id AND user_id = :user_id
                      AND investment_id = :investment_id AND deleted_at IS NULL
                    """
                ),
                {
                    "deleted_at": now,
                    "updated_at": now,
                    "id": movement_id,
                    "user_id": owner_id,
                    "investment_id": investment_id,
                },
            )
            after = dict(before)
            after["deleted_at"] = now
            self.financial._audit(
                connection,
                owner_id,
                "investment_movements",
                movement_id,
                "soft_delete",
                self.financial._snapshot(before),
                self.financial._snapshot(after),
            )

    def list_investments(self, user_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT
                        i.id, i.type_id, it.name AS type_name,
                        i.institution_id, ins.name AS institution_name,
                        i.description, i.opening_balance_cents,
                        COALESCE(SUM(CASE WHEN m.movement_type = 'deposit'
                            THEN m.amount_cents ELSE 0 END), 0) AS deposits_cents,
                        COALESCE(SUM(CASE WHEN m.movement_type = 'withdrawal'
                            THEN m.amount_cents ELSE 0 END), 0) AS withdrawals_cents,
                        COALESCE(SUM(CASE WHEN m.movement_type = 'earnings'
                            THEN m.amount_cents ELSE 0 END), 0) AS earnings_cents,
                        i.opening_balance_cents
                          + COALESCE(SUM(CASE WHEN m.movement_type = 'deposit'
                              THEN m.amount_cents
                              WHEN m.movement_type = 'withdrawal'
                              THEN -m.amount_cents
                              WHEN m.movement_type = 'earnings'
                              THEN m.amount_cents ELSE 0 END), 0)
                          AS position_cents
                    FROM investments i
                    JOIN investment_types it
                      ON it.id = i.type_id AND it.user_id = i.user_id
                    JOIN institutions ins
                      ON ins.id = i.institution_id AND ins.user_id = i.user_id
                    LEFT JOIN investment_movements m
                      ON m.investment_id = i.id AND m.user_id = i.user_id
                     AND m.deleted_at IS NULL
                    WHERE i.user_id = :user_id AND i.active = 1
                    GROUP BY i.id
                    ORDER BY it.name COLLATE NOCASE, ins.name COLLATE NOCASE, i.id
                    """
                ),
                {"user_id": owner_id},
            ).mappings()
            investments = [dict(row) for row in rows]
            groups_by_type = defaultdict(int)
            groups_by_institution = defaultdict(int)
            for investment in investments:
                type_key = (investment["type_id"], investment["type_name"])
                institution_key = (
                    investment["institution_id"],
                    investment["institution_name"],
                )
                groups_by_type[type_key] += investment["position_cents"]
                groups_by_institution[institution_key] += investment["position_cents"]
                investment["movements"] = [
                    dict(movement)
                    for movement in connection.execute(
                        text(
                            """
                            SELECT
                                m.id, m.investment_id, m.movement_type,
                                m.movement_date, m.amount_cents, m.account_id,
                                a.name AS account_name, m.notes
                            FROM investment_movements m
                            LEFT JOIN accounts a
                              ON a.id = m.account_id AND a.user_id = m.user_id
                            WHERE m.user_id = :user_id
                              AND m.investment_id = :investment_id
                              AND m.deleted_at IS NULL
                            ORDER BY m.movement_date DESC, m.id DESC
                            """
                        ),
                        {
                            "user_id": owner_id,
                            "investment_id": investment["id"],
                        },
                    ).mappings()
                ]

        return {
            "items": investments,
            "groups_by_type": [
                {"type_id": key[0], "type_name": key[1], "position_cents": value}
                for key, value in sorted(groups_by_type.items(), key=lambda item: item[0][1])
            ],
            "groups_by_institution": [
                {
                    "institution_id": key[0],
                    "institution_name": key[1],
                    "position_cents": value,
                }
                for key, value in sorted(
                    groups_by_institution.items(), key=lambda item: item[0][1]
                )
            ],
            "total_position_cents": sum(
                investment["position_cents"] for investment in investments
            ),
        }
