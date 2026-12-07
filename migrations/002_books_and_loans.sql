-- отдельно храним сколько экземпляров всего и сколько сейчас свободно
CREATE TABLE books (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id integer NOT NULL REFERENCES accounts(id),
    title text NOT NULL,
    author text NOT NULL,
    copies integer NOT NULL CHECK (copies BETWEEN 1 AND 100),
    available integer NOT NULL CHECK (available BETWEEN 0 AND copies)
);

CREATE UNIQUE INDEX books_title_author_unique ON books (lower(title), lower(author));

CREATE TABLE loans (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id integer NOT NULL REFERENCES books(id),
    account_id integer NOT NULL REFERENCES accounts(id),
    borrowed_at timestamptz NOT NULL DEFAULT now(),
    returned_at timestamptz
);
