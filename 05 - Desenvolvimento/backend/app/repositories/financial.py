import json
import re
from datetime import date, datetime, timezone

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import db


class RepositoryError(Exception):
    status_code = 400

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class RepositoryValidationError(RepositoryError):
    status_code = 400


class RecordNotFound(RepositoryError):
    status_code = 404


_ENTITY_FIELDS = {
    "users": {
        "name", "email", "password_hash", "timezone", "terms_accepted_at",
        "terms_version", "status",
    },
    "accounts": {
        "name", "kind", "institution", "opening_balance_cents",
        "opening_balance_date",
    },
    "categories": {"name", "nature"},
    "subcategories": {"category_id", "name"},
    "income_origins": {"name"},
    "payment_methods": {"name", "is_credit_card"},
    "investment_types": {"name"},
    "institutions": {"name"},
    "recurrences": {
        "frequency", "start_date", "end_date", "next_generation_date",
    },
    "incomes": {
        "description", "amount_cents", "expected_date", "received_date",
        "competence", "category_id", "origin_id", "account_id", "status",
        "recurrence_id", "notes",
    },
    "cards": {
        "name", "institution", "credit_limit_cents", "closing_day", "due_day",
        "closing_day_policy", "over_limit_policy",
    },
    "purchases": {
        "card_id", "description", "purchase_date", "total_amount_cents",
        "installment_count", "category_id", "subcategory_id", "notes",
    },
    "invoices": {
        "card_id", "competence", "closing_date", "due_date",
        "total_amount_cents", "status",
    },
    "purchase_installments": {
        "card_id", "purchase_id", "invoice_id", "installment_number",
        "due_date", "amount_cents", "status", "paid_at",
    },
    "expenses": {
        "description", "amount_cents", "transaction_date", "due_date",
        "paid_date", "competence", "category_id", "subcategory_id",
        "expense_type", "payment_method_id", "account_id", "status", "origin",
        "purchase_installment_id", "debt_installment_id", "recurrence_id",
        "notes",
    },
    "debts": {
        "name", "creditor", "original_amount_cents",
        "installment_amount_cents", "installment_count",
        "opening_paid_installment_count", "due_day", "status",
    },
    "debt_installments": {
        "debt_id", "installment_number", "due_date", "amount_cents",
        "paid_date", "account_id", "status",
    },
    "invoice_payments": {
        "invoice_id", "account_id", "amount_cents", "payment_date",
    },
    "investments": {
        "type_id", "institution_id", "description",
        "opening_balance_cents",
    },
    "investment_movements": {
        "investment_id", "movement_type", "movement_date", "amount_cents",
        "account_id", "notes",
    },
}

