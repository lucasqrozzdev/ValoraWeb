CREATE TABLE financial_goals (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    target_amount_cents INTEGER NOT NULL
        CHECK (typeof(target_amount_cents) = 'integer' AND target_amount_cents > 0),
    accumulated_amount_cents INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(accumulated_amount_cents) = 'integer' AND accumulated_amount_cents >= 0),
    deadline TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    deleted_at TEXT,
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);

CREATE INDEX ix_financial_goals_owner_deadline
    ON financial_goals (user_id, deadline)
    WHERE deleted_at IS NULL;
