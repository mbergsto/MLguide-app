CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS abstract_embeddings (
  doi text PRIMARY KEY,
  embedding vector(768) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS title_embeddings (
  doi text PRIMARY KEY,
  embedding vector(768) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);