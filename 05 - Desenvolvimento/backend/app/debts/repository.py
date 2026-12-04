from sqlalchemy import text

from app import db
from app.repositories import FinancialRepository, RecordNotFound, RepositoryValidationError
from app.repositories.financial import _utc_now


class DebtRepository:
    def __init__(self, financial_repository=None):
        self.financial = financial_repository or FinancialRepository()

    @staticmethod
    def _owner_id(user_id):
        return FinancialRepository._owner_id(user_id)

    def _get_debt(self, connection, user_id, debt_id):
        row = connection.execute(
            text(
                """
                SELECT * FROM debts
                WHERE id = :id AND user_id = :user_id AND deleted_at IS NULL
                """
            ),
            {"id": debt_id, "user_id": user_id},
        ).mappings().first()
        if row is None:
            raise RecordNotFound("Dívida não encontrada para este usuário.")
        return dict(row)

    def _get_installment(self, connection, user_id, debt_id, installment_id):
        row = connection.execute(
            text(
                """
                SELECT * FROM debt_installments
                WHERE id = :id AND user_id = :user_id AND debt_id = :debt_id
                  AND deleted_at IS NULL
                """
            ),
            {
                "id": installment_id,
                "user_id": user_id,
                "debt_id": debt_id,
            },
        ).mappings().first()
        if row is None:
            raise RecordNotFound("Parcela não encontrada para esta dívida.")
        return dict(row)

    def create_debt(self, user_id, values, first_due_date):
        owner_id = self._owner_id(user_id)
        with db.engine.begin() as connection:
            category = connection.execute(
                text(
                    """
                    SELECT id FROM categories
                    WHERE user_id = :user_id AND nature = 'expense'
                      AND active = 1 AND name = 'Dívidas' COLLATE NOCASE
                    ORDER BY id LIMIT 1
                    """
                ),
                {"user_id": owner_id},
            ).first()
            if category is None:
                raise RepositoryValidationError(
                    "Ative a categoria de despesa 'Dívidas' antes de cadastrar uma dívida."
                )
            payment_method = connection.execute(
                text(
                    """
                    SELECT id FROM payment_methods
                    WHERE user_id = :user_id AND active = 1
                      AND is_credit_card = 0
                    ORDER BY CASE name WHEN 'Pix' THEN 0 ELSE 1 END, id
                    LIMIT 1
                    """
                ),
                {"user_id": owner_id},
            ).first()
            if payment_method is None:
                raise RepositoryValidationError(
                    "Ative uma forma de pagamento sem cartão para gerar as parcelas."
                )

            opening_paid = values["opening_paid_installment_count"]
            status = (
                "settled"
                if opening_paid == values["installment_count"]
                else "active"
            )
            result = connection.execute(
                text(
                    """
                    INSERT INTO debts (
                        user_id, name, creditor, original_amount_cents,
                        installment_amount_cents, installment_count,
                        opening_paid_installment_count, due_day, status
                    ) VALUES (
                        :user_id, :name, :creditor, :original_amount_cents,
                        :installment_amount_cents, :installment_count,
                        :opening_paid_installment_count, :due_day, :status
                    )
                    """
                ),
                {
                    "user_id": owner_id,
                    **values,
                    "status": status,
                },
            )
            debt_id = result.lastrowid
            debt = self._get_debt(connection, owner_id, debt_id)
            self.financial._audit(
                connection,
                owner_id,
                "debts",
                debt_id,
                "create",
                None,
                self.financial._snapshot(debt),
            )

            for number in range(opening_paid + 1, values["installment_count"] + 1):
                due_date = first_due_date(number - opening_paid - 1)
                installment_result = connection.execute(
                    text(
                        """
                        INSERT INTO debt_installments (
                            user_id, debt_id, installment_number, due_date,
                            amount_cents, status
                        ) VALUES (
                            :user_id, :debt_id, :installment_number, :due_date,
                            :amount_cents, 'pending'
                        )
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "debt_id": debt_id,
                        "installment_number": number,
                        "due_date": due_date,
                        "amount_cents": values["installment_amount_cents"],
                    },
                )
                installment_id = installment_result.lastrowid
                installment = self._get_installment(
                    connection, owner_id, debt_id, installment_id
                )
                self.financial._audit(
                    connection,
                    owner_id,
                    "debt_installments",
                    installment_id,
                    "create",
                    None,
                    self.financial._snapshot(installment),
                )
                expense_result = connection.execute(
                    text(
                        """
                        INSERT INTO expenses (
                            user_id, description, amount_cents, transaction_date,
                            due_date, paid_date, competence, category_id,
                            category_nature, expense_type, payment_method_id,
                            account_id, status, origin, debt_installment_id, notes
                        ) VALUES (
                            :user_id, :description, :amount_cents, :due_date,
                            :due_date, NULL, :competence, :category_id, 'expense',
                            'fixed', :payment_method_id, NULL, 'pending', 'debt',
                            :installment_id, NULL
                        )
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "description": (
                            f"{values['name']} ({number}/{values['installment_count']})"
                        ),
                        "amount_cents": values["installment_amount_cents"],
                        "due_date": due_date,
                        "competence": due_date[:7],
                        "category_id": category.id,
                        "payment_method_id": payment_method.id,
                        "installment_id": installment_id,
                    },
                )
                expense = self.financial._get_in_connection(
                    connection, "expenses", owner_id, expense_result.lastrowid
                )
                self.financial._audit(
                    connection,
                    owner_id,
                    "expenses",
                    expense_result.lastrowid,
                    "create",
                    None,
                    self.financial._snapshot(expense),
                )

        return self.get_debt(user_id, debt_id)

    def list_debts(self, user_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            debts = [
                dict(row)
                for row in connection.execute(
                    text(
                        """
                        SELECT * FROM debts
                        WHERE user_id = :user_id AND deleted_at IS NULL
                        ORDER BY CASE status WHEN 'active' THEN 0 ELSE 1 END,
                                 name COLLATE NOCASE, id
                        """
                    ),
                    {"user_id": owner_id},
                ).mappings()
            ]
            for debt in debts:
                debt["installments"] = [
                    dict(row)
                    for row in connection.execute(
                        text(
                            """
                            SELECT di.id, di.installment_number, di.due_date,
                                   di.amount_cents, di.paid_date, di.account_id,
                                   di.status, e.id AS expense_id
                            FROM debt_installments di
                            LEFT JOIN expenses e
                              ON e.debt_installment_id = di.id
                             AND e.user_id = di.user_id AND e.deleted_at IS NULL
                            WHERE di.user_id = :user_id AND di.debt_id = :debt_id
                              AND di.deleted_at IS NULL
                            ORDER BY di.installment_number
                            """
                        ),
                        {"user_id": owner_id, "debt_id": debt["id"]},
                    ).mappings()
                ]
        return debts

    def get_debt(self, user_id, debt_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            self._get_debt(connection, owner_id, debt_id)
        for debt in self.list_debts(owner_id):
            if debt["id"] == debt_id:
                return debt
        raise RecordNotFound("Dívida não encontrada para este usuário.")

    def pay_installment(self, user_id, debt_id, installment_id, paid_date, account_id):
        owner_id = self._owner_id(user_id)
        now = _utc_now()
        with db.engine.begin() as connection:
            debt = self._get_debt(connection, owner_id, debt_id)
            installment = self._get_installment(
                connection, owner_id, debt_id, installment_id
            )
            if installment["status"] == "paid":
                raise RepositoryValidationError("Esta parcela já foi paga.")
            account = connection.execute(
                text(
                    """
                    SELECT id FROM accounts
                    WHERE id = :account_id AND user_id = :user_id AND active = 1
                    """
                ),
                {"account_id": account_id, "user_id": owner_id},
            ).first()
            if account is None:
                raise RepositoryValidationError("Selecione uma conta ativa.")
            expense = connection.execute(
                text(
                    """
                    SELECT * FROM expenses
                    WHERE user_id = :user_id AND debt_installment_id = :installment_id
                      AND origin = 'debt' AND deleted_at IS NULL
                    """
                ),
                {"user_id": owner_id, "installment_id": installment_id},
            ).mappings().first()
            if expense is None:
                raise RepositoryValidationError(
                    "A despesa vinculada a esta parcela não foi encontrada."
                )
            if expense["status"] == "paid":
                raise RepositoryValidationError("Esta parcela já foi paga.")

            connection.execute(
                text(
                    """
                    UPDATE debt_installments
                    SET status = 'paid', paid_date = :paid_date,
                        account_id = :account_id, updated_at = :updated_at
                    WHERE id = :id AND user_id = :user_id
                      AND debt_id = :debt_id AND status = 'pending'
                    """
                ),
                {
                    "paid_date": paid_date,
                    "account_id": account_id,
                    "updated_at": now,
                    "id": installment_id,
                    "user_id": owner_id,
                    "debt_id": debt_id,
                },
            )
            after_installment = self._get_installment(
                connection, owner_id, debt_id, installment_id
            )
            self.financial._audit(
                connection,
                owner_id,
                "debt_installments",
                installment_id,
                "update",
                self.financial._snapshot(installment),
                self.financial._snapshot(after_installment),
            )
            connection.execute(
                text(
                    """
                    UPDATE expenses
                    SET status = 'paid', paid_date = :paid_date,
                        account_id = :account_id, updated_at = :updated_at
                    WHERE id = :expense_id AND user_id = :user_id
                      AND status IN ('pending', 'overdue') AND deleted_at IS NULL
                    """
                ),
                {
                    "paid_date": paid_date,
                    "account_id": account_id,
                    "updated_at": now,
                    "expense_id": expense["id"],
                    "user_id": owner_id,
                },
            )
            after_expense = self.financial._get_in_connection(
                connection, "expenses", owner_id, expense["id"]
            )
            self.financial._audit(
                connection,
                owner_id,
                "expenses",
                expense["id"],
                "update",
                self.financial._snapshot(expense),
                self.financial._snapshot(after_expense),
            )

            remaining = connection.execute(
                text(
                    """
                    SELECT COUNT(*) AS remaining
                    FROM debt_installments
                    WHERE user_id = :user_id AND debt_id = :debt_id
                      AND status = 'pending' AND deleted_at IS NULL
                    """
                ),
                {"user_id": owner_id, "debt_id": debt_id},
            ).scalar_one()
            new_status = "settled" if remaining == 0 else "active"
            if new_status != debt["status"]:
                connection.execute(
                    text(
                        """
                        UPDATE debts SET status = :status, updated_at = :updated_at
                        WHERE id = :id AND user_id = :user_id
                        """
                    ),
                    {
                        "status": new_status,
                        "updated_at": now,
                        "id": debt_id,
                        "user_id": owner_id,
                    },
                )
                after_debt = self._get_debt(connection, owner_id, debt_id)
                self.financial._audit(
                    connection,
                    owner_id,
                    "debts",
                    debt_id,
                    "update",
                    self.financial._snapshot(debt),
                    self.financial._snapshot(after_debt),
                )
        return self.get_debt(owner_id, debt_id)
