CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 120),
    email TEXT NOT NULL,
    email_normalized TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    timezone TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
    terms_accepted_at TEXT,
    terms_version TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'deactivated')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE accounts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 120),
    kind TEXT NOT NULL CHECK (kind IN ('account', 'wallet')),
    institution TEXT,
    opening_balance_cents INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(opening_balance_cents) = 'integer' AND opening_balance_cents >= 0),
    opening_balance_date TEXT,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_accounts_name
    ON accounts (user_id, name COLLATE NOCASE);

CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    nature TEXT NOT NULL CHECK (nature IN ('income', 'expense')),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    UNIQUE (id, user_id, nature),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_categories_name
    ON categories (user_id, nature, name COLLATE NOCASE);

CREATE TABLE subcategories (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    UNIQUE (id, category_id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id, user_id)
        REFERENCES categories (id, user_id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_subcategories_name
    ON subcategories (category_id, name COLLATE NOCASE);

CREATE TABLE income_origins (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_income_origins_name
    ON income_origins (user_id, name COLLATE NOCASE);

CREATE TABLE payment_methods (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    is_credit_card INTEGER NOT NULL DEFAULT 0 CHECK (is_credit_card IN (0, 1)),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_payment_methods_name
    ON payment_methods (user_id, name COLLATE NOCASE);

CREATE TABLE investment_types (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_investment_types_name
    ON investment_types (user_id, name COLLATE NOCASE);

CREATE TABLE institutions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 120),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_institutions_name
    ON institutions (user_id, name COLLATE NOCASE);

CREATE TABLE recurrences (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    frequency TEXT NOT NULL CHECK (frequency IN ('weekly', 'monthly', 'yearly')),
    start_date TEXT NOT NULL,
    end_date TEXT,
    next_generation_date TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CHECK (end_date IS NULL OR end_date >= start_date)
);

CREATE TABLE incomes (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    description TEXT NOT NULL CHECK (length(trim(description)) BETWEEN 1 AND 200),
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    expected_date TEXT NOT NULL,
    received_date TEXT,
    competence TEXT NOT NULL CHECK (length(competence) = 7),
    category_id INTEGER NOT NULL,
    origin_id INTEGER NOT NULL,
    category_nature TEXT NOT NULL DEFAULT 'income' CHECK (category_nature = 'income'),
    account_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'received')),
    recurrence_id INTEGER,
    notes TEXT,
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id, user_id, category_nature)
        REFERENCES categories (id, user_id, nature) ON DELETE RESTRICT,
    FOREIGN KEY (origin_id, user_id)
        REFERENCES income_origins (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (account_id, user_id)
        REFERENCES accounts (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (recurrence_id, user_id)
        REFERENCES recurrences (id, user_id) ON DELETE RESTRICT,
    CHECK ((status = 'received' AND received_date IS NOT NULL) OR
           (status = 'pending' AND received_date IS NULL))
);
CREATE UNIQUE INDEX uq_income_recurrence_competence
    ON incomes (recurrence_id, competence)
    WHERE recurrence_id IS NOT NULL AND deleted_at IS NULL;

CREATE TABLE cards (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 120),
    institution TEXT NOT NULL CHECK (length(trim(institution)) BETWEEN 1 AND 120),
    credit_limit_cents INTEGER NOT NULL
        CHECK (typeof(credit_limit_cents) = 'integer' AND credit_limit_cents > 0),
    closing_day INTEGER NOT NULL CHECK (closing_day BETWEEN 1 AND 31),
    due_day INTEGER NOT NULL CHECK (due_day BETWEEN 1 AND 31),
    closing_day_policy TEXT NOT NULL DEFAULT 'after_close'
        CHECK (closing_day_policy IN ('on_close', 'after_close')),
    over_limit_policy TEXT NOT NULL DEFAULT 'reject'
        CHECK (over_limit_policy IN ('reject', 'confirm')),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_cards_active_name
    ON cards (user_id, name COLLATE NOCASE) WHERE active = 1;

CREATE TABLE purchases (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    card_id INTEGER NOT NULL,
    description TEXT NOT NULL CHECK (length(trim(description)) BETWEEN 1 AND 200),
    purchase_date TEXT NOT NULL,
    total_amount_cents INTEGER NOT NULL
        CHECK (typeof(total_amount_cents) = 'integer' AND total_amount_cents > 0),
    installment_count INTEGER NOT NULL CHECK (installment_count BETWEEN 1 AND 48),
    category_id INTEGER NOT NULL,
    category_nature TEXT NOT NULL DEFAULT 'expense' CHECK (category_nature = 'expense'),
    subcategory_id INTEGER,
    notes TEXT,
    cancelled_at TEXT,
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    UNIQUE (id, user_id, card_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (card_id, user_id) REFERENCES cards (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id, user_id, category_nature)
        REFERENCES categories (id, user_id, nature) ON DELETE RESTRICT,
    FOREIGN KEY (subcategory_id, category_id, user_id)
        REFERENCES subcategories (id, category_id, user_id) ON DELETE RESTRICT
);

CREATE TABLE invoices (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    card_id INTEGER NOT NULL,
    competence TEXT NOT NULL CHECK (length(competence) = 7),
    closing_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    total_amount_cents INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(total_amount_cents) = 'integer' AND total_amount_cents >= 0),
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed', 'paid')),
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    UNIQUE (id, user_id, card_id),
    UNIQUE (card_id, competence),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (card_id, user_id) REFERENCES cards (id, user_id) ON DELETE RESTRICT
);

CREATE TABLE debts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 160),
    creditor TEXT NOT NULL CHECK (length(trim(creditor)) BETWEEN 1 AND 120),
    original_amount_cents INTEGER NOT NULL
        CHECK (typeof(original_amount_cents) = 'integer' AND original_amount_cents > 0),
    installment_amount_cents INTEGER NOT NULL
        CHECK (typeof(installment_amount_cents) = 'integer' AND installment_amount_cents > 0),
    installment_count INTEGER NOT NULL CHECK (installment_count > 0),
    due_day INTEGER CHECK (due_day IS NULL OR due_day BETWEEN 1 AND 31),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'settled')),
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);

