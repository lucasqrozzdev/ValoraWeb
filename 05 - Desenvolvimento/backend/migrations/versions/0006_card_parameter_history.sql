CREATE TABLE card_parameter_history (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    card_id INTEGER NOT NULL,
    credit_limit_cents INTEGER NOT NULL
        CHECK (typeof(credit_limit_cents) = 'integer' AND credit_limit_cents > 0),
    closing_day INTEGER NOT NULL CHECK (closing_day BETWEEN 1 AND 31),
    due_day INTEGER NOT NULL CHECK (due_day BETWEEN 1 AND 31),
    event_type TEXT NOT NULL CHECK (event_type IN ('created', 'updated')),
    effective_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (card_id, user_id) REFERENCES cards (id, user_id) ON DELETE RESTRICT
);

CREATE INDEX ix_card_parameter_history_card
    ON card_parameter_history (user_id, card_id, effective_at DESC, id DESC);

INSERT INTO card_parameter_history (
    user_id, card_id, credit_limit_cents, closing_day, due_day, event_type, effective_at
)
SELECT user_id, id, credit_limit_cents, closing_day, due_day, 'created', created_at
FROM cards;

CREATE TRIGGER reject_purchase_on_inactive_card
BEFORE INSERT ON purchases
WHEN (SELECT active FROM cards
      WHERE id = NEW.card_id AND user_id = NEW.user_id) IS NOT 1
BEGIN
    SELECT RAISE(ABORT, 'purchase_on_inactive_card');
END;

CREATE TRIGGER reject_purchase_update_to_inactive_card
BEFORE UPDATE OF card_id, user_id ON purchases
WHEN (SELECT active FROM cards
      WHERE id = NEW.card_id AND user_id = NEW.user_id) IS NOT 1
BEGIN
    SELECT RAISE(ABORT, 'purchase_on_inactive_card');
END;
