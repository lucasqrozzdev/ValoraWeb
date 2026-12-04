import json
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import db
from app.money import validate_money_cents
from app.repositories import (
    FinancialRepository,
    RepositoryValidationError,
)


CONFIGURATION_ENTITIES = {
    "accounts",
    "categories",
    "subcategories",
    "income_origins",
    "payment_methods",
    "investment_types",
    "institutions",
}
DELETION_ENTITIES = CONFIGURATION_ENTITIES | {"cards"}
LINKS = {
    "accounts": (
        ("incomes", "account_id"),
        ("expenses", "account_id"),
        ("debt_installments", "account_id"),
        ("invoice_payments", "account_id"),
        ("investment_movements", "account_id"),
        ("account_transfers", "source_account_id"),
        ("account_transfers", "destination_account_id"),
    ),
    "categories": (
        ("incomes", "category_id"),
        ("expenses", "category_id"),
        ("purchases", "category_id"),
    ),
    "subcategories": (
        ("expenses", "subcategory_id"),
        ("purchases", "subcategory_id"),
    ),
    "income_origins": (("incomes", "origin_id"),),
    "payment_methods": (("expenses", "payment_method_id"),),
    "investment_types": (("investments", "type_id"),),
    "institutions": (("investments", "institution_id"),),
    "cards": (
        ("purchases", "card_id"),
        ("invoices", "card_id"),
        ("purchase_installments", "card_id"),
    ),
}
NAME_LENGTHS = {
    "accounts": 120,
    "categories": 80,
    "subcategories": 80,
    "income_origins": 80,
    "payment_methods": 80,
    "investment_types": 80,
    "institutions": 120,
}
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _today(timezone_name):
    return datetime.now(ZoneInfo(timezone_name)).date().isoformat()