CREATE TABLE investments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    type_id INTEGER NOT NULL,
    institution_id INTEGER NOT NULL,
    description TEXT NOT NULL CHECK (length(trim(description)) BETWEEN 1 AND 160),
    opening_balance_cents INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(opening_balance_cents) = 'integer' AND opening_balance_cents >= 0),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (type_id, user_id)
        REFERENCES investment_types (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (institution_id, user_id)
        REFERENCES institutions (id, user_id) ON DELETE RESTRICT
);

CREATE TABLE expenses (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    description TEXT NOT NULL CHECK (length(trim(description)) BETWEEN 1 AND 200),
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    transaction_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    paid_date TEXT,
    competence TEXT NOT NULL CHECK (length(competence) = 7),
    category_id INTEGER NOT NULL,
    category_nature TEXT NOT NULL DEFAULT 'expense' CHECK (category_nature = 'expense'),
    subcategory_id INTEGER,
    expense_type TEXT NOT NULL CHECK (expense_type IN ('fixed', 'variable')),
    payment_method_id INTEGER NOT NULL,
    account_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'overdue', 'paid')),
    origin TEXT NOT NULL CHECK (origin IN ('manual', 'card', 'debt')),
    purchase_installment_id INTEGER UNIQUE,
    debt_installment_id INTEGER UNIQUE,
    recurrence_id INTEGER,
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id, user_id, category_nature)
        REFERENCES categories (id, user_id, nature) ON DELETE RESTRICT,
    FOREIGN KEY (payment_method_id, user_id)
        REFERENCES payment_methods (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (subcategory_id, category_id, user_id)
        REFERENCES subcategories (id, category_id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (account_id, user_id)
        REFERENCES accounts (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (recurrence_id, user_id)
        REFERENCES recurrences (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (purchase_installment_id, user_id)
        REFERENCES purchase_installments (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (debt_installment_id, user_id)
        REFERENCES debt_installments (id, user_id) ON DELETE RESTRICT,
    CHECK (
        (origin = 'manual' AND purchase_installment_id IS NULL AND debt_installment_id IS NULL
        ) OR
        (origin = 'card' AND purchase_installment_id IS NOT NULL AND debt_installment_id IS NULL) OR
        (origin = 'debt' AND purchase_installment_id IS NULL AND debt_installment_id IS NOT NULL)
    ),
    CHECK ((status = 'paid' AND paid_date IS NOT NULL) OR
           (status <> 'paid' AND paid_date IS NULL))
);
CREATE UNIQUE INDEX uq_expense_recurrence_competence
    ON expenses (recurrence_id, competence)
    WHERE recurrence_id IS NOT NULL AND deleted_at IS NULL;
CREATE TRIGGER reject_manual_credit_card_expense
BEFORE INSERT ON expenses
WHEN NEW.origin = 'manual' AND
    (SELECT is_credit_card FROM payment_methods
     WHERE id = NEW.payment_method_id AND user_id = NEW.user_id) = 1
BEGIN
    SELECT RAISE(ABORT, 'expense_from_credit_card_must_have_a_purchase');
END;
CREATE TRIGGER reject_manual_credit_card_expense_update
BEFORE UPDATE OF origin, payment_method_id, user_id ON expenses
WHEN NEW.origin = 'manual' AND
    (SELECT is_credit_card FROM payment_methods
     WHERE id = NEW.payment_method_id AND user_id = NEW.user_id) = 1
BEGIN
    SELECT RAISE(ABORT, 'expense_from_credit_card_must_have_a_purchase');
END;

CREATE TABLE purchase_installments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    card_id INTEGER NOT NULL,
    purchase_id INTEGER NOT NULL,
    invoice_id INTEGER NOT NULL,
    installment_number INTEGER NOT NULL CHECK (installment_number > 0),
    due_date TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    status TEXT NOT NULL DEFAULT 'billable'
        CHECK (status IN ('billable', 'billed', 'paid', 'cancelled')),
    paid_at TEXT,
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    UNIQUE (purchase_id, installment_number),
    UNIQUE (purchase_id, invoice_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (purchase_id, user_id, card_id)
        REFERENCES purchases (id, user_id, card_id) ON DELETE RESTRICT,
    FOREIGN KEY (invoice_id, user_id, card_id)
        REFERENCES invoices (id, user_id, card_id) ON DELETE RESTRICT
);

CREATE TABLE debt_installments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    debt_id INTEGER NOT NULL,
    installment_number INTEGER NOT NULL CHECK (installment_number > 0),
    due_date TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    paid_date TEXT,
    account_id INTEGER,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'paid')),
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    UNIQUE (debt_id, installment_number),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (debt_id, user_id) REFERENCES debts (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (account_id, user_id) REFERENCES accounts (id, user_id) ON DELETE RESTRICT,
    CHECK ((status = 'paid' AND paid_date IS NOT NULL AND account_id IS NOT NULL) OR
           (status = 'pending' AND paid_date IS NULL))
);

CREATE TABLE invoice_payments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    invoice_id INTEGER NOT NULL,
    account_id INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    payment_date TEXT NOT NULL,
    reversed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (invoice_id, user_id) REFERENCES invoices (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (account_id, user_id) REFERENCES accounts (id, user_id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX uq_invoice_active_payment
    ON invoice_payments (invoice_id) WHERE reversed_at IS NULL;

CREATE TABLE investment_movements (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    investment_id INTEGER NOT NULL,
    movement_type TEXT NOT NULL CHECK (movement_type IN ('deposit', 'withdrawal', 'earnings')),
    movement_date TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    account_id INTEGER,
    notes TEXT,
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (investment_id, user_id)
        REFERENCES investments (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (account_id, user_id)
        REFERENCES accounts (id, user_id) ON DELETE RESTRICT,
    CHECK ((movement_type IN ('deposit', 'withdrawal') AND account_id IS NOT NULL) OR
           (movement_type = 'earnings' AND account_id IS NULL))
);

CREATE TABLE audit_events (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('create', 'update', 'soft_delete', 'deactivate')),
    before_json TEXT CHECK (before_json IS NULL OR json_valid(before_json)),
    after_json TEXT CHECK (after_json IS NULL OR json_valid(after_json)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE INDEX ix_audit_events_owner_entity
    ON audit_events (user_id, entity_type, entity_id, created_at);
