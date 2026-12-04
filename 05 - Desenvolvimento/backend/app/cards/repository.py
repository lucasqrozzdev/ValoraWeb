from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import db
from app.repositories import RecordNotFound, RepositoryValidationError
from app.repositories.financial import FinancialRepository, _validate_payload


class CardsRepository:
    def __init__(self, financial_repository=None):
        self.financial = financial_repository or FinancialRepository()

    def list_cards(self, user_id):
        return self.financial.list("cards", user_id, include_inactive=True)

    def get_card(self, user_id, card_id, connection=None):
        if connection is not None:
            return self.financial._get_in_connection(
                connection, "cards", user_id, card_id, include_inactive=True
            )
        return self.financial.get(
            "cards", user_id, card_id, include_inactive=True
        )

    def get_user_timezone(self, user_id):
        return self.financial.get("users", user_id, user_id)["timezone"]

    def create_card(self, user_id, institution_id, values):
        owner_id = self.financial._owner_id(user_id)

        try:
            with db.engine.begin() as connection:
                institution = connection.execute(
                    text(
                        """
                        SELECT name FROM institutions
                        WHERE id = :institution_id AND user_id = :user_id
                          AND active = 1
                        """
                    ),
                    {"institution_id": institution_id, "user_id": owner_id},
                ).mappings().first()
                if institution is None:
                    raise RepositoryValidationError(
                        "Selecione uma instituição financeira ativa cadastrada."
                    )
                payload = _validate_payload(
                    "cards", {**values, "institution": institution["name"]}
                )
                payload["user_id"] = owner_id
                columns = list(payload)
                statement = text(
                    f"INSERT INTO cards ({', '.join(columns)}) "
                    f"VALUES ({', '.join(':' + column for column in columns)})"
                )
                result = connection.execute(statement, payload)
                card_id = result.lastrowid
                card = self.get_card(owner_id, card_id, connection)
                self.financial._audit(
                    connection,
                    owner_id,
                    "cards",
                    card_id,
                    "create",
                    None,
                    self.financial._snapshot(card),
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO card_parameter_history (
                            user_id, card_id, credit_limit_cents, closing_day,
                            due_day, closing_day_policy, event_type, effective_at
                        ) VALUES (
                            :user_id, :card_id, :credit_limit_cents,
                            :closing_day, :due_day, :closing_day_policy,
                            'created', :effective_at
                        )
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "card_id": card_id,
                        "credit_limit_cents": card["credit_limit_cents"],
                        "closing_day": card["closing_day"],
                        "due_day": card["due_day"],
                        "closing_day_policy": card["closing_day_policy"],
                        "effective_at": card["created_at"],
                    },
                )
                return card
        except IntegrityError as error:
            raise RepositoryValidationError(
                "O nome do cartão já está em uso ou os dados violam uma regra."
            ) from error

    def update_parameters(
        self, user_id, card_id, values, date_calculator, today
    ):
        owner_id = self.financial._owner_id(user_id)
        payload = _validate_payload("cards", values)
        if not payload:
            raise RepositoryValidationError("Informe ao menos um parâmetro.")

        try:
            with db.engine.begin() as connection:
                before = self.get_card(owner_id, card_id, connection)
                changed = {
                    field: value
                    for field, value in payload.items()
                    if before[field] != value
                }
                if not changed:
                    return before

                assignments = ", ".join(
                    f"{field} = :{field}" for field in changed
                )
                connection.execute(
                    text(
                        f"UPDATE cards SET {assignments}, "
                        "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
                        "WHERE id = :card_id AND user_id = :user_id"
                    ),
                    {**changed, "card_id": card_id, "user_id": owner_id},
                )
                after = self.get_card(owner_id, card_id, connection)

                invoices = connection.execute(
                    text(
                        """
                        SELECT * FROM invoices
                        WHERE user_id = :user_id AND card_id = :card_id
                          AND status = 'open' AND deleted_at IS NULL
                        """
                    ),
                    {"user_id": owner_id, "card_id": card_id},
                ).mappings()
                for invoice_row in invoices:
                    invoice = dict(invoice_row)
                    closing_date, due_date = date_calculator(
                        invoice["competence"],
                        after["closing_day"],
                        after["due_day"],
                    )
                    if (
                        invoice["closing_date"] == closing_date
                        and invoice["due_date"] == due_date
                    ):
                        continue
                    connection.execute(
                        text(
                            """
                            UPDATE invoices
                            SET closing_date = :closing_date,
                                due_date = :due_date,
                                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                            WHERE id = :invoice_id AND user_id = :user_id
                              AND card_id = :card_id AND status = 'open'
                            """
                        ),
                        {
                            "closing_date": closing_date,
                            "due_date": due_date,
                            "invoice_id": invoice["id"],
                            "user_id": owner_id,
                            "card_id": card_id,
                        },
                    )
                    updated_invoice = dict(
                        connection.execute(
                            text(
                                "SELECT * FROM invoices WHERE id = :invoice_id "
                                "AND user_id = :user_id"
                            ),
                            {
                                "invoice_id": invoice["id"],
                                "user_id": owner_id,
                            },
                        ).mappings().one()
                    )
                    self.financial._audit(
                        connection,
                        owner_id,
                        "invoices",
                        invoice["id"],
                        "update",
                        self.financial._snapshot(invoice),
                        self.financial._snapshot(updated_invoice),
                    )
                    installments = connection.execute(
                        text(
                            """
                            SELECT * FROM purchase_installments
                            WHERE user_id = :user_id AND card_id = :card_id
                              AND invoice_id = :invoice_id
                              AND status IN ('billable', 'billed')
                              AND deleted_at IS NULL
                            """
                        ),
                        {
                            "user_id": owner_id,
                            "card_id": card_id,
                            "invoice_id": invoice["id"],
                        },
                    ).mappings()
                    for installment_row in installments:
                        installment = dict(installment_row)
                        if installment["due_date"] == due_date:
                            continue
                        connection.execute(
                            text(
                                """
                                UPDATE purchase_installments
                                SET due_date = :due_date,
                                    updated_at = strftime(
                                        '%Y-%m-%dT%H:%M:%fZ', 'now'
                                    )
                                WHERE id = :installment_id
                                  AND user_id = :user_id AND card_id = :card_id
                                  AND invoice_id = :invoice_id
                                  AND status IN ('billable', 'billed')
                                """
                            ),
                            {
                                "due_date": due_date,
                                "installment_id": installment["id"],
                                "user_id": owner_id,
                                "card_id": card_id,
                                "invoice_id": invoice["id"],
                            },
                        )
                        updated_installment = dict(
                            connection.execute(
                                text(
                                    "SELECT * FROM purchase_installments "
                                    "WHERE id = :installment_id "
                                    "AND user_id = :user_id"
                                ),
                                {
                                    "installment_id": installment["id"],
                                    "user_id": owner_id,
                                },
                            ).mappings().one()
                        )
                        self.financial._audit(
                            connection,
                            owner_id,
                            "purchase_installments",
                            installment["id"],
                            "update",
                            self.financial._snapshot(installment),
                            self.financial._snapshot(updated_installment),
                        )
                        expenses = connection.execute(
                            text(
                                """
                                SELECT * FROM expenses
                                WHERE user_id = :user_id
                                  AND purchase_installment_id = :installment_id
                                  AND origin = 'card'
                                  AND status IN ('pending', 'overdue')
                                  AND deleted_at IS NULL
                                """
                            ),
                            {
                                "user_id": owner_id,
                                "installment_id": installment["id"],
                            },
                        ).mappings()
                        for expense_row in expenses:
                            expense = dict(expense_row)
                            if expense["due_date"] == due_date:
                                continue
                            next_status = expense["status"]
                            if next_status == "overdue" and due_date >= today:
                                next_status = "pending"
                            connection.execute(
                                text(
                                    """
                                    UPDATE expenses
                                    SET due_date = :due_date, status = :status,
                                        updated_at = strftime(
                                            '%Y-%m-%dT%H:%M:%fZ', 'now'
                                        )
                                    WHERE id = :expense_id AND user_id = :user_id
                                      AND purchase_installment_id = :installment_id
                                      AND status IN ('pending', 'overdue')
                                    """
                                ),
                                {
                                    "due_date": due_date,
                                    "status": next_status,
                                    "expense_id": expense["id"],
                                    "user_id": owner_id,
                                    "installment_id": installment["id"],
                                },
                            )
                            updated_expense = dict(
                                connection.execute(
                                    text(
                                        "SELECT * FROM expenses WHERE id = :expense_id "
                                        "AND user_id = :user_id"
                                    ),
                                    {
                                        "expense_id": expense["id"],
                                        "user_id": owner_id,
                                    },
                                ).mappings().one()
                            )
                            self.financial._audit(
                                connection,
                                owner_id,
                                "expenses",
                                expense["id"],
                                "update",
                                self.financial._snapshot(expense),
                                self.financial._snapshot(updated_expense),
                            )

                self.financial._audit(
                    connection,
                    owner_id,
                    "cards",
                    card_id,
                    "update",
                    self.financial._snapshot(before),
                    self.financial._snapshot(after),
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO card_parameter_history (
                            user_id, card_id, credit_limit_cents, closing_day,
                            due_day, closing_day_policy, event_type
                        ) VALUES (
                            :user_id, :card_id, :credit_limit_cents,
                            :closing_day, :due_day, :closing_day_policy,
                            'updated'
                        )
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "card_id": card_id,
                        "credit_limit_cents": after["credit_limit_cents"],
                        "closing_day": after["closing_day"],
                        "due_day": after["due_day"],
                        "closing_day_policy": after["closing_day_policy"],
                    },
                )
                return after
        except RecordNotFound:
            raise
        except IntegrityError as error:
            raise RepositoryValidationError(
                "Os parâmetros do cartão violam uma regra de integridade."
            ) from error

    def set_active(self, user_id, card_id, active):
        owner_id = self.financial._owner_id(user_id)
        try:
            with db.engine.begin() as connection:
                before = self.get_card(owner_id, card_id, connection)
                if bool(before["active"]) == active:
                    return before
                connection.execute(
                    text(
                        """
                        UPDATE cards
                        SET active = :active,
                            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                        WHERE id = :card_id AND user_id = :user_id
                        """
                    ),
                    {
                        "active": int(active),
                        "card_id": card_id,
                        "user_id": owner_id,
                    },
                )
                after = self.get_card(owner_id, card_id, connection)
                self.financial._audit(
                    connection,
                    owner_id,
                    "cards",
                    card_id,
                    "update" if active else "deactivate",
                    self.financial._snapshot(before),
                    self.financial._snapshot(after),
                )
                return after
        except IntegrityError as error:
            raise RepositoryValidationError(
                "Já existe um cartão ativo com esse nome."
            ) from error

    def list_parameter_history(self, user_id, card_id):
        owner_id = self.financial._owner_id(user_id)
        with db.engine.connect() as connection:
            self.get_card(owner_id, card_id, connection)
            rows = connection.execute(
                text(
                    """
                    SELECT id, card_id, credit_limit_cents, closing_day, due_day,
                           closing_day_policy, event_type, effective_at
                    FROM card_parameter_history
                    WHERE user_id = :user_id AND card_id = :card_id
                    ORDER BY effective_at DESC, id DESC
                    """
                ),
                {"user_id": owner_id, "card_id": card_id},
            ).mappings()
            return [dict(row) for row in rows]

    def list_purchases(self, user_id, card_id):
        owner_id = self.financial._owner_id(user_id)
        with db.engine.connect() as connection:
            self.get_card(owner_id, card_id, connection)
            rows = connection.execute(
                text(
                    """
                    SELECT p.*, c.name AS category_name,
                           s.name AS subcategory_name,
                           COALESCE(SUM(CASE WHEN pi.status = 'paid'
                             AND pi.deleted_at IS NULL
                             THEN pi.amount_cents ELSE 0 END), 0)
                               AS paid_amount_cents,
                           COALESCE(SUM(CASE WHEN pi.status = 'paid'
                             AND pi.deleted_at IS NULL THEN 1 ELSE 0 END), 0)
                               AS paid_installment_count,
                           COALESCE(SUM(CASE WHEN pi.status IN ('billable', 'billed')
                             AND pi.deleted_at IS NULL THEN 1 ELSE 0 END), 0)
                               AS unpaid_installment_count
                    FROM purchases p
                    JOIN categories c
                      ON c.id = p.category_id AND c.user_id = p.user_id
                    LEFT JOIN subcategories s
                      ON s.id = p.subcategory_id AND s.category_id = p.category_id
                     AND s.user_id = p.user_id
                    LEFT JOIN purchase_installments pi
                      ON pi.purchase_id = p.id AND pi.user_id = p.user_id
                    WHERE p.user_id = :user_id AND p.card_id = :card_id
                      AND p.deleted_at IS NULL
                    GROUP BY p.id
                    ORDER BY p.purchase_date DESC, p.id DESC
                    """
                ),
                {"user_id": owner_id, "card_id": card_id},
            ).mappings()
            items = [dict(row) for row in rows]
            installments = connection.execute(
                text(
                    """
                    SELECT pi.*, i.competence, i.status AS invoice_status
                    FROM purchase_installments pi
                    JOIN invoices i
                      ON i.id = pi.invoice_id AND i.user_id = pi.user_id
                    WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                      AND pi.deleted_at IS NULL
                    ORDER BY pi.purchase_id, pi.installment_number
                    """
                ),
                {"user_id": owner_id, "card_id": card_id},
            ).mappings()
            by_purchase = {}
            for installment in installments:
                by_purchase.setdefault(installment["purchase_id"], []).append(
                    dict(installment)
                )
            for item in items:
                item["installments"] = by_purchase.get(item["id"], [])
                item["can_change_schedule"] = (
                    not item["cancelled_at"]
                    and item["unpaid_installment_count"] > 0
                )
            return items

    @staticmethod
    def _invoice_status_expression():
        return (
            "CASE WHEN i.status = 'paid' THEN 'paid' "
            "WHEN i.closing_date > :today THEN 'open' "
            "WHEN i.due_date < :today THEN 'overdue' "
            "ELSE 'closed' END"
        )

    def list_invoices(self, user_id, card_id, today):
        owner_id = self.financial._owner_id(user_id)
        with db.engine.connect() as connection:
            self.get_card(owner_id, card_id, connection)
            status_expression = self._invoice_status_expression()
            rows = connection.execute(
                text(
                    f"""
                    SELECT i.id, i.card_id, i.competence, i.closing_date,
                           i.due_date, i.total_amount_cents, i.status,
                           {status_expression} AS display_status,
                           COUNT(pi.id) AS installment_count
                    FROM invoices i
                    LEFT JOIN purchase_installments pi
                      ON pi.invoice_id = i.id AND pi.user_id = i.user_id
                     AND pi.deleted_at IS NULL
                    WHERE i.user_id = :user_id AND i.card_id = :card_id
                      AND i.deleted_at IS NULL
                    GROUP BY i.id
                    ORDER BY i.due_date DESC, i.id DESC
                    """
                ),
                {"user_id": owner_id, "card_id": card_id, "today": today},
            ).mappings()
            invoices = [dict(row) for row in rows]
            for invoice in invoices:
                invoice["status"] = invoice.pop("display_status")
            return invoices

    def get_invoice(self, user_id, card_id, invoice_id, today):
        owner_id = self.financial._owner_id(user_id)
        with db.engine.connect() as connection:
            self.get_card(owner_id, card_id, connection)
            return self._invoice_detail(
                connection, owner_id, card_id, invoice_id, today
            )

    def _invoice_detail(self, connection, user_id, card_id, invoice_id, today):
        status_expression = self._invoice_status_expression()
        invoice_row = connection.execute(
            text(
                f"""
                SELECT i.*, card.name AS card_name,
                       {status_expression} AS display_status,
                       payment.payment_date, payment.account_id,
                       COALESCE(payment.amount_cents, 0) AS paid_amount_cents,
                       account.name AS account_name
                FROM invoices i
                JOIN cards card
                  ON card.id = i.card_id AND card.user_id = i.user_id
                LEFT JOIN invoice_payments payment
                  ON payment.invoice_id = i.id AND payment.user_id = i.user_id
                 AND payment.reversed_at IS NULL
                LEFT JOIN accounts account
                  ON account.id = payment.account_id
                 AND account.user_id = payment.user_id
                WHERE i.id = :invoice_id AND i.user_id = :user_id
                  AND i.card_id = :card_id AND i.deleted_at IS NULL
                """
            ),
            {
                "invoice_id": invoice_id,
                "user_id": user_id,
                "card_id": card_id,
                "today": today,
            },
        ).mappings().first()
        if invoice_row is None:
            raise RecordNotFound("Fatura não encontrada.")
        invoice = dict(invoice_row)
        invoice["status"] = invoice.pop("display_status")
        installments = connection.execute(
            text(
                """
                SELECT pi.id, pi.purchase_id, pi.installment_number,
                       pi.due_date, pi.amount_cents, pi.status, pi.paid_at,
                       p.description AS purchase_description,
                       p.purchase_date, p.installment_count,
                       category.name AS category_name
                FROM purchase_installments pi
                JOIN purchases p
                  ON p.id = pi.purchase_id AND p.user_id = pi.user_id
                 AND p.card_id = pi.card_id
                JOIN categories category
                  ON category.id = p.category_id AND category.user_id = p.user_id
                WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                  AND pi.invoice_id = :invoice_id AND pi.deleted_at IS NULL
                  AND p.deleted_at IS NULL AND p.cancelled_at IS NULL
                ORDER BY p.purchase_date, p.id, pi.installment_number
                """
            ),
            {
                "user_id": user_id,
                "card_id": card_id,
                "invoice_id": invoice_id,
            },
        ).mappings()
        payments = connection.execute(
            text(
                """
                SELECT payment.id, payment.amount_cents, payment.payment_date,
                       payment.reversed_at, account.name AS account_name
                FROM invoice_payments payment
                JOIN accounts account
                  ON account.id = payment.account_id
                 AND account.user_id = payment.user_id
                WHERE payment.user_id = :user_id
                  AND payment.invoice_id = :invoice_id
                ORDER BY payment.payment_date DESC, payment.id DESC
                """
            ),
            {"user_id": user_id, "invoice_id": invoice_id},
        ).mappings()
        return {
            "invoice": invoice,
            "installments": [dict(row) for row in installments],
            "payments": [dict(row) for row in payments],
        }

    def pay_invoice(
        self, user_id, card_id, invoice_id, payment_date, account_id, today
    ):
        owner_id = self.financial._owner_id(user_id)
        try:
            with db.engine.begin() as connection:
                self.get_card(owner_id, card_id, connection)
                invoice_row = connection.execute(
                    text(
                        """
                        SELECT * FROM invoices
                        WHERE id = :invoice_id AND user_id = :user_id
                          AND card_id = :card_id AND deleted_at IS NULL
                        """
                    ),
                    {
                        "invoice_id": invoice_id,
                        "user_id": owner_id,
                        "card_id": card_id,
                    },
                ).mappings().first()
                if invoice_row is None:
                    raise RecordNotFound("Fatura não encontrada.")
                invoice = dict(invoice_row)
                if invoice["status"] == "paid":
                    raise RepositoryValidationError("Esta fatura já foi paga.")
                if invoice["closing_date"] > today:
                    raise RepositoryValidationError(
                        "A fatura ainda não fechou e não pode ser paga."
                    )
                if payment_date < invoice["closing_date"]:
                    raise RepositoryValidationError(
                        "A data de pagamento não pode ser anterior ao fechamento."
                    )
                amount_cents = invoice["total_amount_cents"]
                if amount_cents <= 0:
                    raise RepositoryValidationError(
                        "Não é possível pagar uma fatura sem valor."
                    )
                account_row = connection.execute(
                    text(
                        """
                        SELECT * FROM accounts
                        WHERE id = :account_id AND user_id = :user_id AND active = 1
                        """
                    ),
                    {"account_id": account_id, "user_id": owner_id},
                ).mappings().first()
                if account_row is None:
                    raise RepositoryValidationError(
                        "Selecione uma conta ativa do usuário."
                    )
                account = dict(account_row)
                if (
                    account["opening_balance_date"]
                    and payment_date < account["opening_balance_date"]
                ):
                    raise RepositoryValidationError(
                        "A data de pagamento não pode ser anterior ao saldo inicial da conta."
                    )

                installment_rows = connection.execute(
                    text(
                        """
                        SELECT pi.*, e.id AS expense_id, e.status AS expense_status,
                               e.account_id AS expense_account_id, e.paid_date
                        FROM purchase_installments pi
                        JOIN purchases p
                          ON p.id = pi.purchase_id AND p.user_id = pi.user_id
                         AND p.card_id = pi.card_id
                         AND p.deleted_at IS NULL AND p.cancelled_at IS NULL
                        LEFT JOIN expenses e
                          ON e.purchase_installment_id = pi.id
                         AND e.user_id = pi.user_id AND e.origin = 'card'
                         AND e.deleted_at IS NULL
                        WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                          AND pi.invoice_id = :invoice_id
                          AND pi.status IN ('billable', 'billed')
                          AND pi.deleted_at IS NULL
                        ORDER BY pi.id
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "card_id": card_id,
                        "invoice_id": invoice_id,
                    },
                ).mappings().all()
                if not installment_rows or sum(
                    row["amount_cents"] for row in installment_rows
                ) != amount_cents:
                    raise RepositoryValidationError(
                        "O valor da fatura não corresponde às parcelas pendentes."
                    )
                if any(
                    row["expense_id"] is None
                    or row["expense_status"] not in {"pending", "overdue"}
                    or row["expense_account_id"] is not None
                    for row in installment_rows
                ):
                    raise RepositoryValidationError(
                        "As despesas vinculadas à fatura estão inconsistentes."
                    )

                payment_result = connection.execute(
                    text(
                        """
                        INSERT INTO invoice_payments (
                            user_id, invoice_id, account_id,
                            amount_cents, payment_date
                        ) VALUES (
                            :user_id, :invoice_id, :account_id,
                            :amount_cents, :payment_date
                        )
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "invoice_id": invoice_id,
                        "account_id": account_id,
                        "amount_cents": amount_cents,
                        "payment_date": payment_date,
                    },
                )
                payment_id = payment_result.lastrowid
                payment = self.financial._get_in_connection(
                    connection, "invoice_payments", owner_id, payment_id
                )
                self.financial._audit(
                    connection,
                    owner_id,
                    "invoice_payments",
                    payment_id,
                    "create",
                    None,
                    self.financial._snapshot(payment),
                )

                for installment_row in installment_rows:
                    installment = self.financial._get_in_connection(
                        connection,
                        "purchase_installments",
                        owner_id,
                        installment_row["id"],
                    )
                    connection.execute(
                        text(
                            """
                            UPDATE purchase_installments
                            SET status = 'paid', paid_at = :paid_at,
                                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                            WHERE id = :installment_id AND user_id = :user_id
                              AND status IN ('billable', 'billed')
                              AND deleted_at IS NULL
                            """
                        ),
                        {
                            "paid_at": f"{payment_date}T00:00:00Z",
                            "installment_id": installment["id"],
                            "user_id": owner_id,
                        },
                    )
                    updated_installment = self.financial._get_in_connection(
                        connection,
                        "purchase_installments",
                        owner_id,
                        installment["id"],
                    )
                    self.financial._audit(
                        connection,
                        owner_id,
                        "purchase_installments",
                        installment["id"],
                        "update",
                        self.financial._snapshot(installment),
                        self.financial._snapshot(updated_installment),
                    )
                    expense = self.financial._get_in_connection(
                        connection,
                        "expenses",
                        owner_id,
                        installment_row["expense_id"],
                    )
                    connection.execute(
                        text(
                            """
                            UPDATE expenses
                            SET status = 'paid', paid_date = :payment_date,
                                account_id = :account_id,
                                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                            WHERE id = :expense_id AND user_id = :user_id
                              AND origin = 'card' AND status IN ('pending', 'overdue')
                              AND deleted_at IS NULL
                            """
                        ),
                        {
                            "payment_date": payment_date,
                            "account_id": account_id,
                            "expense_id": expense["id"],
                            "user_id": owner_id,
                        },
                    )
                    updated_expense = self.financial._get_in_connection(
                        connection, "expenses", owner_id, expense["id"]
                    )
                    self.financial._audit(
                        connection,
                        owner_id,
                        "expenses",
                        expense["id"],
                        "update",
                        self.financial._snapshot(expense),
                        self.financial._snapshot(updated_expense),
                    )

                connection.execute(
                    text(
                        """
                        UPDATE invoices
                        SET status = 'paid',
                            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                        WHERE id = :invoice_id AND user_id = :user_id
                          AND card_id = :card_id AND status != 'paid'
                        """
                    ),
                    {
                        "invoice_id": invoice_id,
                        "user_id": owner_id,
                        "card_id": card_id,
                    },
                )
                updated_invoice = self.financial._get_in_connection(
                    connection, "invoices", owner_id, invoice_id
                )
                self.financial._audit(
                    connection,
                    owner_id,
                    "invoices",
                    invoice_id,
                    "update",
                    self.financial._snapshot(invoice),
                    self.financial._snapshot(updated_invoice),
                )
                return self._invoice_detail(
                    connection, owner_id, card_id, invoice_id, today
                )
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A fatura já foi paga ou não pode ser quitada devido a uma regra de integridade."
            ) from error

    def create_purchase(
        self,
        user_id,
        card_id,
        values,
        schedule_builder,
        *,
        over_limit_confirmed=False,
    ):
        owner_id = self.financial._owner_id(user_id)
        try:
            with db.engine.begin() as connection:
                card = self.get_card(owner_id, card_id, connection)
                if not card["active"]:
                    raise RepositoryValidationError(
                        "Reative o cartão antes de registrar novas compras."
                    )
                used_amount_cents = connection.execute(
                    text(
                        """
                        SELECT COALESCE(SUM(pi.amount_cents), 0)
                        FROM purchase_installments pi
                        JOIN purchases p
                          ON p.id = pi.purchase_id AND p.user_id = pi.user_id
                        WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                          AND pi.status IN ('billable', 'billed')
                          AND pi.deleted_at IS NULL
                          AND p.deleted_at IS NULL AND p.cancelled_at IS NULL
                        """
                    ),
                    {"user_id": owner_id, "card_id": card_id},
                ).scalar_one()
                if (
                    used_amount_cents + values["total_amount_cents"]
                    > card["credit_limit_cents"]
                ):
                    if card["over_limit_policy"] == "reject":
                        raise RepositoryValidationError(
                            "A compra excede o limite disponível e foi bloqueada pela política do cartão."
                        )
                    if not over_limit_confirmed:
                        raise RepositoryValidationError(
                            "A compra excede o limite disponível; confirme antes de prosseguir."
                        )
                self._validate_purchase_references(
                    connection,
                    owner_id,
                    values["category_id"],
                    values.get("subcategory_id"),
                )
                payment_method_id = self._card_payment_method(
                    connection, owner_id
                )
                plan = schedule_builder(card, values)
                result = connection.execute(
                    text(
                        """
                        INSERT INTO purchases (
                            user_id, card_id, description, purchase_date,
                            total_amount_cents, installment_count, category_id,
                            subcategory_id, notes
                        ) VALUES (
                            :user_id, :card_id, :description, :purchase_date,
                            :total_amount_cents, :installment_count, :category_id,
                            :subcategory_id, :notes
                        )
                        """
                    ),
                    {
                        **values,
                        "user_id": owner_id,
                        "card_id": card_id,
                        "subcategory_id": values.get("subcategory_id"),
                        "notes": values.get("notes"),
                    },
                )
                purchase_id = result.lastrowid
                purchase = self.financial._get_in_connection(
                    connection, "purchases", owner_id, purchase_id
                )
                self.financial._audit(
                    connection,
                    owner_id,
                    "purchases",
                    purchase_id,
                    "create",
                    None,
                    self.financial._snapshot(purchase),
                )
                for installment in plan:
                    invoice = self._ensure_invoice(
                        connection,
                        owner_id,
                        card,
                        installment,
                        installment["amount_cents"],
                    )
                    self._insert_installment(
                        connection,
                        owner_id,
                        card_id,
                        purchase,
                        invoice,
                        installment,
                        payment_method_id,
                    )
                return self._purchase_response(
                    connection, owner_id, card_id, purchase_id
                )
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A compra não pôde ser registrada devido a uma regra de integridade."
            ) from error

    def update_purchase(
        self, user_id, card_id, purchase_id, values, schedule_builder
    ):
        owner_id = self.financial._owner_id(user_id)
        schedule_fields = {
            "purchase_date",
            "total_amount_cents",
            "installment_count",
        }
        try:
            with db.engine.begin() as connection:
                card = self.get_card(owner_id, card_id, connection)
                purchase = self.financial._get_in_connection(
                    connection, "purchases", owner_id, purchase_id
                )
                if purchase["card_id"] != card_id:
                    raise RecordNotFound("Compra não encontrada.")
                if purchase["cancelled_at"]:
                    raise RepositoryValidationError(
                        "Uma compra cancelada não pode ser editada."
                    )
                has_schedule_changes = bool(schedule_fields.intersection(values))
                unpaid = connection.execute(
                    text(
                        """
                        SELECT * FROM purchase_installments
                        WHERE user_id = :user_id AND card_id = :card_id
                          AND purchase_id = :purchase_id
                          AND status IN ('billable', 'billed')
                          AND deleted_at IS NULL
                        ORDER BY installment_number
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "card_id": card_id,
                        "purchase_id": purchase_id,
                    },
                ).mappings()
                unpaid = [dict(row) for row in unpaid]
                if has_schedule_changes and not unpaid:
                    raise RepositoryValidationError(
                        "Valor, parcelas e data só podem mudar enquanto houver parcelas não pagas."
                    )

                paid_rows = connection.execute(
                    text(
                        """
                        SELECT pi.installment_number, pi.amount_cents,
                               i.competence
                        FROM purchase_installments pi
                        JOIN invoices i
                          ON i.id = pi.invoice_id AND i.user_id = pi.user_id
                        WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                          AND pi.purchase_id = :purchase_id AND pi.status = 'paid'
                          AND pi.deleted_at IS NULL
                        ORDER BY pi.installment_number
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "card_id": card_id,
                        "purchase_id": purchase_id,
                    },
                ).mappings()
                paid_rows = [dict(row) for row in paid_rows]
                paid_amount = sum(row["amount_cents"] for row in paid_rows)
                new_values = {**purchase, **values}
                if "category_id" in values or "subcategory_id" in values:
                    if (
                        values.get("category_id", purchase["category_id"])
                        != purchase["category_id"]
                        or values.get("subcategory_id", purchase["subcategory_id"])
                        != purchase["subcategory_id"]
                    ):
                        self._validate_purchase_references(
                            connection,
                            owner_id,
                            new_values["category_id"],
                            new_values.get("subcategory_id"),
                        )

                plan = []
                if has_schedule_changes:
                    if new_values["total_amount_cents"] < paid_amount:
                        raise RepositoryValidationError(
                            "O total não pode ser menor que o valor já pago."
                        )
                    paid_numbers = {
                        row["installment_number"] for row in paid_rows
                    }
                    new_count = new_values["installment_count"]
                    if paid_numbers and new_count < max(paid_numbers):
                        raise RepositoryValidationError(
                            "O número de parcelas não pode excluir uma parcela já paga."
                        )
                    installment_numbers = [
                        number
                        for number in range(1, new_count + 1)
                        if number not in paid_numbers
                    ]
                    remaining_amount = (
                        new_values["total_amount_cents"] - paid_amount
                    )
                    if installment_numbers and remaining_amount < len(
                        installment_numbers
                    ):
                        raise RepositoryValidationError(
                            "O valor restante deve permitir ao menos um centavo em cada parcela não paga."
                        )
                    if not installment_numbers and remaining_amount:
                        raise RepositoryValidationError(
                            "Reduza o total ao valor já pago ou mantenha parcelas não pagas."
                        )
                    if installment_numbers:
                        plan = schedule_builder(
                            card,
                            {
                                "purchase_date": new_values["purchase_date"],
                                "total_amount_cents": remaining_amount,
                                "installment_count": new_count,
                                "installment_numbers": installment_numbers,
                            },
                            [row["competence"] for row in paid_rows],
                        )

                changed = {
                    field: new_values[field]
                    for field in values
                    if purchase[field] != new_values[field]
                }
                if not changed:
                    return self._purchase_response(
                        connection, owner_id, card_id, purchase_id
                    )
                payment_method_id = None
                if has_schedule_changes:
                    payment_method_id = self._card_payment_method(
                        connection, owner_id
                    )
                    self._remove_unpaid_installments(
                        connection, owner_id, card_id, purchase_id, unpaid
                    )

                assignments = ", ".join(
                    f"{field} = :{field}" for field in changed
                )
                before_snapshot = self.financial._snapshot(purchase)
                connection.execute(
                    text(
                        f"UPDATE purchases SET {assignments}, "
                        "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
                        "WHERE id = :purchase_id AND user_id = :user_id "
                        "AND card_id = :card_id AND deleted_at IS NULL"
                    ),
                    {
                        **changed,
                        "purchase_id": purchase_id,
                        "user_id": owner_id,
                        "card_id": card_id,
                    },
                )
                updated_purchase = self.financial._get_in_connection(
                    connection, "purchases", owner_id, purchase_id
                )
                self.financial._audit(
                    connection,
                    owner_id,
                    "purchases",
                    purchase_id,
                    "update",
                    before_snapshot,
                    self.financial._snapshot(updated_purchase),
                )

                if has_schedule_changes:
                    for installment in plan:
                        invoice = self._ensure_invoice(
                            connection,
                            owner_id,
                            card,
                            installment,
                            installment["amount_cents"],
                        )
                        self._insert_installment(
                            connection,
                            owner_id,
                            card_id,
                            updated_purchase,
                            invoice,
                            installment,
                            payment_method_id,
                        )
                else:
                    expense_fields = {
                        field: changed[field]
                        for field in ("description", "category_id", "subcategory_id", "notes")
                        if field in changed
                    }
                    if expense_fields:
                        self._update_unpaid_expense_metadata(
                            connection,
                            owner_id,
                            purchase_id,
                            expense_fields,
                        )
                return self._purchase_response(
                    connection, owner_id, card_id, purchase_id
                )
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A compra não pôde ser atualizada devido a uma regra de integridade."
            ) from error

    def cancel_purchase(self, user_id, card_id, purchase_id):
        owner_id = self.financial._owner_id(user_id)
        with db.engine.begin() as connection:
            purchase = self.financial._get_in_connection(
                connection, "purchases", owner_id, purchase_id
            )
            if purchase["card_id"] != card_id:
                raise RecordNotFound("Compra não encontrada.")
            if purchase["cancelled_at"]:
                return self._purchase_response(
                    connection, owner_id, card_id, purchase_id
                )
            unpaid = connection.execute(
                text(
                    """
                    SELECT * FROM purchase_installments
                    WHERE user_id = :user_id AND card_id = :card_id
                      AND purchase_id = :purchase_id
                      AND status IN ('billable', 'billed')
                      AND deleted_at IS NULL
                    ORDER BY installment_number
                    """
                ),
                {
                    "user_id": owner_id,
                    "card_id": card_id,
                    "purchase_id": purchase_id,
                },
            ).mappings()
            self._remove_unpaid_installments(
                connection,
                owner_id,
                card_id,
                purchase_id,
                [dict(row) for row in unpaid],
            )
            connection.execute(
                text(
                    """
                    UPDATE purchases
                    SET cancelled_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = :purchase_id AND user_id = :user_id
                      AND card_id = :card_id AND cancelled_at IS NULL
                    """
                ),
                {
                    "purchase_id": purchase_id,
                    "user_id": owner_id,
                    "card_id": card_id,
                },
            )
            cancelled = self.financial._get_in_connection(
                connection, "purchases", owner_id, purchase_id
            )
            self.financial._audit(
                connection,
                owner_id,
                "purchases",
                purchase_id,
                "update",
                self.financial._snapshot(purchase),
                self.financial._snapshot(cancelled),
            )
            return self._purchase_response(
                connection, owner_id, card_id, purchase_id
            )

    def _validate_purchase_references(
        self, connection, user_id, category_id, subcategory_id
    ):
        category = connection.execute(
            text(
                """
                SELECT id FROM categories
                WHERE id = :category_id AND user_id = :user_id
                  AND nature = 'expense' AND active = 1
                """
            ),
            {"category_id": category_id, "user_id": user_id},
        ).first()
        if category is None:
            raise RepositoryValidationError(
                "Selecione uma categoria de despesa ativa."
            )
        if subcategory_id is not None:
            subcategory = connection.execute(
                text(
                    """
                    SELECT id FROM subcategories
                    WHERE id = :subcategory_id AND category_id = :category_id
                      AND user_id = :user_id AND active = 1
                    """
                ),
                {
                    "subcategory_id": subcategory_id,
                    "category_id": category_id,
                    "user_id": user_id,
                },
            ).first()
            if subcategory is None:
                raise RepositoryValidationError(
                    "A subcategoria deve pertencer à categoria selecionada e estar ativa."
                )

    @staticmethod
    def _card_payment_method(connection, user_id):
        payment_method_id = connection.execute(
            text(
                """
                SELECT id FROM payment_methods
                WHERE user_id = :user_id AND active = 1 AND is_credit_card = 1
                ORDER BY id LIMIT 1
                """
            ),
            {"user_id": user_id},
        ).scalar_one_or_none()
        if payment_method_id is None:
            raise RepositoryValidationError(
                "Ative a forma de pagamento Cartão de crédito antes de registrar compras."
            )
        return payment_method_id

    def _ensure_invoice(
        self, connection, user_id, card, installment, amount_cents
    ):
        invoice_row = connection.execute(
            text(
                """
                SELECT * FROM invoices
                WHERE user_id = :user_id AND card_id = :card_id
                  AND competence = :competence
                """
            ),
            {
                "user_id": user_id,
                "card_id": card["id"],
                "competence": installment["competence"],
            },
        ).mappings().first()
        if invoice_row is None:
            result = connection.execute(
                text(
                    """
                    INSERT INTO invoices (
                        user_id, card_id, competence, closing_date, due_date,
                        total_amount_cents, status
                    ) VALUES (
                        :user_id, :card_id, :competence, :closing_date,
                        :due_date, :amount_cents, 'open'
                    )
                    """
                ),
                {
                    "user_id": user_id,
                    "card_id": card["id"],
                    "competence": installment["competence"],
                    "closing_date": installment["closing_date"],
                    "due_date": installment["due_date"],
                    "amount_cents": amount_cents,
                },
            )
            invoice_id = result.lastrowid
            invoice = self.financial._get_in_connection(
                connection, "invoices", user_id, invoice_id
            )
            self.financial._audit(
                connection,
                user_id,
                "invoices",
                invoice_id,
                "create",
                None,
                self.financial._snapshot(invoice),
            )
            return invoice

        before = dict(invoice_row)
        if before["status"] == "paid":
            raise RepositoryValidationError(
                f"A fatura {before['competence']} já está paga e não pode receber novas parcelas."
            )
        if before["deleted_at"]:
            closing_date = (
                installment["closing_date"]
                if before["status"] == "open"
                else before["closing_date"]
            )
            due_date = (
                installment["due_date"]
                if before["status"] == "open"
                else before["due_date"]
            )
            connection.execute(
                text(
                    """
                    UPDATE invoices
                    SET deleted_at = NULL, closing_date = :closing_date,
                        due_date = :due_date,
                        total_amount_cents = total_amount_cents + :amount_cents,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = :invoice_id AND user_id = :user_id
                    """
                ),
                {
                    "closing_date": closing_date,
                    "due_date": due_date,
                    "amount_cents": amount_cents,
                    "invoice_id": before["id"],
                    "user_id": user_id,
                },
            )
        else:
            connection.execute(
                text(
                    """
                    UPDATE invoices
                    SET total_amount_cents = total_amount_cents + :amount_cents,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = :invoice_id AND user_id = :user_id
                    """
                ),
                {
                    "amount_cents": amount_cents,
                    "invoice_id": before["id"],
                    "user_id": user_id,
                },
            )
        invoice = self.financial._get_in_connection(
            connection,
            "invoices",
            user_id,
            before["id"],
            include_deleted=True,
        )
        self.financial._audit(
            connection,
            user_id,
            "invoices",
            before["id"],
            "update",
            self.financial._snapshot(before),
            self.financial._snapshot(invoice),
        )
        return invoice

    def _insert_installment(
        self,
        connection,
        user_id,
        card_id,
        purchase,
        invoice,
        installment,
        payment_method_id,
    ):
        result = connection.execute(
            text(
                """
                INSERT INTO purchase_installments (
                    user_id, card_id, purchase_id, invoice_id,
                    installment_number, due_date, amount_cents, status
                ) VALUES (
                    :user_id, :card_id, :purchase_id, :invoice_id,
                    :installment_number, :due_date, :amount_cents, 'billable'
                )
                """
            ),
            {
                "user_id": user_id,
                "card_id": card_id,
                "purchase_id": purchase["id"],
                "invoice_id": invoice["id"],
                "installment_number": installment["installment_number"],
                "due_date": invoice["due_date"],
                "amount_cents": installment["amount_cents"],
            },
        )
        installment_id = result.lastrowid
        installment_row = self.financial._get_in_connection(
            connection, "purchase_installments", user_id, installment_id
        )
        self.financial._audit(
            connection,
            user_id,
            "purchase_installments",
            installment_id,
            "create",
            None,
            self.financial._snapshot(installment_row),
        )
        result = connection.execute(
            text(
                """
                INSERT INTO expenses (
                    user_id, description, amount_cents, transaction_date,
                    due_date, competence, category_id, subcategory_id,
                    expense_type, payment_method_id, account_id, status, origin,
                    purchase_installment_id, notes
                ) VALUES (
                    :user_id, :description, :amount_cents, :transaction_date,
                    :due_date, :competence, :category_id, :subcategory_id,
                    'variable', :payment_method_id, NULL, 'pending', 'card',
                    :installment_id, :notes
                )
                """
            ),
            {
                "user_id": user_id,
                "description": purchase["description"],
                "amount_cents": installment["amount_cents"],
                "transaction_date": purchase["purchase_date"],
                "due_date": invoice["due_date"],
                "competence": invoice["competence"],
                "category_id": purchase["category_id"],
                "subcategory_id": purchase["subcategory_id"],
                "payment_method_id": payment_method_id,
                "installment_id": installment_id,
                "notes": purchase["notes"],
            },
        )
        expense_id = result.lastrowid
        expense = self.financial._get_in_connection(
            connection, "expenses", user_id, expense_id
        )
        self.financial._audit(
            connection,
            user_id,
            "expenses",
            expense_id,
            "create",
            None,
            self.financial._snapshot(expense),
        )

    def _remove_unpaid_installments(
        self, connection, user_id, card_id, purchase_id, installments
    ):
        for installment in installments:
            invoice = self.financial._get_in_connection(
                connection,
                "invoices",
                user_id,
                installment["invoice_id"],
                include_deleted=True,
            )
            if invoice["status"] == "paid":
                raise RepositoryValidationError(
                    "Parcelas vinculadas a uma fatura paga não podem ser alteradas."
                )
            expenses = connection.execute(
                text(
                    """
                    SELECT * FROM expenses
                    WHERE user_id = :user_id
                      AND purchase_installment_id = :installment_id
                      AND origin = 'card' AND deleted_at IS NULL
                    """
                ),
                {"user_id": user_id, "installment_id": installment["id"]},
            ).mappings()
            for expense_row in expenses:
                expense = dict(expense_row)
                connection.execute(
                    text(
                        "DELETE FROM expenses WHERE id = :expense_id "
                        "AND user_id = :user_id AND purchase_installment_id = :installment_id"
                    ),
                    {
                        "expense_id": expense["id"],
                        "user_id": user_id,
                        "installment_id": installment["id"],
                    },
                )
                self.financial._audit(
                    connection,
                    user_id,
                    "expenses",
                    expense["id"],
                    "delete",
                    self.financial._snapshot(expense),
                    None,
                )
            connection.execute(
                text(
                    """
                    DELETE FROM purchase_installments
                    WHERE id = :installment_id AND user_id = :user_id
                      AND card_id = :card_id AND purchase_id = :purchase_id
                      AND status IN ('billable', 'billed')
                    """
                ),
                {
                    "installment_id": installment["id"],
                    "user_id": user_id,
                    "card_id": card_id,
                    "purchase_id": purchase_id,
                },
            )
            self.financial._audit(
                connection,
                user_id,
                "purchase_installments",
                installment["id"],
                "delete",
                self.financial._snapshot(installment),
                None,
            )
            self._decrease_invoice_total(
                connection, user_id, invoice, installment["amount_cents"]
            )

    def _decrease_invoice_total(self, connection, user_id, invoice, amount_cents):
        remaining = invoice["total_amount_cents"] - amount_cents
        if remaining < 0:
            raise RepositoryValidationError(
                "O total da fatura está inconsistente com as parcelas registradas."
            )
        active_installment = connection.execute(
            text(
                """
                SELECT 1 FROM purchase_installments
                WHERE user_id = :user_id AND invoice_id = :invoice_id
                  AND deleted_at IS NULL LIMIT 1
                """
            ),
            {"user_id": user_id, "invoice_id": invoice["id"]},
        ).first()
        active_payment = connection.execute(
            text(
                """
                SELECT 1 FROM invoice_payments
                WHERE user_id = :user_id AND invoice_id = :invoice_id
                  AND reversed_at IS NULL LIMIT 1
                """
            ),
            {"user_id": user_id, "invoice_id": invoice["id"]},
        ).first()
        deleted_at = (
            "strftime('%Y-%m-%dT%H:%M:%fZ', 'now')"
            if remaining == 0 and active_installment is None and active_payment is None
            else "deleted_at"
        )
        connection.execute(
            text(
                f"""
                UPDATE invoices
                SET total_amount_cents = :remaining,
                    deleted_at = {deleted_at},
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = :invoice_id AND user_id = :user_id
                """
            ),
            {
                "remaining": remaining,
                "invoice_id": invoice["id"],
                "user_id": user_id,
            },
        )
        updated = self.financial._get_in_connection(
            connection,
            "invoices",
            user_id,
            invoice["id"],
            include_deleted=True,
        )
        self.financial._audit(
            connection,
            user_id,
            "invoices",
            invoice["id"],
            "update",
            self.financial._snapshot(invoice),
            self.financial._snapshot(updated),
        )

    def _update_unpaid_expense_metadata(
        self, connection, user_id, purchase_id, fields
    ):
        assignments = ", ".join(f"{field} = :{field}" for field in fields)
        rows = connection.execute(
            text(
                """
                SELECT e.* FROM expenses e
                JOIN purchase_installments pi
                  ON pi.id = e.purchase_installment_id AND pi.user_id = e.user_id
                WHERE e.user_id = :user_id AND pi.purchase_id = :purchase_id
                  AND pi.status IN ('billable', 'billed')
                  AND pi.deleted_at IS NULL AND e.origin = 'card'
                  AND e.deleted_at IS NULL
                """
            ),
            {"user_id": user_id, "purchase_id": purchase_id},
        ).mappings()
        for row in rows:
            before = dict(row)
            connection.execute(
                text(
                    f"UPDATE expenses SET {assignments}, "
                    "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
                    "WHERE id = :expense_id AND user_id = :user_id"
                ),
                {
                    **fields,
                    "expense_id": before["id"],
                    "user_id": user_id,
                },
            )
            after = self.financial._get_in_connection(
                connection, "expenses", user_id, before["id"]
            )
            self.financial._audit(
                connection,
                user_id,
                "expenses",
                before["id"],
                "update",
                self.financial._snapshot(before),
                self.financial._snapshot(after),
            )

    def _purchase_response(self, connection, user_id, card_id, purchase_id):
        purchase = self.financial._get_in_connection(
            connection, "purchases", user_id, purchase_id
        )
        if purchase["card_id"] != card_id:
            raise RecordNotFound("Compra não encontrada.")
        installments = connection.execute(
            text(
                """
                SELECT pi.*, i.competence, i.status AS invoice_status
                FROM purchase_installments pi
                JOIN invoices i
                  ON i.id = pi.invoice_id AND i.user_id = pi.user_id
                WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                  AND pi.purchase_id = :purchase_id AND pi.deleted_at IS NULL
                ORDER BY pi.installment_number
                """
            ),
            {
                "user_id": user_id,
                "card_id": card_id,
                "purchase_id": purchase_id,
            },
        ).mappings()
        return {
            "purchase": purchase,
            "installments": [dict(row) for row in installments],
        }

    def get_panel_data(self, user_id, card_id, today, competence=None):
        owner_id = self.financial._owner_id(user_id)
        with db.engine.connect() as connection:
            card = self.get_card(owner_id, card_id, connection)
            params = {
                "user_id": owner_id,
                "card_id": card_id,
                "today": today,
                "competence": competence,
            }
            used = connection.execute(
                text(
                    """
                    SELECT COALESCE(SUM(pi.amount_cents), 0)
                    FROM purchase_installments AS pi
                    JOIN purchases AS p
                      ON p.id = pi.purchase_id AND p.user_id = pi.user_id
                    WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                      AND pi.status IN ('billable', 'billed')
                      AND pi.deleted_at IS NULL
                      AND p.deleted_at IS NULL AND p.cancelled_at IS NULL
                    """
                ),
                params,
            ).scalar_one()
            stages = connection.execute(
                text(
                    """
                    SELECT
                      COALESCE((
                        SELECT SUM(p.total_amount_cents)
                        FROM purchases p
                        WHERE p.user_id = :user_id AND p.card_id = :card_id
                          AND p.deleted_at IS NULL AND p.cancelled_at IS NULL
                          AND (:competence IS NULL OR
                               substr(p.purchase_date, 1, 7) = :competence)
                      ), 0) AS launched_amount_cents,
                      COALESCE(SUM(CASE
                        WHEN i.closing_date <= :today THEN pi.amount_cents
                        ELSE 0 END), 0) AS billed_amount_cents,
                      COALESCE(SUM(CASE
                        WHEN i.closing_date <= :today
                         AND pi.status != 'paid' AND i.status != 'paid'
                        THEN pi.amount_cents ELSE 0 END), 0)
                          AS pending_amount_cents,
                      COALESCE(SUM(CASE
                        WHEN i.closing_date > :today
                         AND pi.status != 'paid' AND i.status != 'paid'
                        THEN pi.amount_cents ELSE 0 END), 0)
                          AS to_charge_amount_cents
                    FROM purchase_installments pi
                    JOIN purchases p
                      ON p.id = pi.purchase_id AND p.user_id = pi.user_id
                    JOIN invoices i
                      ON i.id = pi.invoice_id AND i.user_id = pi.user_id
                    WHERE pi.user_id = :user_id AND pi.card_id = :card_id
                      AND pi.status != 'cancelled' AND pi.deleted_at IS NULL
                      AND p.deleted_at IS NULL AND p.cancelled_at IS NULL
                      AND i.deleted_at IS NULL
                      AND (:competence IS NULL OR i.competence = :competence)
                    """
                ),
                params,
            ).mappings().one()
            purchases = connection.execute(
                text(
                    """
                    SELECT id, description, purchase_date, total_amount_cents,
                           installment_count
                    FROM purchases
                    WHERE user_id = :user_id AND card_id = :card_id
                      AND installment_count > 1
                      AND deleted_at IS NULL AND cancelled_at IS NULL
                    ORDER BY purchase_date DESC, id DESC
                    """
                ),
                params,
            ).mappings()
            invoices = connection.execute(
                text(
                    """
                    SELECT id, competence, closing_date, due_date,
                           total_amount_cents, status
                    FROM invoices
                    WHERE user_id = :user_id AND card_id = :card_id
                      AND status != 'paid' AND deleted_at IS NULL
                    ORDER BY closing_date, due_date, id
                    """
                ),
                params,
            ).mappings()
            return {
                "card": card,
                "used_amount_cents": int(used),
                **{key: int(value) for key, value in stages.items()},
                "purchases": [dict(row) for row in purchases],
                "invoices": [dict(row) for row in invoices],
            }
