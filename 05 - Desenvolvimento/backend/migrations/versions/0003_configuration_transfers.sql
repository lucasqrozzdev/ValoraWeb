CREATE TABLE audit_events_new (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('create', 'update', 'soft_delete', 'deactivate', 'delete')),
    before_json TEXT CHECK (before_json IS NULL OR json_valid(before_json)),
    after_json TEXT CHECK (after_json IS NULL OR json_valid(after_json)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
INSERT INTO audit_events_new
    (id, user_id, entity_type, entity_id, action, before_json, after_json, created_at)
SELECT id, user_id, entity_type, entity_id, action, before_json, after_json, created_at
FROM audit_events;
DROP TABLE audit_events;
ALTER TABLE audit_events_new RENAME TO audit_events;
CREATE INDEX ix_audit_events_owner_entity
    ON audit_events (user_id, entity_type, entity_id, created_at);

CREATE TABLE account_transfers (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    source_account_id INTEGER NOT NULL,
    destination_account_id INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL
        CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    transfer_date TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (source_account_id, user_id)
        REFERENCES accounts (id, user_id) ON DELETE RESTRICT,
    FOREIGN KEY (destination_account_id, user_id)
        REFERENCES accounts (id, user_id) ON DELETE RESTRICT,
    CHECK (source_account_id <> destination_account_id)
);
CREATE INDEX ix_account_transfers_owner_date
    ON account_transfers (user_id, transfer_date, id);
