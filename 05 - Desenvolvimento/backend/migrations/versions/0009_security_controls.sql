CREATE TABLE idempotency_requests (
    user_id INTEGER NOT NULL,
    key_hash TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    response_status INTEGER,
    response_content_type TEXT,
    response_body BLOB,
    PRIMARY KEY (user_id, key_hash),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE INDEX ix_idempotency_requests_created_at
    ON idempotency_requests (created_at);

CREATE TABLE security_events (
    id INTEGER PRIMARY KEY,
    actor_ref TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (
        event_type IN (
            'registration_succeeded',
            'login_succeeded',
            'login_failed',
            'login_blocked',
            'password_reset_requested',
            'password_reset_completed',
            'account_closed'
        )
    ),
    occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    details_json TEXT CHECK (details_json IS NULL OR json_valid(details_json))
);
CREATE INDEX ix_security_events_actor_time
    ON security_events (actor_ref, occurred_at);
