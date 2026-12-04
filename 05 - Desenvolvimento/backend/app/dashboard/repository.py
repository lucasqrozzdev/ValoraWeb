from sqlalchemy import text

from app import db
from app.repositories.financial import FinancialRepository


class DashboardRepository:
    def __init__(self):
        self.financial = FinancialRepository()

    @staticmethod
    def _owner_id(user_id):
        return FinancialRepository._owner_id(user_id)

    def period_activity(self, user_id, date_from, date_to, today):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            incomes = [
                dict(row)
                for row in connection.execute(
                    text(
                        """
                        SELECT i.id, i.description, i.amount_cents, i.account_id,
                               i.expected_date, i.received_date, i.status,
                               c.id AS category_id, c.name AS category_name,
                               o.id AS origin_id, o.name AS origin_name
                        FROM incomes i
                        JOIN categories c
                          ON c.id = i.category_id AND c.user_id = i.user_id
                        JOIN income_origins o
                          ON o.id = i.origin_id AND o.user_id = i.user_id
                        WHERE i.user_id = :user_id AND i.deleted_at IS NULL
                          AND (
                            (i.status = 'received'
                             AND i.received_date BETWEEN :date_from AND :date_to
                             AND i.received_date <= :today)
                            OR
                            (i.status = 'pending'
                             AND i.expected_date BETWEEN :date_from AND :date_to)
                          )
                        ORDER BY COALESCE(i.received_date, i.expected_date), i.id
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "date_from": date_from,
                        "date_to": date_to,
                        "today": today,
                    },
                ).mappings()
            ]
            expenses = [
                dict(row)
                for row in connection.execute(
                    text(
                        """
                        SELECT e.id, e.description, e.amount_cents, e.account_id,
                               e.due_date, e.paid_date, e.status, e.origin,
                               e.expense_type, e.recurrence_id,
                               e.debt_installment_id, e.purchase_installment_id,
                               c.id AS category_id, c.name AS category_name
                        FROM expenses e
                        JOIN categories c
                          ON c.id = e.category_id AND c.user_id = e.user_id
                        WHERE e.user_id = :user_id AND e.deleted_at IS NULL
                          AND (
                            (e.status = 'paid'
                             AND e.paid_date BETWEEN :date_from AND :date_to
                             AND e.paid_date <= :today)
                            OR
                            (e.status <> 'paid'
                             AND e.due_date BETWEEN :date_from AND :date_to)
                          )
                        ORDER BY COALESCE(e.paid_date, e.due_date), e.id
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "date_from": date_from,
                        "date_to": date_to,
                        "today": today,
                    },
                ).mappings()
            ]
        return incomes, expenses

    def invoice_total(self, user_id, competence):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            total = connection.execute(
                text(
                    """
                    SELECT COALESCE(SUM(i.total_amount_cents), 0)
                    FROM invoices i
                    WHERE i.user_id = :user_id
                      AND i.competence = :competence
                      AND i.deleted_at IS NULL
                    """
                ),
                {"user_id": owner_id, "competence": competence},
            ).scalar_one()
        return int(total)

    def upcoming_items(self, user_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            expenses = [
                dict(row)
                for row in connection.execute(
                    text(
                        """
                        SELECT e.id, e.description, e.amount_cents,
                               e.due_date, e.status, 'expense' AS item_type
                        FROM expenses e
                        WHERE e.user_id = :user_id AND e.deleted_at IS NULL
                          AND e.origin = 'manual' AND e.status <> 'paid'
                        """
                    ),
                    {"user_id": owner_id},
                ).mappings()
            ]
            installments = [
                dict(row)
                for row in connection.execute(
                    text(
                        """
                        SELECT di.id,
                               d.name || ' (' || di.installment_number || '/' ||
                                   d.installment_count || ')' AS description,
                               di.amount_cents,
                               di.due_date, di.status, 'debt_installment' AS item_type
                        FROM debt_installments di
                        JOIN debts d
                          ON d.id = di.debt_id AND d.user_id = di.user_id
                        WHERE di.user_id = :user_id AND di.deleted_at IS NULL
                          AND di.status = 'pending' AND d.deleted_at IS NULL
                          AND d.status = 'active'
                        """
                    ),
                    {"user_id": owner_id},
                ).mappings()
            ]
            invoices = [
                dict(row)
                for row in connection.execute(
                    text(
                        """
                        SELECT i.id,
                               c.name || ' - fatura ' || i.competence AS description,
                               i.total_amount_cents
                               AS amount_cents, i.due_date, i.status,
                               'invoice' AS item_type
                        FROM invoices i
                        JOIN cards c
                          ON c.id = i.card_id AND c.user_id = i.user_id
                        WHERE i.user_id = :user_id AND i.deleted_at IS NULL
                          AND i.status <> 'paid'
                        """
                    ),
                    {"user_id": owner_id},
                ).mappings()
            ]
        return expenses + installments + invoices
