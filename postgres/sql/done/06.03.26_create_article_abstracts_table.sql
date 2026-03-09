CREATE TABLE IF NOT EXISTS article_abstracts (
  doi text PRIMARY KEY,
  abstract_text text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);