_DELETION_FIELDS = {
    entity: "deleted_at"
    for entity in (
        "incomes", "purchases", "invoices", "purchase_installments",
        "expenses", "debts", "debt_installments", "investment_movements",
    )
}
_DELETION_FIELDS["invoice_payments"] = "reversed_at"
_DEACTIVATION_FIELDS = {
    "users": ("status", "deactivated", "active"),
    "accounts": ("active", 0, 1),
    "categories": ("active", 0, 1),
    "subcategories": ("active", 0, 1),
    "income_origins": ("active", 0, 1),
    "payment_methods": ("active", 0, 1),
    "investment_types": ("active", 0, 1),
    "institutions": ("active", 0, 1),
    "recurrences": ("active", 0, 1),
    "cards": ("active", 0, 1),
    "investments": ("active", 0, 1),
}
_DATE_FIELDS = {
    "opening_balance_date", "start_date", "end_date", "next_generation_date",
    "expected_date", "received_date", "purchase_date", "closing_date",
    "due_date", "paid_date", "transaction_date", "payment_date",
    "movement_date",
}
_DATETIME_FIELDS = {"terms_accepted_at", "paid_at"}
_INTEGER_FIELDS = {
    "opening_balance_cents", "category_id", "account_id", "recurrence_id",
    "origin_id", "payment_method_id", "type_id", "institution_id",
    "credit_limit_cents", "closing_day", "due_day", "card_id", "purchase_id",
    "invoice_id", "total_amount_cents", "installment_count",
    "installment_number", "amount_cents", "subcategory_id",
    "purchase_installment_id", "debt_installment_id", "debt_id",
    "original_amount_cents", "installment_amount_cents", "investment_id",
    "opening_paid_installment_count", "is_credit_card",
}
_BOOLEAN_FIELDS = {"is_credit_card"}
_CENT_FIELDS = {
    field
    for fields in _ENTITY_FIELDS.values()
    for field in fields
    if field.endswith("_cents")
}
_NONNEGATIVE_CENT_FIELDS = {"opening_balance_cents"}
_ENTITY_NAME = re.compile(r"^[a-z_]+$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def _validate_payload(entity, values, allow_empty=False):
    if not isinstance(values, dict):
        raise RepositoryValidationError("Os dados devem ser enviados como objeto.")
    if not values and not allow_empty:
        raise RepositoryValidationError("Informe ao menos um campo para alteração.")
    unknown = set(values) - _ENTITY_FIELDS[entity]
    if unknown:
        raise RepositoryValidationError(
            "Campo(s) não permitido(s): " + ", ".join(sorted(unknown))
        )

    clean = dict(values)
    if entity == "users":
        email = clean.get("email")
        if email is not None:
            if not isinstance(email, str) or not _EMAIL.fullmatch(email.strip()):
                raise RepositoryValidationError("Informe um e-mail válido.")
            clean["email"] = email.strip()
            clean["email_normalized"] = email.strip().casefold()
        if "status" in clean and clean["status"] not in {"active", "deactivated"}:
            raise RepositoryValidationError("Situação de usuário inválida.")

    for field, value in clean.items():
        if field in _CENT_FIELDS and value is not None:
            if isinstance(value, bool) or not isinstance(value, int):
                raise RepositoryValidationError(
                    f"{field} deve ser um valor inteiro em centavos."
                )
            minimum = 0 if field in _NONNEGATIVE_CENT_FIELDS else 1
            if value < minimum:
                raise RepositoryValidationError(
                    f"{field} deve ser maior que zero em centavos."
                    if minimum
                    else f"{field} não pode ser negativo."
                )
        if field in _INTEGER_FIELDS and value is not None:
            if field in _BOOLEAN_FIELDS and isinstance(value, bool):
                clean[field] = int(value)
                continue
            if isinstance(value, bool) or not isinstance(value, int):
                raise RepositoryValidationError(f"{field} deve ser um número inteiro.")
        if field in _DATE_FIELDS and value is not None:
            if not isinstance(value, str):
                raise RepositoryValidationError(f"{field} deve usar formato ISO.")
            try:
                parsed_date = date.fromisoformat(value)
            except ValueError as error:
                raise RepositoryValidationError(
                    f"{field} deve usar uma data ISO válida (AAAA-MM-DD)."
                ) from error
            if parsed_date.isoformat() != value:
                raise RepositoryValidationError(
                    f"{field} deve usar uma data ISO válida (AAAA-MM-DD)."
                )
        if field in _DATETIME_FIELDS and value is not None:
            if not isinstance(value, str):
                raise RepositoryValidationError(f"{field} deve usar formato ISO.")
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as error:
                raise RepositoryValidationError(
                    f"{field} deve usar uma data e hora ISO válida."
                ) from error
        if field == "competence" and value is not None:
            if not isinstance(value, str) or not re.fullmatch(
                r"[0-9]{4}-(0[1-9]|1[0-2])", value
            ):
                raise RepositoryValidationError(
                    "competence deve usar o formato AAAA-MM."
                )
    return clean


class FinancialRepository:
    """Repositório SQLite com isolamento por proprietário e exclusão lógica."""

    def _entity(self, entity):
        if not isinstance(entity, str) or not _ENTITY_NAME.fullmatch(entity):
            raise RepositoryValidationError("Entidade inválida.")
        if entity not in _ENTITY_FIELDS:
            raise RepositoryValidationError("Entidade não suportada.")
        return entity

    @staticmethod
    def _owner_id(user_id):
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id < 1:
            raise RepositoryValidationError("Informe um identificador de usuário válido.")
        return user_id

    @staticmethod
    def _snapshot(row):
        values = dict(row)
        values.pop("password_hash", None)
        return json.dumps(values, ensure_ascii=False, sort_keys=True, default=str)

    @staticmethod
    def _audit(connection, user_id, entity, record_id, action, before, after):
        connection.execute(
            text(
                """
                INSERT INTO audit_events
                    (user_id, entity_type, entity_id, action, before_json, after_json)
                VALUES
                    (:user_id, :entity_type, :entity_id, :action, :before_json, :after_json)
                """
            ),
            {
                "user_id": user_id,
                "entity_type": entity,
                "entity_id": record_id,
                "action": action,
                "before_json": before,
                "after_json": after,
            },
        )

    @staticmethod
    def _matching_debt_expense(
        connection, user_id, description, amount_cents, due_date, category_id
    ):
        category = connection.execute(
            text(
                """
                SELECT name FROM categories
                WHERE id = :category_id AND user_id = :user_id
                  AND nature = 'expense'
                """
            ),
            {"category_id": category_id, "user_id": user_id},
        ).first()
        if category is None:
            return None
        is_debt_category = category.name.casefold() == "dívidas"
        normalized_description = description.casefold()
        matches = connection.execute(
            text(
                """
                SELECT d.id, d.name, d.creditor
                FROM debt_installments di
                JOIN debts d ON d.id = di.debt_id AND d.user_id = di.user_id
                WHERE di.user_id = :user_id
                  AND di.deleted_at IS NULL AND d.deleted_at IS NULL
                  AND di.amount_cents = :amount_cents AND di.due_date = :due_date
                ORDER BY d.id, di.installment_number
                """
            ),
            {
                "user_id": user_id,
                "amount_cents": amount_cents,
                "due_date": due_date,
            },
        ).mappings()
        for debt in matches:
            if (
                is_debt_category
                or debt["name"].casefold() in normalized_description
                or debt["creditor"].casefold() in normalized_description
            ):
                return dict(debt)
        return None

    def _get_in_connection(
        self,
        connection,
        entity,
        user_id,
        record_id,
        include_deleted=False,
        include_inactive=False,
    ):
        ownership = "id = :record_id" if entity == "users" else "id = :record_id AND user_id = :user_id"
        filters = [ownership]
        if entity in _DELETION_FIELDS and not include_deleted:
            filters.append(f"{_DELETION_FIELDS[entity]} IS NULL")
        if entity in _DEACTIVATION_FIELDS and not include_inactive:
            column, _, active_value = _DEACTIVATION_FIELDS[entity]
            filters.append(f"{column} = :active_value")
        else:
            active_value = None

        statement = f"SELECT * FROM {entity} WHERE {' AND '.join(filters)}"
        params = {"record_id": record_id, "user_id": user_id}
        if entity in _DEACTIVATION_FIELDS:
            params["active_value"] = active_value
        row = connection.execute(text(statement), params).mappings().first()
        if row is None:
            raise RecordNotFound("Registro não encontrado para este usuário.")
        return dict(row)

    def create(self, entity, user_id, values):
        entity = self._entity(entity)
        owner_id = None if entity == "users" else self._owner_id(user_id)
        payload = _validate_payload(entity, values)
        if entity == "users" and "email_normalized" not in payload:
            raise RepositoryValidationError("O e-mail do usuário é obrigatório.")

        if entity != "users":
            payload["user_id"] = owner_id
        columns = list(payload)
        if not columns:
            raise RepositoryValidationError("Informe os dados do registro.")
        names = ", ".join(columns)
        parameters = ", ".join(f":{column}" for column in columns)
        statement = text(f"INSERT INTO {entity} ({names}) VALUES ({parameters})")

        try:
            with db.engine.begin() as connection:
                if entity == "expenses" and payload.get("origin") == "manual":
                    match = self._matching_debt_expense(
                        connection,
                        owner_id,
                        payload["description"],
                        payload["amount_cents"],
                        payload["due_date"],
                        payload["category_id"],
                    )
                    if match:
                        raise RepositoryValidationError(
                            f"Já existe uma parcela da dívida “{match['name']}” "
                            "com este valor e vencimento; use a despesa vinculada."
                        )
                result = connection.execute(statement, payload)
                record_id = result.lastrowid
                owner_id = record_id if entity == "users" else owner_id
                created = self._get_in_connection(
                    connection, entity, owner_id, record_id
                )
                self._audit(
                    connection,
                    owner_id,
                    entity,
                    record_id,
                    "create",
                    None,
                    self._snapshot(created),
                )
                return created
        except IntegrityError as error:
            raise RepositoryValidationError(
                "O registro viola uma regra de integridade ou unicidade."
            ) from error

    def get(
        self,
        entity,
        user_id,
        record_id,
        include_deleted=False,
        include_inactive=False,
    ):
        entity = self._entity(entity)
        owner_id = self._owner_id(user_id)
        if isinstance(record_id, bool) or not isinstance(record_id, int) or record_id < 1:
            raise RepositoryValidationError("Informe um identificador de registro válido.")
        if entity == "users" and record_id != owner_id:
            raise RecordNotFound("Registro não encontrado para este usuário.")
        with db.engine.connect() as connection:
            return self._get_in_connection(
                connection,
                entity,
                owner_id,
                record_id,
                include_deleted,
                include_inactive,
            )

    def list(
        self,
        entity,
        user_id,
        *,
        include_deleted=False,
        include_inactive=False,
        limit=100,
        offset=0,
    ):
        entity = self._entity(entity)
        owner_id = self._owner_id(user_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise RepositoryValidationError("limit deve estar entre 1 e 500.")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise RepositoryValidationError("offset não pode ser negativo.")

        filters = []
        params = {"user_id": owner_id, "limit": limit, "offset": offset}
        if entity == "users":
            filters.append("id = :user_id")
        else:
            filters.append("user_id = :user_id")
        if entity in _DELETION_FIELDS and not include_deleted:
            filters.append(f"{_DELETION_FIELDS[entity]} IS NULL")
        if entity in _DEACTIVATION_FIELDS and not include_inactive:
            column, _, active_value = _DEACTIVATION_FIELDS[entity]
            filters.append(f"{column} = :active_value")
            params["active_value"] = active_value

        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    f"SELECT * FROM {entity} WHERE {' AND '.join(filters)} "
                    "ORDER BY id LIMIT :limit OFFSET :offset"
                ),
                params,
            ).mappings()
            return [dict(row) for row in rows]

    def update(self, entity, user_id, record_id, values, *, include_inactive=False):
        entity = self._entity(entity)
        owner_id = self._owner_id(user_id)
        if entity == "users" and record_id != owner_id:
            raise RecordNotFound("Registro não encontrado para este usuário.")
        if isinstance(record_id, bool) or not isinstance(record_id, int) or record_id < 1:
            raise RepositoryValidationError("Informe um identificador de registro válido.")
        payload = _validate_payload(entity, values)
        if "email" in payload:
            payload["email_normalized"] = payload["email"].casefold()
        payload["updated_at"] = _utc_now()
        assignments = ", ".join(f"{column} = :{column}" for column in payload)
        params = {**payload, "record_id": record_id, "user_id": owner_id}

        try:
            with db.engine.begin() as connection:
                before = self._get_in_connection(
                    connection,
                    entity,
                    owner_id,
                    record_id,
                    include_inactive=include_inactive,
                )
                if entity == "expenses" and before["origin"] == "manual":
                    candidate = {**before, **payload}
                    match = self._matching_debt_expense(
                        connection,
                        owner_id,
                        candidate["description"],
                        candidate["amount_cents"],
                        candidate["due_date"],
                        candidate["category_id"],
                    )
                    if match:
                        raise RepositoryValidationError(
                            f"Já existe uma parcela da dívida “{match['name']}” "
                            "com este valor e vencimento; use a despesa vinculada."
                        )
                ownership = "id = :record_id" if entity == "users" else "id = :record_id AND user_id = :user_id"
                filters = [ownership]
                if entity in _DELETION_FIELDS:
                    filters.append(f"{_DELETION_FIELDS[entity]} IS NULL")
                if entity in _DEACTIVATION_FIELDS and not include_inactive:
                    column, _, active_value = _DEACTIVATION_FIELDS[entity]
                    filters.append(f"{column} = :active_value")
                    params["active_value"] = active_value
                connection.execute(
                    text(
                        f"UPDATE {entity} SET {assignments} "
                        f"WHERE {' AND '.join(filters)}"
                    ),
                    params,
                )
                after = self._get_in_connection(
                    connection,
                    entity,
                    owner_id,
                    record_id,
                    include_inactive=True,
                )
                self._audit(
                    connection,
                    owner_id,
                    entity,
                    record_id,
                    "update",
                    self._snapshot(before),
                    self._snapshot(after),
                )
                return after
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A alteração viola uma regra de integridade ou unicidade."
            ) from error

    def soft_delete(self, entity, user_id, record_id):
        entity = self._entity(entity)
        owner_id = self._owner_id(user_id)
        if isinstance(record_id, bool) or not isinstance(record_id, int) or record_id < 1:
            raise RepositoryValidationError("Informe um identificador de registro válido.")
        if entity == "users" and record_id != owner_id:
            raise RecordNotFound("Registro não encontrado para este usuário.")

        with db.engine.begin() as connection:
            before = self._get_in_connection(connection, entity, owner_id, record_id)
            if entity in _DEACTIVATION_FIELDS:
                column, inactive_value, _ = _DEACTIVATION_FIELDS[entity]
                ownership = (
                    "id = :record_id"
                    if entity == "users"
                    else "id = :record_id AND user_id = :user_id"
                )
                statement = (
                    f"UPDATE {entity} SET {column} = :inactive, updated_at = :updated_at "
                    f"WHERE {ownership}"
                )
                action = "deactivate"
            elif entity in _DELETION_FIELDS:
                column = _DELETION_FIELDS[entity]
                statement = (
                    f"UPDATE {entity} SET {column} = :deleted_at, updated_at = :updated_at "
                    "WHERE id = :record_id AND user_id = :user_id"
                )
                action = "soft_delete"
                inactive_value = None
            else:
                raise RepositoryValidationError(
                    "Esta entidade não pode ser excluída logicamente."
                )
            params = {
                "record_id": record_id,
                "user_id": owner_id,
                "updated_at": _utc_now(),
                "inactive": inactive_value,
                "deleted_at": _utc_now(),
            }
            connection.execute(text(statement), params)
            after = self._get_in_connection(
                connection,
                entity,
                owner_id,
                record_id,
                include_deleted=True,
                include_inactive=True,
            )
            self._audit(
                connection,
                owner_id,
                entity,
                record_id,
                action,
                self._snapshot(before),
                self._snapshot(after),
            )
            return after

    def list_incomes(
        self,
        user_id,
        *,
        date_from=None,
        date_to=None,
        advanced_date_from=None,
        advanced_date_to=None,
        category_id=None,
        origin_id=None,
        status=None,
        account_id=None,
        today=None,
        description="",
        min_amount_cents=None,
        max_amount_cents=None,
    ):
        owner_id = self._owner_id(user_id)
        filters = ["i.user_id = :user_id", "i.deleted_at IS NULL"]
        params = {"user_id": owner_id, "today": today}
        for field, value in (
            ("date_from", date_from),
            ("date_to", date_to),
            ("advanced_date_from", advanced_date_from),
            ("advanced_date_to", advanced_date_to),
        ):
            if value is not None:
                try:
                    parsed_date = date.fromisoformat(value)
                except (TypeError, ValueError) as error:
                    raise RepositoryValidationError(
                        f"{field} deve usar uma data ISO válida."
                    ) from error
                if parsed_date.isoformat() != value:
                    raise RepositoryValidationError(
                        f"{field} deve usar uma data ISO válida."
                    )
                filters.append(
                    f"i.expected_date {'>=' if field.endswith('from') else '<='} :{field}"
                )
                params[field] = value
        if date_from and date_to and date_from > date_to:
            raise RepositoryValidationError(
                "A data inicial não pode ser posterior à data final."
            )
        if (
            advanced_date_from
            and advanced_date_to
            and advanced_date_from > advanced_date_to
        ):
            raise RepositoryValidationError(
                "A data inicial avançada não pode ser posterior à data final."
            )
        for field, value in (
            ("category_id", category_id),
            ("origin_id", origin_id),
            ("account_id", account_id),
        ):
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                    raise RepositoryValidationError(f"{field} inválido.")
                filters.append(f"i.{field} = :{field}")
                params[field] = value
        if description:
            filters.append("instr(lower(i.description), lower(:description)) > 0")
            params["description"] = description
        for field, value, operator in (
            ("min_amount_cents", min_amount_cents, ">="),
            ("max_amount_cents", max_amount_cents, "<="),
        ):
            if value is not None:
                filters.append(f"i.amount_cents {operator} :{field}")
                params[field] = value
        status_expression = (
            "CASE WHEN i.status = 'pending' AND i.expected_date < :today "
            "THEN 'overdue' ELSE i.status END"
        )
        if status is not None:
            if status not in {"pending", "received", "overdue"}:
                raise RepositoryValidationError("Situação de receita inválida.")
            filters.append(f"{status_expression} = :status")
            params["status"] = status

        where = " AND ".join(filters)
        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    f"""
                    SELECT i.*, {status_expression} AS display_status,
                           c.name AS category_name, o.name AS origin_name,
                           a.name AS account_name, r.frequency AS recurrence_frequency,
                           r.end_date AS recurrence_end_date
                    FROM incomes i
                    JOIN categories c ON c.id = i.category_id
                                     AND c.user_id = i.user_id
                    JOIN income_origins o ON o.id = i.origin_id
                                          AND o.user_id = i.user_id
                    JOIN accounts a ON a.id = i.account_id
                                    AND a.user_id = i.user_id
                    LEFT JOIN recurrences r ON r.id = i.recurrence_id
                                            AND r.user_id = i.user_id
                    WHERE {where}
                    ORDER BY i.expected_date DESC, i.id DESC
                    """
                ),
                params,
            ).mappings()
            items = [dict(row) for row in rows]
            for item in items:
                item["status"] = item.pop("display_status")
            totals = connection.execute(
                text(
                    f"""
                    SELECT COALESCE(SUM(i.amount_cents), 0) AS total_amount_cents,
                           COALESCE(SUM(CASE WHEN i.status = 'received'
                               THEN i.amount_cents ELSE 0 END), 0)
                               AS total_received_cents,
                           COALESCE(SUM(CASE WHEN i.status = 'pending'
                               THEN i.amount_cents ELSE 0 END), 0)
                               AS total_pending_cents
                    FROM incomes i
                    WHERE {where}
                    """
                ),
                params,
            ).mappings().one()
        return {
            "items": items,
            "total_amount_cents": totals["total_amount_cents"],
            "total_received_cents": totals["total_received_cents"],
            "total_pending_cents": totals["total_pending_cents"],
            "total_expected_cents": totals["total_amount_cents"],
        }

    def create_income_with_recurrence(self, user_id, income_values, recurrence_values):
        owner_id = self._owner_id(user_id)
        income = _validate_payload("incomes", income_values)
        recurrence = _validate_payload("recurrences", recurrence_values)
        income["user_id"] = owner_id
        recurrence["user_id"] = owner_id
        try:
            with db.engine.begin() as connection:
                recurrence_columns = list(recurrence)
                result = connection.execute(
                    text(
                        f"INSERT INTO recurrences ({', '.join(recurrence_columns)}) "
                        f"VALUES ({', '.join(':' + column for column in recurrence_columns)})"
                    ),
                    recurrence,
                )
                recurrence_id = result.lastrowid
                created_recurrence = self._get_in_connection(
                    connection, "recurrences", owner_id, recurrence_id
                )
                self._audit(
                    connection,
                    owner_id,
                    "recurrences",
                    recurrence_id,
                    "create",
                    None,
                    self._snapshot(created_recurrence),
                )

                income["recurrence_id"] = recurrence_id
                income_columns = list(income)
                result = connection.execute(
                    text(
                        f"INSERT INTO incomes ({', '.join(income_columns)}) "
                        f"VALUES ({', '.join(':' + column for column in income_columns)})"
                    ),
                    income,
                )
                income_id = result.lastrowid
                created_income = self._get_in_connection(
                    connection, "incomes", owner_id, income_id
                )
                self._audit(
                    connection,
                    owner_id,
                    "incomes",
                    income_id,
                    "create",
                    None,
                    self._snapshot(created_income),
                )
                return created_income
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A receita ou recorrência viola uma regra de integridade."
            ) from error

    def get_income_recurrence_template(self, user_id, recurrence_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT * FROM incomes
                    WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                    ORDER BY updated_at DESC, id DESC
                    LIMIT 1
                    """
                ),
                {"user_id": owner_id, "recurrence_id": recurrence_id},
            ).mappings().first()
            if row is None:
                raise RecordNotFound("Recorrência de receita não encontrada.")
            return dict(row)

    def generate_income_occurrence(
        self, user_id, recurrence_id, expected_date, next_generation_date
    ):
        owner_id = self._owner_id(user_id)
        self._get_iso_date(expected_date, "expected_date")
        self._get_iso_date(next_generation_date, "next_generation_date")
        try:
            with db.engine.begin() as connection:
                recurrence = self._get_in_connection(
                    connection, "recurrences", owner_id, recurrence_id
                )
                if not recurrence["active"]:
                    return False
                template = connection.execute(
                    text(
                        """
                        SELECT * FROM incomes
                        WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                        ORDER BY updated_at DESC, id DESC LIMIT 1
                        """
                    ),
                    {"user_id": owner_id, "recurrence_id": recurrence_id},
                ).mappings().first()
                if template is None:
                    raise RecordNotFound("Recorrência de receita não encontrada.")
                result = connection.execute(
                    text(
                        """
                        INSERT INTO incomes
                            (user_id, description, amount_cents, expected_date,
                             competence, category_id, origin_id, account_id,
                             status, recurrence_id, notes)
                        VALUES
                            (:user_id, :description, :amount_cents, :expected_date,
                             :competence, :category_id, :origin_id, :account_id,
                             'pending', :recurrence_id, :notes)
                        ON CONFLICT (recurrence_id, expected_date) DO NOTHING
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "description": template["description"],
                        "amount_cents": template["amount_cents"],
                        "expected_date": expected_date,
                        "competence": expected_date[:7],
                        "category_id": template["category_id"],
                        "origin_id": template["origin_id"],
                        "account_id": template["account_id"],
                        "recurrence_id": recurrence_id,
                        "notes": template["notes"],
                    },
                )
                created = result.rowcount == 1
                if created:
                    row = connection.execute(
                        text(
                            """
                            SELECT * FROM incomes
                            WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                              AND expected_date = :expected_date
                            """
                        ),
                        {
                            "user_id": owner_id,
                            "recurrence_id": recurrence_id,
                            "expected_date": expected_date,
                        },
                    ).mappings().one()
                    self._audit(
                        connection,
                        owner_id,
                        "incomes",
                        row["id"],
                        "create",
                        None,
                        self._snapshot(row),
                    )
                before = self._snapshot(recurrence)
                connection.execute(
                    text(
                        """
                        UPDATE recurrences
                        SET next_generation_date = :next_date,
                            updated_at = :updated_at
                        WHERE id = :recurrence_id AND user_id = :user_id
                        """
                    ),
                    {
                        "next_date": next_generation_date,
                        "updated_at": _utc_now(),
                        "recurrence_id": recurrence_id,
                        "user_id": owner_id,
                    },
                )
                after = self._get_in_connection(
                    connection, "recurrences", owner_id, recurrence_id
                )
                self._audit(
                    connection,
                    owner_id,
                    "recurrences",
                    recurrence_id,
                    "update",
                    before,
                    self._snapshot(after),
                )
                return created
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A ocorrência viola uma regra de integridade."
            ) from error

    def update_future_income_occurrences(
        self, user_id, recurrence_id, source_id, values, from_date
    ):
        owner_id = self._owner_id(user_id)
        payload = _validate_payload("incomes", values)
        if "status" in payload or "received_date" in payload:
            raise RepositoryValidationError(
                "A atualização da recorrência não pode alterar recebimentos."
            )
        self._get_iso_date(from_date, "from_date")
        if not payload:
            return 0
        assignments = ", ".join(f"{field} = :{field}" for field in payload)
        with db.engine.begin() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT * FROM incomes
                    WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                      AND id <> :source_id AND status = 'pending'
                      AND deleted_at IS NULL AND expected_date > :from_date
                    ORDER BY expected_date, id
                    """
                ),
                {
                    "user_id": owner_id,
                    "recurrence_id": recurrence_id,
                    "source_id": source_id,
                    "from_date": from_date,
                },
            ).mappings().all()
            changed = 0
            for row in rows:
                before = self._snapshot(row)
                connection.execute(
                    text(
                        f"UPDATE incomes SET {assignments}, updated_at = :updated_at "
                        "WHERE id = :record_id AND user_id = :user_id "
                        "AND status = 'pending' AND deleted_at IS NULL"
                    ),
                    {
                        **payload,
                        "updated_at": _utc_now(),
                        "record_id": row["id"],
                        "user_id": owner_id,
                    },
                )
                after = self._get_in_connection(
                    connection, "incomes", owner_id, row["id"]
                )
                self._audit(
                    connection,
                    owner_id,
                    "incomes",
                    row["id"],
                    "update",
                    before,
                    self._snapshot(after),
                )
                changed += 1
            return changed

    def list_expenses(
        self,
        user_id,
        today,
        *,
        date_from=None,
        date_to=None,
        advanced_date_from=None,
        advanced_date_to=None,
        category_id=None,
        subcategory_id=None,
        expense_type=None,
        payment_method_id=None,
        status=None,
        account_id=None,
        origin=None,
        description="",
        min_amount_cents=None,
        max_amount_cents=None,
    ):
        owner_id = self._owner_id(user_id)
        self._get_iso_date(today, "today")
        filters = ["e.user_id = :user_id", "e.deleted_at IS NULL"]
        params = {"user_id": owner_id, "today": today}
        for field, value, operator in (
            ("date_from", date_from, ">="),
            ("date_to", date_to, "<="),
            ("advanced_date_from", advanced_date_from, ">="),
            ("advanced_date_to", advanced_date_to, "<="),
        ):
            if value is not None:
                self._get_iso_date(value, field)
                filters.append(
                    f"((e.status = 'paid' AND e.paid_date {operator} :{field}) OR "
                    f"(e.status != 'paid' AND e.origin = 'card' "
                    f"AND e.competence {operator} substr(:{field}, 1, 7)) OR "
                    f"(e.status != 'paid' AND e.origin != 'card' "
                    f"AND e.due_date {operator} :{field}))"
                )
                params[field] = value
        if date_from and date_to and date_from > date_to:
            raise RepositoryValidationError(
                "A data inicial não pode ser posterior à data final."
            )
        if (
            advanced_date_from
            and advanced_date_to
            and advanced_date_from > advanced_date_to
        ):
            raise RepositoryValidationError(
                "A data inicial avançada não pode ser posterior à data final."
            )
        for field, value in (
            ("category_id", category_id),
            ("subcategory_id", subcategory_id),
            ("payment_method_id", payment_method_id),
            ("account_id", account_id),
        ):
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                    raise RepositoryValidationError(f"{field} inválido.")
                filters.append(f"e.{field} = :{field}")
                params[field] = value
        if origin is not None:
            if origin not in {"manual", "card", "debt"}:
                raise RepositoryValidationError("Origem de despesa inválida.")
            filters.append("e.origin = :origin")
            params["origin"] = origin
        if description:
            filters.append("instr(lower(e.description), lower(:description)) > 0")
            params["description"] = description
        for field, value, operator in (
            ("min_amount_cents", min_amount_cents, ">="),
            ("max_amount_cents", max_amount_cents, "<="),
        ):
            if value is not None:
                filters.append(f"e.amount_cents {operator} :{field}")
                params[field] = value
        if expense_type is not None:
            if expense_type not in {"fixed", "variable"}:
                raise RepositoryValidationError("Filtro de tipo inválido.")
            filters.append("e.expense_type = :expense_type")
            params["expense_type"] = expense_type
        status_expression = (
            "CASE WHEN e.status = 'pending' AND e.due_date < :today "
            "THEN 'overdue' ELSE e.status END"
        )
        if status is not None:
            if status not in {"pending", "overdue", "paid"}:
                raise RepositoryValidationError("Filtro de situação inválido.")
            filters.append(f"{status_expression} = :status")
            params["status"] = status

        where = " AND ".join(filters)
        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    f"""
                    SELECT e.*,
                           {status_expression} AS display_status,
                           c.name AS category_name,
                           s.name AS subcategory_name,
                           pm.name AS payment_method_name,
                           a.name AS account_name,
                           r.frequency AS recurrence_frequency,
                           r.end_date AS recurrence_end_date,
                           p.description AS source_description,
                           pi.installment_number,
                           pi.card_id,
                           p.id AS purchase_id,
                           p.installment_count,
                           i.competence AS invoice_competence,
                           card.name AS card_name,
                           d.name AS debt_name
                    FROM expenses e
                    JOIN categories c ON c.id = e.category_id
                                      AND c.user_id = e.user_id
                    LEFT JOIN subcategories s ON s.id = e.subcategory_id
                                               AND s.category_id = e.category_id
                                               AND s.user_id = e.user_id
                    JOIN payment_methods pm ON pm.id = e.payment_method_id
                                            AND pm.user_id = e.user_id
                    LEFT JOIN accounts a ON a.id = e.account_id
                                         AND a.user_id = e.user_id
                    LEFT JOIN recurrences r ON r.id = e.recurrence_id
                                            AND r.user_id = e.user_id
                    LEFT JOIN purchase_installments pi
                           ON pi.id = e.purchase_installment_id
                          AND pi.user_id = e.user_id
                          AND pi.deleted_at IS NULL
                    LEFT JOIN purchases p ON p.id = pi.purchase_id
                                          AND p.user_id = e.user_id
                                          AND p.deleted_at IS NULL
                    LEFT JOIN invoices i ON i.id = pi.invoice_id
                                         AND i.user_id = e.user_id
                                         AND i.deleted_at IS NULL
                    LEFT JOIN cards card ON card.id = pi.card_id
                                         AND card.user_id = e.user_id
                    LEFT JOIN debt_installments di
                           ON di.id = e.debt_installment_id
                          AND di.user_id = e.user_id
                          AND di.deleted_at IS NULL
                    LEFT JOIN debts d ON d.id = di.debt_id
                                      AND d.user_id = e.user_id
                                      AND d.deleted_at IS NULL
                    WHERE {where}
                    ORDER BY CASE WHEN e.status = 'paid'
                                  THEN e.paid_date
                                  WHEN e.origin = 'card' THEN e.competence
                                  ELSE e.due_date END DESC,
                             e.due_date DESC, e.id DESC
                    """
                ),
                params,
            ).mappings()
            items = [dict(row) for row in rows]
            for item in items:
                item["status"] = item.pop("display_status")
            totals = connection.execute(
                text(
                    f"""
                    SELECT COALESCE(SUM(e.amount_cents), 0) AS total_amount_cents,
                           COALESCE(SUM(CASE WHEN e.status = 'paid'
                               THEN e.amount_cents ELSE 0 END), 0)
                               AS total_paid_cents,
                           COALESCE(SUM(CASE WHEN e.status = 'pending'
                               THEN e.amount_cents ELSE 0 END), 0)
                               AS total_pending_cents
                    FROM expenses e
                    WHERE {where}
                    """
                ),
                params,
            ).mappings().one()
        return {
            "items": items,
            "total_amount_cents": totals["total_amount_cents"],
            "total_paid_cents": totals["total_paid_cents"],
            "total_pending_cents": totals["total_pending_cents"],
            "total_expected_cents": totals["total_amount_cents"],
        }

    def list_expense_recurrences(self, user_id, *, limit=500):
        owner_id = self._owner_id(user_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise RepositoryValidationError("limit deve estar entre 1 e 500.")
        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT r.*
                    FROM recurrences r
                    WHERE r.user_id = :user_id AND r.active = 1
                      AND EXISTS (
                          SELECT 1 FROM expenses e
                          WHERE e.user_id = r.user_id
                            AND e.recurrence_id = r.id
                            AND e.deleted_at IS NULL
                      )
                    ORDER BY r.id
                    LIMIT :limit
                    """
                ),
                {"user_id": owner_id, "limit": limit},
            ).mappings()
            return [dict(row) for row in rows]

    def get_expense_recurrence_template(self, user_id, recurrence_id):
        owner_id = self._owner_id(user_id)
        with db.engine.connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT * FROM expenses
                    WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                      AND deleted_at IS NULL
                    ORDER BY due_date DESC, id DESC
                    LIMIT 1
                    """
                ),
                {"user_id": owner_id, "recurrence_id": recurrence_id},
            ).mappings().first()
            if row is None:
                raise RecordNotFound("Recorrência de despesa não encontrada.")
            return dict(row)

    def create_expense_with_recurrence(
        self, user_id, expense_values, recurrence_values
    ):
        owner_id = self._owner_id(user_id)
        expense = _validate_payload("expenses", expense_values)
        recurrence = _validate_payload("recurrences", recurrence_values)
        expense["user_id"] = owner_id
        recurrence["user_id"] = owner_id
        try:
            with db.engine.begin() as connection:
                match = self._matching_debt_expense(
                    connection,
                    owner_id,
                    expense["description"],
                    expense["amount_cents"],
                    expense["due_date"],
                    expense["category_id"],
                )
                if match:
                    raise RepositoryValidationError(
                        f"Já existe uma parcela da dívida “{match['name']}” "
                        "com este valor e vencimento; use a despesa vinculada."
                    )
                columns = list(recurrence)
                result = connection.execute(
                    text(
                        f"INSERT INTO recurrences ({', '.join(columns)}) "
                        f"VALUES ({', '.join(':' + column for column in columns)})"
                    ),
                    recurrence,
                )
                recurrence_id = result.lastrowid
                created_recurrence = self._get_in_connection(
                    connection, "recurrences", owner_id, recurrence_id
                )
                self._audit(
                    connection,
                    owner_id,
                    "recurrences",
                    recurrence_id,
                    "create",
                    None,
                    self._snapshot(created_recurrence),
                )

                expense["recurrence_id"] = recurrence_id
                columns = list(expense)
                result = connection.execute(
                    text(
                        f"INSERT INTO expenses ({', '.join(columns)}) "
                        f"VALUES ({', '.join(':' + column for column in columns)})"
                    ),
                    expense,
                )
                expense_id = result.lastrowid
                created_expense = self._get_in_connection(
                    connection, "expenses", owner_id, expense_id
                )
                self._audit(
                    connection,
                    owner_id,
                    "expenses",
                    expense_id,
                    "create",
                    None,
                    self._snapshot(created_expense),
                )
                return created_expense
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A despesa ou recorrência viola uma regra de integridade."
            ) from error

    def generate_expense_occurrence(
        self,
        user_id,
        recurrence_id,
        transaction_date,
        due_date,
        next_generation_date,
    ):
        owner_id = self._owner_id(user_id)
        self._get_iso_date(transaction_date, "transaction_date")
        self._get_iso_date(due_date, "due_date")
        self._get_iso_date(next_generation_date, "next_generation_date")
        try:
            with db.engine.begin() as connection:
                recurrence = self._get_in_connection(
                    connection, "recurrences", owner_id, recurrence_id
                )
                if not recurrence["active"]:
                    return False
                template = connection.execute(
                    text(
                        """
                        SELECT * FROM expenses
                        WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                          AND deleted_at IS NULL
                        ORDER BY due_date DESC, id DESC
                        LIMIT 1
                        """
                    ),
                    {"user_id": owner_id, "recurrence_id": recurrence_id},
                ).mappings().first()
                if template is None:
                    raise RecordNotFound("Recorrência de despesa não encontrada.")
                result = connection.execute(
                    text(
                        """
                        INSERT INTO expenses
                            (user_id, description, amount_cents, transaction_date,
                             due_date, competence, category_id, subcategory_id,
                             expense_type, payment_method_id, account_id, status,
                             origin, recurrence_id, notes)
                        VALUES
                            (:user_id, :description, :amount_cents,
                             :transaction_date, :due_date, :competence,
                             :category_id, :subcategory_id, :expense_type,
                             :payment_method_id, :account_id, 'pending',
                             'manual', :recurrence_id, :notes)
                        ON CONFLICT (recurrence_id, due_date)
                            WHERE recurrence_id IS NOT NULL AND deleted_at IS NULL
                        DO NOTHING
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "description": template["description"],
                        "amount_cents": template["amount_cents"],
                        "transaction_date": transaction_date,
                        "due_date": due_date,
                        "competence": transaction_date[:7],
                        "category_id": template["category_id"],
                        "subcategory_id": template["subcategory_id"],
                        "expense_type": template["expense_type"],
                        "payment_method_id": template["payment_method_id"],
                        "account_id": template["account_id"],
                        "recurrence_id": recurrence_id,
                        "notes": template["notes"],
                    },
                )
                created = result.rowcount == 1
                if created:
                    row = connection.execute(
                        text(
                            """
                            SELECT * FROM expenses
                            WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                              AND due_date = :due_date AND deleted_at IS NULL
                            """
                        ),
                        {
                            "user_id": owner_id,
                            "recurrence_id": recurrence_id,
                            "due_date": due_date,
                        },
                    ).mappings().one()
                    self._audit(
                        connection,
                        owner_id,
                        "expenses",
                        row["id"],
                        "create",
                        None,
                        self._snapshot(row),
                    )
                before = self._snapshot(recurrence)
                connection.execute(
                    text(
                        """
                        UPDATE recurrences
                        SET next_generation_date = :next_date,
                            updated_at = :updated_at
                        WHERE id = :recurrence_id AND user_id = :user_id
                        """
                    ),
                    {
                        "next_date": next_generation_date,
                        "updated_at": _utc_now(),
                        "recurrence_id": recurrence_id,
                        "user_id": owner_id,
                    },
                )
                after = self._get_in_connection(
                    connection, "recurrences", owner_id, recurrence_id
                )
                self._audit(
                    connection,
                    owner_id,
                    "recurrences",
                    recurrence_id,
                    "update",
                    before,
                    self._snapshot(after),
                )
                return created
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A ocorrência de despesa viola uma regra de integridade."
            ) from error

    def update_future_expense_occurrences(
        self, user_id, recurrence_id, source_id, values, from_date
    ):
        owner_id = self._owner_id(user_id)
        payload = _validate_payload("expenses", values, allow_empty=True)
        allowed = {
            "description",
            "amount_cents",
            "category_id",
            "subcategory_id",
            "expense_type",
            "payment_method_id",
            "account_id",
            "notes",
        }
        payload = {field: value for field, value in payload.items() if field in allowed}
        self._get_iso_date(from_date, "from_date")
        if not payload:
            return 0
        assignments = ", ".join(f"{field} = :{field}" for field in payload)
        with db.engine.begin() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT * FROM expenses
                    WHERE user_id = :user_id AND recurrence_id = :recurrence_id
                      AND id <> :source_id AND status = 'pending'
                      AND origin = 'manual' AND deleted_at IS NULL
                      AND due_date > :from_date
                    ORDER BY due_date, id
                    """
                ),
                {
                    "user_id": owner_id,
                    "recurrence_id": recurrence_id,
                    "source_id": source_id,
                    "from_date": from_date,
                },
            ).mappings().all()
            changed = 0
            for row in rows:
                before = self._snapshot(row)
                connection.execute(
                    text(
                        f"UPDATE expenses SET {assignments}, updated_at = :updated_at "
                        "WHERE id = :record_id AND user_id = :user_id "
                        "AND status = 'pending' AND origin = 'manual' "
                        "AND deleted_at IS NULL"
                    ),
                    {
                        **payload,
                        "updated_at": _utc_now(),
                        "record_id": row["id"],
                        "user_id": owner_id,
                    },
                )
                after = self._get_in_connection(
                    connection, "expenses", owner_id, row["id"]
                )
                self._audit(
                    connection,
                    owner_id,
                    "expenses",
                    row["id"],
                    "update",
                    before,
                    self._snapshot(after),
                )
                changed += 1
            return changed

    def pay_expense(self, user_id, expense_id, paid_date, account_id):
        owner_id = self._owner_id(user_id)
        self._get_iso_date(paid_date, "paid_date")
        if isinstance(account_id, bool) or not isinstance(account_id, int) or account_id < 1:
            raise RepositoryValidationError("Informe uma conta válida.")
        with db.engine.begin() as connection:
            before = self._get_in_connection(
                connection, "expenses", owner_id, expense_id
            )
            if before["status"] == "paid":
                return before
            if before["origin"] == "card":
                raise RepositoryValidationError(
                    "Parcelas de cartão só são pagas ao quitar a fatura."
                )
            if before["origin"] not in {"manual", "debt"}:
                raise RepositoryValidationError("Origem de despesa inválida.")
            if before["origin"] == "debt":
                installment = self._get_in_connection(
                    connection,
                    "debt_installments",
                    owner_id,
                    before["debt_installment_id"],
                )
                if installment["status"] == "paid":
                    raise RepositoryValidationError(
                        "A parcela de dívida já consta como paga."
                    )
                installment_before = self._snapshot(installment)
                connection.execute(
                    text(
                        """
                        UPDATE debt_installments
                        SET status = 'paid', paid_date = :paid_date,
                            account_id = :account_id, updated_at = :updated_at
                        WHERE id = :installment_id AND user_id = :user_id
                          AND status = 'pending' AND deleted_at IS NULL
                        """
                    ),
                    {
                        "paid_date": paid_date,
                        "account_id": account_id,
                        "updated_at": _utc_now(),
                        "installment_id": installment["id"],
                        "user_id": owner_id,
                    },
                )
                installment_after = self._get_in_connection(
                    connection,
                    "debt_installments",
                    owner_id,
                    installment["id"],
                )
                self._audit(
                    connection,
                    owner_id,
                    "debt_installments",
                    installment["id"],
                    "update",
                    installment_before,
                    self._snapshot(installment_after),
                )
                debt = self._get_in_connection(
                    connection, "debts", owner_id, installment["debt_id"]
                )
                remaining_installments = connection.execute(
                    text(
                        """
                        SELECT COUNT(*) FROM debt_installments
                        WHERE user_id = :user_id AND debt_id = :debt_id
                          AND status = 'pending' AND deleted_at IS NULL
                        """
                    ),
                    {
                        "user_id": owner_id,
                        "debt_id": installment["debt_id"],
                    },
                ).scalar_one()
                next_status = "settled" if remaining_installments == 0 else "active"
                if debt["status"] != next_status:
                    connection.execute(
                        text(
                            """
                            UPDATE debts
                            SET status = :status, updated_at = :updated_at
                            WHERE id = :debt_id AND user_id = :user_id
                            """
                        ),
                        {
                            "status": next_status,
                            "updated_at": _utc_now(),
                            "debt_id": installment["debt_id"],
                            "user_id": owner_id,
                        },
                    )
                    debt_after = self._get_in_connection(
                        connection, "debts", owner_id, installment["debt_id"]
                    )
                    self._audit(
                        connection,
                        owner_id,
                        "debts",
                        installment["debt_id"],
                        "update",
                        self._snapshot(debt),
                        self._snapshot(debt_after),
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
                    "updated_at": _utc_now(),
                    "expense_id": expense_id,
                    "user_id": owner_id,
                },
            )
            after = self._get_in_connection(
                connection, "expenses", owner_id, expense_id
            )
            self._audit(
                connection,
                owner_id,
                "expenses",
                expense_id,
                "update",
                self._snapshot(before),
                self._snapshot(after),
            )
            return after

    @staticmethod
    def _get_iso_date(value, field):
        if not isinstance(value, str):
            raise RepositoryValidationError(f"{field} deve usar formato ISO.")
        try:
            parsed_date = date.fromisoformat(value)
        except ValueError as error:
            raise RepositoryValidationError(
                f"{field} deve usar uma data ISO válida."
            ) from error
        if parsed_date.isoformat() != value:
            raise RepositoryValidationError(f"{field} deve usar uma data ISO válida.")
