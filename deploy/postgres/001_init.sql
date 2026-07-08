CREATE TABLE IF NOT EXISTS conversation_events (
  id BIGSERIAL PRIMARY KEY,
  trace_id TEXT NOT NULL,
  bot_id TEXT NOT NULL DEFAULT 'autowork',
  conversation_id TEXT NOT NULL,
  user_id TEXT,
  channel TEXT NOT NULL,
  intent TEXT,
  lead_score INTEGER,
  risk_score INTEGER,
  handoff_required BOOLEAN NOT NULL DEFAULT FALSE,
  message TEXT NOT NULL,
  answer TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_conversation_events_conversation_id
  ON conversation_events (conversation_id);

CREATE INDEX IF NOT EXISTS idx_conversation_events_bot_id
  ON conversation_events (bot_id);

CREATE INDEX IF NOT EXISTS idx_conversation_events_created_at
  ON conversation_events (created_at);
