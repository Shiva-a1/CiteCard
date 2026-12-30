CREATE EXTENSION vector;

CREATE TABLE venues (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT
);

CREATE TABLE papers (
    id TEXT PRIMARY KEY,
    doi TEXT,
    title TEXT NOT NULL,
    authors TEXT[],
    publication_date DATE,
    type TEXT,
    venue_id TEXT REFERENCES venues (id),
    abstract TEXT,
    cited_by_count INTEGER,
    is_retracted BOOLEAN,
    referenced_works TEXT[],
    search_words TSVECTOR GENERATED ALWAYS AS (
        setweight(to_tsvector('english', title), 'A') ||
        setweight(to_tsvector('english', coalesce(abstract, '')), 'B')
    ) STORED,
    embedding VECTOR(384)
);

CREATE INDEX ON papers (doi);
CREATE INDEX papers_search_words ON papers USING GIN (search_words);

-- Linked to papers by DOI, because most retracted papers are not in our papers table.
CREATE TABLE retractions (
    id INTEGER PRIMARY KEY,
    doi TEXT,
    nature TEXT NOT NULL,
    reason TEXT,
    retraction_date DATE
);

CREATE INDEX ON retractions (doi);

CREATE TABLE users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    google_id TEXT NOT NULL UNIQUE,
    name TEXT,
    email TEXT
);

CREATE TABLE searches (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    prompt TEXT NOT NULL,
    answer TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ON searches (user_id, created_at);

CREATE TABLE search_results (
    search_id INTEGER REFERENCES searches (id) ON DELETE CASCADE,
    paper_id TEXT REFERENCES papers (id),
    position INTEGER NOT NULL,
    PRIMARY KEY (search_id, paper_id)
);

CREATE TABLE saved_papers (
    user_id INTEGER REFERENCES users (id) ON DELETE CASCADE,
    search_id INTEGER REFERENCES searches (id) ON DELETE CASCADE,
    paper_id TEXT REFERENCES papers (id),
    note TEXT,
    PRIMARY KEY (user_id, search_id, paper_id)
);

INSERT INTO users (google_id, name, email)
VALUES ('test-user', 'Test User', 'test@example.com');
