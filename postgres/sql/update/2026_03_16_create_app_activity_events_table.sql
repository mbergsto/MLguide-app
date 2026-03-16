CREATE TABLE IF NOT EXISTS app_activity_events (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    session_id UUID NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    event_name VARCHAR(128) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_app_activity_events_created_at
ON app_activity_events (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_app_activity_events_session_id
ON app_activity_events (session_id);
