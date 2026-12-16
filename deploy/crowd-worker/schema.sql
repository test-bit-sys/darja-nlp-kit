-- Cloudflare D1 SQLite Schema for DzCrowd (69-Wilaya Sovereign Data Collection Engine)
-- Complies with Algerian Law 18-07 (zero personal identifiers stored; PII scrubbed pre-insert).

CREATE TABLE IF NOT EXISTS contributions (
  id TEXT PRIMARY KEY,
  category TEXT NOT NULL,
  wilaya_code INTEGER,
  region TEXT DEFAULT 'GENERAL_DARJA',
  script TEXT DEFAULT 'arabic',
  text_clean TEXT NOT NULL,
  meaning_clean TEXT NOT NULL,
  content_hash TEXT NOT NULL UNIQUE,
  pii_redactions INTEGER DEFAULT 0,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'rejected')),
  votes_up INTEGER DEFAULT 0,
  votes_down INTEGER DEFAULT 0,
  consent_open_mit INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_contrib_wilaya ON contributions(wilaya_code);
CREATE INDEX IF NOT EXISTS idx_contrib_status ON contributions(status);
CREATE INDEX IF NOT EXISTS idx_contrib_cat ON contributions(category);

CREATE TABLE IF NOT EXISTS battle_votes (
  id TEXT PRIMARY KEY,
  quest_id TEXT NOT NULL,
  prompt TEXT NOT NULL,
  chosen TEXT NOT NULL,
  rejected TEXT NOT NULL,
  wilaya_code INTEGER,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_battle_wilaya ON battle_votes(wilaya_code);
