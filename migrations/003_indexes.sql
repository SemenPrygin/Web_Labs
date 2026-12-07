-- индекс под список последних выдач пользователя
CREATE INDEX loans_account_date_idx ON loans (account_id, borrowed_at DESC, id DESC);
CREATE INDEX loans_book_idx ON loans (book_id);
-- после возврата книгу можно взять снова, поэтому тут только активные выдачи
CREATE UNIQUE INDEX loans_active_unique ON loans (account_id, book_id) WHERE returned_at IS NULL;
