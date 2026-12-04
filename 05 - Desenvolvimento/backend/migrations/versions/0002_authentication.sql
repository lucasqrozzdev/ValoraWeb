ALTER TABLE users ADD COLUMN privacy_version TEXT;

CREATE TABLE auth_sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    csrf_token_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    last_activity_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE INDEX ix_auth_sessions_owner_expiry
    ON auth_sessions (user_id, expires_at) WHERE revoked_at IS NULL;

CREATE TABLE auth_login_attempts (
    id INTEGER PRIMARY KEY,
    email_hash TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('failed', 'succeeded', 'blocked')),
    attempted_at TEXT NOT NULL
);
CREATE INDEX ix_auth_login_attempts_email_time
    ON auth_login_attempts (email_hash, attempted_at);

CREATE TABLE auth_login_locks (
    email_hash TEXT PRIMARY KEY,
    locked_until TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE password_reset_tokens (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at TEXT,
    invalidated_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE INDEX ix_password_reset_tokens_owner
    ON password_reset_tokens (user_id, expires_at)
    WHERE used_at IS NULL AND invalidated_at IS NULL;
