CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);
INSERT OR IGNORE INTO schema_version (version) VALUES (1);

CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY,
    doc BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS repos (
    id TEXT PRIMARY KEY,
    doc BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS user_profiles (
    user_id TEXT PRIMARY KEY,
    doc BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS swipe_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS feeds (
    feed_id TEXT PRIMARY KEY,
    doc BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS handoff_packages (
    package_sha256 TEXT PRIMARY KEY,
    doc BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS handoff_outcomes (
    package_sha256 TEXT NOT NULL,
    user_id TEXT NOT NULL,
    doc BLOB NOT NULL,
    UNIQUE (package_sha256, user_id)
);

CREATE TABLE IF NOT EXISTS meta (
    paper_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value_json TEXT NOT NULL,
    PRIMARY KEY (paper_id, key)
);
