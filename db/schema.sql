CREATE TABLE IF NOT EXISTS teams (
    id SERIAL PRIMARY KEY,
    canonical_name TEXT NOT NULL UNIQUE,
    division TEXT
);

ALTER TABLE teams ADD COLUMN IF NOT EXISTS division TEXT;

CREATE TABLE IF NOT EXISTS team_aliases (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    alias TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS albums (
    id BIGINT PRIMARY KEY,
    url TEXT NOT NULL,
    title_raw TEXT NOT NULL,
    team_id INTEGER REFERENCES teams(id),
    kit_type TEXT NOT NULL DEFAULT 'desconhecido',
    version TEXT NOT NULL DEFAULT 'desconhecido',
    garment TEXT NOT NULL DEFAULT 'camisa',
    age_group TEXT NOT NULL DEFAULT 'adulto',
    season TEXT,
    needs_review BOOLEAN NOT NULL DEFAULT FALSE,
    scraped_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE albums ADD COLUMN IF NOT EXISTS garment TEXT NOT NULL DEFAULT 'camisa';
ALTER TABLE albums ADD COLUMN IF NOT EXISTS age_group TEXT NOT NULL DEFAULT 'adulto';

CREATE TABLE IF NOT EXISTS photos (
    id BIGINT PRIMARY KEY,
    album_id BIGINT NOT NULL REFERENCES albums(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    sort INTEGER
);

CREATE INDEX IF NOT EXISTS idx_photos_album_id ON photos(album_id);
CREATE INDEX IF NOT EXISTS idx_albums_needs_review ON albums(needs_review) WHERE needs_review = TRUE;
