-- DRY RUN: Removes embedding rows whose DOI is not present in article_abstracts,
-- but ends with ROLLBACK so no permanent change is made.
-- For real deletion, run the paired apply script:
-- postgres/sql/update/06.03.26_prune_embeddings_without_abstracts_apply.sql

BEGIN;

-- Preview counts before deletion.
SELECT 'article_abstracts' AS table_name, COUNT(*) AS row_count
FROM article_abstracts
UNION ALL
SELECT 'abstract_embeddings' AS table_name, COUNT(*) AS row_count
FROM abstract_embeddings
UNION ALL
SELECT 'title_embeddings' AS table_name, COUNT(*) AS row_count
FROM title_embeddings;

SELECT 'abstract_embeddings rows missing abstract DOI' AS metric, COUNT(*) AS row_count
FROM abstract_embeddings ae
WHERE NOT EXISTS (
  SELECT 1
  FROM article_abstracts aa
  WHERE aa.doi = ae.doi
);

SELECT 'title_embeddings rows missing abstract DOI' AS metric, COUNT(*) AS row_count
FROM title_embeddings te
WHERE NOT EXISTS (
  SELECT 1
  FROM article_abstracts aa
  WHERE aa.doi = te.doi
);

-- Optional sample of rows that would be removed.
SELECT ae.doi
FROM abstract_embeddings ae
WHERE NOT EXISTS (
  SELECT 1
  FROM article_abstracts aa
  WHERE aa.doi = ae.doi
)
ORDER BY ae.doi
LIMIT 20;

SELECT te.doi
FROM title_embeddings te
WHERE NOT EXISTS (
  SELECT 1
  FROM article_abstracts aa
  WHERE aa.doi = te.doi
)
ORDER BY te.doi
LIMIT 20;

-- Deletions.
WITH deleted AS (
  DELETE FROM abstract_embeddings ae
  WHERE NOT EXISTS (
    SELECT 1
    FROM article_abstracts aa
    WHERE aa.doi = ae.doi
  )
  RETURNING 1
)
SELECT 'deleted_from_abstract_embeddings' AS metric, COUNT(*) AS row_count
FROM deleted;

WITH deleted AS (
  DELETE FROM title_embeddings te
  WHERE NOT EXISTS (
    SELECT 1
    FROM article_abstracts aa
    WHERE aa.doi = te.doi
  )
  RETURNING 1
)
SELECT 'deleted_from_title_embeddings' AS metric, COUNT(*) AS row_count
FROM deleted;

-- Counts after deletion (inside current transaction).
SELECT 'abstract_embeddings_after_delete' AS metric, COUNT(*) AS row_count
FROM abstract_embeddings
UNION ALL
SELECT 'title_embeddings_after_delete' AS metric, COUNT(*) AS row_count
FROM title_embeddings;

ROLLBACK;
