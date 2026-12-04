ALTER TABLE card_parameter_history
    ADD COLUMN closing_day_policy TEXT NOT NULL DEFAULT 'after_close'
    CHECK (closing_day_policy IN ('on_close', 'after_close'));

UPDATE card_parameter_history
SET closing_day_policy = (
    SELECT cards.closing_day_policy
    FROM cards
    WHERE cards.id = card_parameter_history.card_id
      AND cards.user_id = card_parameter_history.user_id
);

CREATE TABLE expenses_new (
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
    account_id INTEGER,
    status TEXT NOT NULL CHECK (status IN ('pending', 'overdue', 'paid')),
    origin TEXT NOT NULL CHECK (origin IN ('manual', 'card', 'debt')),
    purchase_installment_id INTEGER UNIQUE,
    debt_installment_id INTEGER UNIQUE,
    recurrence_id INTEGER,
    deleted_at TEXT,
    notes TEXT,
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
        (origin = 'manual' AND purchase_installment_id IS NULL AND debt_installment_id IS NULL) OR
        (origin = 'card' AND purchase_installment_id IS NOT NULL AND debt_installment_id IS NULL) OR
        (origin = 'debt' AND purchase_installment_id IS NULL AND debt_installment_id IS NOT NULL)
    ),
    CHECK ((status = 'paid' AND paid_date IS NOT NULL) OR
           (status <> 'paid' AND paid_date IS NULL)),
    CHECK (account_id IS NOT NULL OR (origin = 'card' AND status <> 'paid'))
);

INSERT INTO expenses_new (
    id, user_id, description, amount_cents, transaction_date, due_date,
    paid_date, competence, category_id, category_nature, subcategory_id,
    expense_type, payment_method_id, account_id, status, origin,
    purchase_installment_id, debt_installment_id, recurrence_id, deleted_at,
    notes, created_at, updated_at
)
SELECT
    id, user_id, description, amount_cents, transaction_date, due_date,
    paid_date, competence, category_id, category_nature, subcategory_id,
    expense_type, payment_method_id, account_id, status, origin,
    purchase_installment_id, debt_installment_id, recurrence_id, deleted_at,
    notes, created_at, updated_at
FROM expenses;

DROP TABLE expenses;
ALTER TABLE expenses_new RENAME TO expenses;

CREATE UNIQUE INDEX uq_expense_recurrence_due_date
    ON expenses (recurrence_id, due_date)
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