def _iso_date(value, field):
    if not isinstance(value, str) or not _DATE_PATTERN.fullmatch(value):
        raise RepositoryValidationError(f"{field} deve usar o formato AAAA-MM-DD.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise RepositoryValidationError(f"{field} deve ser uma data válida.") from error
    if parsed.isoformat() != value:
        raise RepositoryValidationError(f"{field} deve ser uma data válida.")
    return value


class ConfigurationService:
    def __init__(self, repository=None):
        self.repository = repository or FinancialRepository()

    @staticmethod
    def _entity(entity):
        if entity not in CONFIGURATION_ENTITIES:
            raise RepositoryValidationError("Cadastro de configuração inválido.")
        return entity

    @staticmethod
    def _clean_values(entity, values, creating):
        if not isinstance(values, dict):
            raise RepositoryValidationError("Os dados devem ser enviados como objeto.")
        clean = dict(values)
        if "name" in clean:
            name = clean["name"]
            if not isinstance(name, str) or not name.strip():
                raise RepositoryValidationError("Informe um nome válido.")
            clean["name"] = name.strip()
            if len(clean["name"]) > NAME_LENGTHS[entity]:
                raise RepositoryValidationError(
                    f"O nome deve ter até {NAME_LENGTHS[entity]} caracteres."
                )
        elif creating:
            raise RepositoryValidationError("O nome é obrigatório.")

        if entity == "accounts":
            if creating and "kind" not in clean:
                raise RepositoryValidationError("Selecione um tipo de conta válido.")
            if "kind" in clean and clean["kind"] not in {"account", "wallet"}:
                raise RepositoryValidationError("Selecione um tipo de conta válido.")
        if entity == "accounts" and creating and not clean.get("opening_balance_date"):
            raise RepositoryValidationError("Informe a data do saldo inicial.")
        if (
            entity == "accounts"
            and "opening_balance_date" in clean
            and not clean["opening_balance_date"]
        ):
            raise RepositoryValidationError("Informe a data do saldo inicial.")
        if "opening_balance_date" in clean and clean["opening_balance_date"] is not None:
            clean["opening_balance_date"] = _iso_date(
                clean["opening_balance_date"], "opening_balance_date"
            )
        if entity == "accounts" and "opening_balance_cents" in clean:
            validate_money_cents(
                clean["opening_balance_cents"],
                label="O saldo inicial",
                allow_zero=True,
            )
        return clean

    def get_configuration(
        self, user_id, include_inactive=True, balance_as_of=None
    ):
        entities = {}
        for entity in sorted(CONFIGURATION_ENTITIES):
            entities[entity] = self.repository.list(
                entity, user_id, include_inactive=include_inactive
            )

        categories = entities.pop("categories")
        subcategories = entities.pop("subcategories")
        if not include_inactive:
            active_category_ids = {category["id"] for category in categories}
            subcategories = [
                subcategory
                for subcategory in subcategories
                if subcategory["category_id"] in active_category_ids
            ]
        subcategories_by_category = {}
        for subcategory in subcategories:
            subcategories_by_category.setdefault(
                subcategory["category_id"], []
            ).append(subcategory)
        for category in categories:
            category["subcategories"] = subcategories_by_category.get(
                category["id"], []
            )

        preferences = self.get_preferences(user_id)
        today = balance_as_of or preferences["current_date"]
        with db.engine.connect() as connection:
            accounts = connection.execute(
                text(
                    """
                    SELECT a.*,
                        CASE WHEN a.opening_balance_date IS NOT NULL
                                  AND a.opening_balance_date > :today
                             THEN 0
                             ELSE a.opening_balance_cents
                                + COALESCE((
                                    SELECT SUM(i.amount_cents) FROM incomes i
                                    WHERE i.user_id = a.user_id
                                      AND i.account_id = a.id
                                      AND i.status = 'received'
                                      AND i.deleted_at IS NULL
                                      AND i.received_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND i.received_date <= :today
                                ), 0)
                                - COALESCE((
                                    SELECT SUM(e.amount_cents) FROM expenses e
                                    WHERE e.user_id = a.user_id
                                      AND e.account_id = a.id
                                      AND e.status = 'paid'
                                      AND e.origin = 'manual'
                                      AND e.deleted_at IS NULL
                                      AND e.paid_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND e.paid_date <= :today
                                ), 0)
                                - COALESCE((
                                    SELECT SUM(p.amount_cents) FROM invoice_payments p
                                    WHERE p.user_id = a.user_id
                                      AND p.account_id = a.id
                                      AND p.reversed_at IS NULL
                                      AND p.payment_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND p.payment_date <= :today
                                ), 0)
                                - COALESCE((
                                    SELECT SUM(d.amount_cents) FROM debt_installments d
                                    WHERE d.user_id = a.user_id
                                      AND d.account_id = a.id
                                      AND d.status = 'paid'
                                      AND d.deleted_at IS NULL
                                      AND d.paid_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND d.paid_date <= :today
                                ), 0)
                                + COALESCE((
                                    SELECT SUM(CASE
                                        WHEN m.movement_type = 'deposit'
                                            THEN -m.amount_cents
                                        WHEN m.movement_type = 'withdrawal'
                                            THEN m.amount_cents
                                        ELSE 0 END)
                                    FROM investment_movements m
                                    WHERE m.user_id = a.user_id
                                      AND m.account_id = a.id
                                      AND m.deleted_at IS NULL
                                      AND m.movement_type IN ('deposit', 'withdrawal')
                                      AND m.movement_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND m.movement_date <= :today
                                ), 0)
                                - COALESCE((
                                    SELECT SUM(t.amount_cents) FROM account_transfers t
                                    WHERE t.user_id = a.user_id
                                      AND t.source_account_id = a.id
                                      AND t.transfer_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND t.transfer_date <= :today
                                ), 0)
                                + COALESCE((
                                    SELECT SUM(t.amount_cents) FROM account_transfers t
                                    WHERE t.user_id = a.user_id
                                      AND t.destination_account_id = a.id
                                      AND t.transfer_date >= COALESCE(
                                          a.opening_balance_date, '0001-01-01')
                                      AND t.transfer_date <= :today
                                ), 0)
                        END AS current_balance_cents
                    FROM accounts a
                    WHERE a.user_id = :user_id
                      AND (:include_inactive = 1 OR a.active = 1)
                    ORDER BY a.id
                    """
                ),
                {
                    "user_id": user_id,
                    "today": today,
                    "include_inactive": int(include_inactive),
                },
            ).mappings()
            account_rows = [dict(row) for row in accounts]

        entities["accounts"] = account_rows
        entities["categories"] = categories
        entities["subcategories"] = subcategories
        return {
            **entities,
            "preferences": preferences,
            "total_balance_cents": sum(
                account["current_balance_cents"] for account in account_rows
            ),
        }

    def create_item(self, entity, user_id, values):
        entity = self._entity(entity)
        clean = self._clean_values(entity, values, creating=True)
        self._validate_subcategory_parent(entity, user_id, clean)
        try:
            return self.repository.create(entity, user_id, clean)
        except IntegrityError as error:
            raise RepositoryValidationError(
                "O cadastro viola uma regra de integridade ou já existe."
            ) from error

    def update_item(self, entity, user_id, record_id, values):
        entity = self._entity(entity)
        clean = self._clean_values(entity, values, creating=False)
        self._validate_subcategory_parent(entity, user_id, clean)
        return self.repository.update(
            entity,
            user_id,
            record_id,
            clean,
            include_inactive=True,
        )

    def _validate_subcategory_parent(self, entity, user_id, values):
        category_id = values.get("category_id")
        if entity != "subcategories" or category_id is None:
            return
        category = self.repository.get(
            "categories", user_id, category_id, include_inactive=True
        )
        if not category["active"]:
            raise RepositoryValidationError(
                "A subcategoria deve pertencer a uma categoria ativa."
            )

    def _link_count(self, connection, entity, user_id, record_id):
        counts = []
        for table, field in LINKS[entity]:
            count = connection.execute(
                text(
                    f"SELECT COUNT(*) FROM {table} "
                    f"WHERE user_id = :user_id AND {field} = :record_id"
                ),
                {"user_id": user_id, "record_id": record_id},
            ).scalar_one()
            if count:
                counts.append(count)
        return sum(counts)

    def delete_item(self, entity, user_id, record_id):
        if entity not in DELETION_ENTITIES:
            raise RepositoryValidationError("Cadastro de configuração inválido.")
        if entity not in LINKS:
            raise RepositoryValidationError("Este cadastro não pode ser excluído.")
        try:
            with db.engine.begin() as connection:
                before = self.repository._get_in_connection(
                    connection,
                    entity,
                    user_id,
                    record_id,
                    include_inactive=True,
                )
                if self._link_count(connection, entity, user_id, record_id):
                    return {
                        "linked": True,
                        "message": (
                            "Este cadastro possui movimentações ou dependências. "
                            "Você pode desativá-lo para preservar o histórico."
                        ),
                    }

                if entity == "categories":
                    children = connection.execute(
                        text(
                            "SELECT * FROM subcategories WHERE user_id = :user_id "
                            "AND category_id = :record_id"
                        ),
                        {"user_id": user_id, "record_id": record_id},
                    ).mappings()
                    for child in children:
                        self.repository._audit(
                            connection,
                            user_id,
                            "subcategories",
                            child["id"],
                            "delete",
                            self.repository._snapshot(child),
                            None,
                        )
                    connection.execute(
                        text(
                            "DELETE FROM subcategories WHERE user_id = :user_id "
                            "AND category_id = :record_id"
                        ),
                        {"user_id": user_id, "record_id": record_id},
                    )

                connection.execute(
                    text(
                        f"DELETE FROM {entity} WHERE id = :record_id "
                        "AND user_id = :user_id"
                    ),
                    {"record_id": record_id, "user_id": user_id},
                )
                self.repository._audit(
                    connection,
                    user_id,
                    entity,
                    record_id,
                    "delete",
                    self.repository._snapshot(before),
                    None,
                )
        except IntegrityError as error:
            raise RepositoryValidationError(
                "O cadastro possui dependências e não pode ser excluído."
            ) from error
        return {"linked": False}

    def set_active(self, entity, user_id, record_id, active):
        if entity not in DELETION_ENTITIES:
            raise RepositoryValidationError("Cadastro de configuração inválido.")
        if entity not in LINKS:
            raise RepositoryValidationError("Este cadastro não pode ser alterado.")
        with db.engine.begin() as connection:
            before = self.repository._get_in_connection(
                connection,
                entity,
                user_id,
                record_id,
                include_inactive=True,
            )
            connection.execute(
                text(
                    f"UPDATE {entity} SET active = :active, "
                    "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
                    "WHERE id = :record_id AND user_id = :user_id"
                ),
                {
                    "active": int(active),
                    "record_id": record_id,
                    "user_id": user_id,
                },
            )
            after = self.repository._get_in_connection(
                connection,
                entity,
                user_id,
                record_id,
                include_inactive=True,
            )
            if before["active"] != after["active"]:
                self.repository._audit(
                    connection,
                    user_id,
                    entity,
                    record_id,
                    "update" if active else "deactivate",
                    self.repository._snapshot(before),
                    self.repository._snapshot(after),
                )
            return after

    def get_preferences(self, user_id):
        user = self.repository.get("users", user_id, user_id)
        timezone_name = user["timezone"]
        try:
            ZoneInfo(timezone_name)
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise RepositoryValidationError(
                "O fuso horário salvo não é válido."
            ) from error
        return {
            "timezone": timezone_name,
            "currency": "BRL",
            "date_format": "DD/MM/YYYY",
            "current_date": _today(timezone_name),
        }

    def update_preferences(self, user_id, values):
        if set(values) != {"timezone"}:
            raise RepositoryValidationError(
                "Informe apenas o fuso horário a ser atualizado."
            )
        timezone_name = values["timezone"]
        if not isinstance(timezone_name, str) or not timezone_name.strip():
            raise RepositoryValidationError("Informe um fuso horário válido.")
        timezone_name = timezone_name.strip()
        try:
            ZoneInfo(timezone_name)
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise RepositoryValidationError(
                "Selecione um fuso horário IANA válido."
            ) from error
        self.repository.update(
            "users", user_id, user_id, {"timezone": timezone_name}
        )
        return self.get_preferences(user_id)

    def list_transfers(self, user_id):
        with db.engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT t.*, source.name AS source_account_name,
                           destination.name AS destination_account_name
                    FROM account_transfers t
                    JOIN accounts source
                      ON source.id = t.source_account_id AND source.user_id = t.user_id
                    JOIN accounts destination
                      ON destination.id = t.destination_account_id
                     AND destination.user_id = t.user_id
                    WHERE t.user_id = :user_id
                    ORDER BY t.transfer_date DESC, t.id DESC
                    """
                ),
                {"user_id": user_id},
            ).mappings()
            return [dict(row) for row in rows]

    def create_transfer(self, user_id, values):
        expected = {
            "source_account_id",
            "destination_account_id",
            "amount_cents",
            "transfer_date",
        }
        if not isinstance(values, dict) or set(values) != expected:
            raise RepositoryValidationError(
                "Informe origem, destino, valor e data da transferência."
            )
        source_id = values["source_account_id"]
        destination_id = values["destination_account_id"]
        amount = values["amount_cents"]
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 1
               for value in (source_id, destination_id)):
            raise RepositoryValidationError("Selecione duas contas válidas.")
        if source_id == destination_id:
            raise RepositoryValidationError(
                "As contas de origem e destino devem ser diferentes."
            )
        validate_money_cents(amount, label="O valor da transferência")
        transfer_date = _iso_date(values["transfer_date"], "transfer_date")

        try:
            with db.engine.begin() as connection:
                source = self.repository._get_in_connection(
                    connection, "accounts", user_id, source_id
                )
                destination = self.repository._get_in_connection(
                    connection, "accounts", user_id, destination_id
                )
                for account in (source, destination):
                    opening_date = account["opening_balance_date"]
                    if opening_date and transfer_date < opening_date:
                        raise RepositoryValidationError(
                            "A transferência não pode anteceder a data de início da conta."
                        )
                result = connection.execute(
                    text(
                        """
                        INSERT INTO account_transfers
                            (user_id, source_account_id, destination_account_id,
                             amount_cents, transfer_date)
                        VALUES
                            (:user_id, :source_id, :destination_id,
                             :amount_cents, :transfer_date)
                        """
                    ),
                    {
                        "user_id": user_id,
                        "source_id": source_id,
                        "destination_id": destination_id,
                        "amount_cents": amount,
                        "transfer_date": transfer_date,
                    },
                )
                record_id = result.lastrowid
                row = connection.execute(
                    text(
                        """
                        SELECT t.*, source.name AS source_account_name,
                               destination.name AS destination_account_name
                        FROM account_transfers t
                        JOIN accounts source ON source.id = t.source_account_id
                            AND source.user_id = t.user_id
                        JOIN accounts destination ON destination.id = t.destination_account_id
                            AND destination.user_id = t.user_id
                        WHERE t.id = :record_id AND t.user_id = :user_id
                        """
                    ),
                    {"record_id": record_id, "user_id": user_id},
                ).mappings().one()
                self.repository._audit(
                    connection,
                    user_id,
                    "account_transfers",
                    record_id,
                    "create",
                    None,
                    json.dumps(dict(row), ensure_ascii=False, sort_keys=True),
                )
                return dict(row)
        except IntegrityError as error:
            raise RepositoryValidationError(
                "A transferência viola uma regra de integridade."
            ) from error
