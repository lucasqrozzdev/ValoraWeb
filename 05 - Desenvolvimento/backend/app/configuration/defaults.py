import json

from sqlalchemy import text


DEFAULT_CATEGORIES = {
    "income": {
        "Salário": [],
        "Serviços": ["Freelance", "Serviço extra"],
        "Investimentos": [],
        "Outros": [],
    },
    "expense": {
        "Moradia": ["Aluguel", "Energia"],
        "Mercado": ["Supermercado"],
        "Saúde": ["Academia"],
        "Eletrônicos": ["Notebook"],
        "Vestuário": ["Roupas"],
        "Alimentação": ["Restaurante"],
        "Dívidas": ["Empréstimo"],
        "Outros": [],
    },
}
DEFAULT_INCOME_ORIGINS = ("Emprego", "Freelance", "Serviços", "Outros")
DEFAULT_PAYMENT_METHODS = (
    ("Pix", False),
    ("Débito", False),
    ("Dinheiro", False),
    ("Cartão de crédito", True),
)
DEFAULT_INVESTMENT_TYPES = ("CDB", "Ações", "Poupança", "Outros")


def _record_seed(connection, user_id, entity, name, extra=None):
    values = {"user_id": user_id, "name": name, **(extra or {})}
    columns = ", ".join(values)
    placeholders = ", ".join(f":{column}" for column in values)
    result = connection.execute(
        text(f"INSERT INTO {entity} ({columns}) VALUES ({placeholders})"),
        values,
    )
    record_id = result.lastrowid
    snapshot = {"id": record_id, **values}
    connection.execute(
        text(
            """
            INSERT INTO audit_events
                (user_id, entity_type, entity_id, action, after_json)
            VALUES (:user_id, :entity, :record_id, 'create', :after_json)
            """
        ),
        {
            "user_id": user_id,
            "entity": entity,
            "record_id": record_id,
            "after_json": json.dumps(snapshot, ensure_ascii=False, sort_keys=True),
        },
    )
    return record_id


def seed_initial_catalogs(connection, user_id):
    for nature, categories in DEFAULT_CATEGORIES.items():
        for name, subcategories in categories.items():
            category_id = _record_seed(
                connection, user_id, "categories", name, {"nature": nature}
            )
            for subcategory_name in subcategories:
                _record_seed(
                    connection,
                    user_id,
                    "subcategories",
                    subcategory_name,
                    {"category_id": category_id},
                )

    for name in DEFAULT_INCOME_ORIGINS:
        _record_seed(connection, user_id, "income_origins", name)
    for name, is_credit_card in DEFAULT_PAYMENT_METHODS:
        _record_seed(
            connection,
            user_id,
            "payment_methods",
            name,
            {"is_credit_card": int(is_credit_card)},
        )
    for name in DEFAULT_INVESTMENT_TYPES:
        _record_seed(connection, user_id, "investment_types", name)
