-- AMI NEXT - F1: esquema SQLite minimo y append-only.
-- Migraciones automaticas y cadena de hashes pertenecen a F10.

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id TEXT PRIMARY KEY,
    content_hash TEXT NOT NULL UNIQUE,
    contract_version TEXT NOT NULL,
    symbol TEXT NOT NULL,
    interval TEXT NOT NULL,
    market_ts_utc TEXT NOT NULL,
    as_of_utc TEXT NOT NULL,
    is_simulated INTEGER NOT NULL CHECK (is_simulated IN (0, 1)),
    payload TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_snapshots_symbol_ts
    ON snapshots (symbol, interval, market_ts_utc);

CREATE TRIGGER IF NOT EXISTS snapshots_no_update
BEFORE UPDATE ON snapshots
BEGIN
    SELECT RAISE(ABORT, 'append-only: snapshots no admite UPDATE');
END;

CREATE TRIGGER IF NOT EXISTS snapshots_no_delete
BEFORE DELETE ON snapshots
BEGIN
    SELECT RAISE(ABORT, 'append-only: snapshots no admite DELETE');
END;
