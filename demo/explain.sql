BEGIN;

CREATE TEMP TABLE loans_explain (
    id integer PRIMARY KEY,
    account_id integer NOT NULL,
    borrowed_at timestamptz NOT NULL
);

INSERT INTO loans_explain
SELECT n, n % 500 + 1, now() - n * interval '1 minute'
FROM generate_series(1, 20000) AS n;

ANALYZE loans_explain;

SELECT 'BEFORE' AS stage;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, borrowed_at FROM loans_explain
WHERE account_id = 42 ORDER BY borrowed_at DESC, id DESC LIMIT 10;

CREATE INDEX loans_explain_account_date_idx
    ON loans_explain (account_id, borrowed_at DESC, id DESC);
ANALYZE loans_explain;

SELECT 'AFTER' AS stage;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, borrowed_at FROM loans_explain
WHERE account_id = 42 ORDER BY borrowed_at DESC, id DESC LIMIT 10;

ROLLBACK;
