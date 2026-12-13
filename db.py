import sqlite3
from flask import g


def get_connection():
    connection = sqlite3.connect("database.db")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def execute(sql, params=None):
    connection = get_connection()

    try:
        cursor = connection.execute(sql, params or ())
        connection.commit()
        g.last_insert_id = cursor.lastrowid
    finally:
        connection.close()


def execute_transaction(statements):
    connection = get_connection()

    try:
        for sql, params in statements:
            connection.execute(sql, params)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def last_insert_id():
    return g.last_insert_id


def query(sql, params=None):
    connection = get_connection()

    try:
        results = connection.execute(sql, params or ()).fetchall()
        return results
    finally:
        connection.close()

def get_available_books():
    return query(
        """
        SELECT books.id, books.user_id, books.title, books.author,
               books.description, books.price,
               conditions.name AS condition,
               users.username,

               (
                   SELECT GROUP_CONCAT(genres.name, ', ')
                   FROM book_genres
                   JOIN genres ON book_genres.genre_id = genres.id
                   WHERE book_genres.book_id = books.id
               ) AS genres,

               (
                   SELECT GROUP_CONCAT(languages.name, ', ')
                   FROM book_languages
                   JOIN languages ON book_languages.language_id = languages.id
                   WHERE book_languages.book_id = books.id
               ) AS languages,

               (
                   SELECT GROUP_CONCAT(formats.name, ', ')
                   FROM book_formats
                   JOIN formats ON book_formats.format_id = formats.id
                   WHERE book_formats.book_id = books.id
               ) AS formats

        FROM books
        JOIN conditions ON books.condition_id = conditions.id
        JOIN users ON books.user_id = users.id
        WHERE books.status = 'available'
        ORDER BY books.id DESC
        """
    )
def search_books(search):
    return query(
        """
        SELECT
            books.id,
            books.user_id,
            books.title,
            books.author,
            books.description,
            books.price,
            conditions.name AS condition,
            users.username,

            (
                SELECT GROUP_CONCAT(genres.name, ', ')
                FROM book_genres
                JOIN genres ON book_genres.genre_id = genres.id
                WHERE book_genres.book_id = books.id
            ) AS genres,

            (
                SELECT GROUP_CONCAT(languages.name, ', ')
                FROM book_languages
                JOIN languages ON book_languages.language_id = languages.id
                WHERE book_languages.book_id = books.id
            ) AS languages,

            (
                SELECT GROUP_CONCAT(formats.name, ', ')
                FROM book_formats
                JOIN formats ON book_formats.format_id = formats.id
                WHERE book_formats.book_id = books.id
            ) AS formats

        FROM books
        JOIN conditions ON books.condition_id = conditions.id
        JOIN users ON books.user_id = users.id
        WHERE books.status = 'available'
        AND (books.title LIKE ? OR books.author LIKE ?)
        ORDER BY books.id DESC
        """,
        ["%" + search + "%", "%" + search + "%"]
    )
def get_user_by_username(username):
    return query(
        "SELECT id FROM users WHERE username = ?",
        [username]
    )


def create_user(username, password_hash):
    execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        [username, password_hash]
    )

def get_user_by_login(username):
    return query(
        """
        SELECT id, username, password_hash
        FROM users
        WHERE username = ?
        """,
        [username]
    )

def get_book_form_options():
    return (
        query("SELECT id, name FROM conditions"),
        query("SELECT id, name FROM genres"),
        query("SELECT id, name FROM languages"),
        query("SELECT id, name FROM formats")
    )


def validate_condition(condition_id):
    return query(
        "SELECT id FROM conditions WHERE id = ?",
        [condition_id]
    )

def validate_classification_ids(table, selected_ids):
    allowed_tables = ["genres", "languages", "formats"]

    if table not in allowed_tables:
        return False

    placeholders = ",".join("?" for _ in selected_ids)

    valid_ids = query(
        f"SELECT id FROM {table} WHERE id IN ({placeholders})",
        selected_ids
    )

    return len(valid_ids) == len(set(selected_ids))


def create_book(user_id, title, author, description, price, condition_id):
    execute(
        """
        INSERT INTO books
        (user_id, title, author, description, price, condition_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [user_id, title, author, description, price, condition_id]
    )

    return last_insert_id()

def create_book_with_classifications(
    user_id,
    title,
    author,
    description,
    price,
    condition_id,
    genre_ids,
    language_ids,
    format_ids
):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO books
            (user_id, title, author, description, price, condition_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [user_id, title, author, description, price, condition_id]
        )

        book_id = cursor.lastrowid

        for genre_id in genre_ids:
            connection.execute(
                """
                INSERT INTO book_genres (book_id, genre_id)
                VALUES (?, ?)
                """,
                [book_id, genre_id]
            )

        for language_id in language_ids:
            connection.execute(
                """
                INSERT INTO book_languages (book_id, language_id)
                VALUES (?, ?)
                """,
                [book_id, language_id]
            )

        for format_id in format_ids:
            connection.execute(
                """
                INSERT INTO book_formats (book_id, format_id)
                VALUES (?, ?)
                """,
                [book_id, format_id]
            )

        connection.commit()
        return book_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def add_book_classifications(book_id, genre_ids, language_ids, format_ids):
    statements = []

    for genre_id in genre_ids:
        statements.append((
            "INSERT INTO book_genres (book_id, genre_id) VALUES (?, ?)",
            [book_id, genre_id]
        ))

    for language_id in language_ids:
        statements.append((
            "INSERT INTO book_languages (book_id, language_id) VALUES (?, ?)",
            [book_id, language_id]
        ))

    for format_id in format_ids:
        statements.append((
            "INSERT INTO book_formats (book_id, format_id) VALUES (?, ?)",
            [book_id, format_id]
        ))

    if statements:
        execute_transaction(statements)

def get_book_for_edit(book_id, user_id):
    return query(
        """
        SELECT id, user_id, title, author, description,
               price, condition_id, status
        FROM books
        WHERE id = ? AND user_id = ?
        """,
        [book_id, user_id]
    )


def get_book_classifications(book_id):
    genres = query(
        "SELECT genre_id FROM book_genres WHERE book_id = ?",
        [book_id]
    )

    languages = query(
        "SELECT language_id FROM book_languages WHERE book_id = ?",
        [book_id]
    )

    formats = query(
        "SELECT format_id FROM book_formats WHERE book_id = ?",
        [book_id]
    )

    return (
        [str(row["genre_id"]) for row in genres],
        [str(row["language_id"]) for row in languages],
        [str(row["format_id"]) for row in formats]
    )


def update_book(book_id, user_id, title, author, description, price, condition_id):
    execute(
        """
        UPDATE books
        SET title = ?, author = ?, description = ?,
            price = ?, condition_id = ?
        WHERE id = ? AND user_id = ?
        """,
        [title, author, description, price, condition_id, book_id, user_id]
    )


def update_book_classifications(book_id, genre_ids, language_ids, format_ids):
    statements = [
        ("DELETE FROM book_genres WHERE book_id = ?", [book_id]),
        ("DELETE FROM book_languages WHERE book_id = ?", [book_id]),
        ("DELETE FROM book_formats WHERE book_id = ?", [book_id])
    ]

    for genre_id in genre_ids:
        statements.append((
            "INSERT INTO book_genres (book_id, genre_id) VALUES (?, ?)",
            [book_id, genre_id]
        ))

    for language_id in language_ids:
        statements.append((
            "INSERT INTO book_languages (book_id, language_id) VALUES (?, ?)",
            [book_id, language_id]
        ))

    for format_id in format_ids:
        statements.append((
            "INSERT INTO book_formats (book_id, format_id) VALUES (?, ?)",
            [book_id, format_id]
        ))

    execute_transaction(statements)


def update_book_with_classifications(
    book_id,
    user_id,
    title,
    author,
    description,
    price,
    condition_id,
    genre_ids,
    language_ids,
    format_ids
):
    statements = [
        (
            """
            UPDATE books
            SET title = ?, author = ?, description = ?,
                price = ?, condition_id = ?
            WHERE id = ? AND user_id = ?
            """,
            [
                title,
                author,
                description,
                price,
                condition_id,
                book_id,
                user_id
            ]
        ),
        ("DELETE FROM book_genres WHERE book_id = ?", [book_id]),
        ("DELETE FROM book_languages WHERE book_id = ?", [book_id]),
        ("DELETE FROM book_formats WHERE book_id = ?", [book_id])
    ]

    for genre_id in genre_ids:
        statements.append((
            """
            INSERT INTO book_genres (book_id, genre_id)
            VALUES (?, ?)
            """,
            [book_id, genre_id]
        ))

    for language_id in language_ids:
        statements.append((
            """
            INSERT INTO book_languages (book_id, language_id)
            VALUES (?, ?)
            """,
            [book_id, language_id]
        ))

    for format_id in format_ids:
        statements.append((
            """
            INSERT INTO book_formats (book_id, format_id)
            VALUES (?, ?)
            """,
            [book_id, format_id]
        ))

    execute_transaction(statements)


def get_user_books(user_id):
    return query(
        """
        SELECT
            books.id,
            books.title,
            books.author,
            books.description,
            books.price,
            conditions.name AS condition,

            (
                SELECT GROUP_CONCAT(genres.name, ', ')
                FROM book_genres
                JOIN genres ON book_genres.genre_id = genres.id
                WHERE book_genres.book_id = books.id
            ) AS genres,

            (
                SELECT GROUP_CONCAT(languages.name, ', ')
                FROM book_languages
                JOIN languages ON book_languages.language_id = languages.id
                WHERE book_languages.book_id = books.id
            ) AS languages,

            (
                SELECT GROUP_CONCAT(formats.name, ', ')
                FROM book_formats
                JOIN formats ON book_formats.format_id = formats.id
                WHERE book_formats.book_id = books.id
            ) AS formats

        FROM books
        JOIN conditions ON books.condition_id = conditions.id
        WHERE books.user_id = ?
        ORDER BY books.id DESC
        """,
        [user_id]
    )

def get_book_for_offer(book_id):
    return query(
        """
        SELECT books.id, books.user_id, books.title,
               books.author, books.description, books.price,
               books.condition_id, books.status,
               users.username
        FROM books
        JOIN users ON books.user_id = users.id
        WHERE books.id = ? AND books.status = 'available'
        """,
        [book_id]
    )


def get_user_available_books(user_id):
    return query(
        """
        SELECT id, title, author
        FROM books
        WHERE user_id = ? AND status = 'available'
        """,
        [user_id]
    )


def validate_exchange_book(book_id, user_id):
    return query(
        """
        SELECT id FROM books
        WHERE id = ? AND user_id = ? AND status = 'available'
        """,
        [book_id, user_id]
    )


def create_purchase_offer(book_id, user_id, offered_price):
    execute(
        """
        INSERT INTO offers
        (book_id, user_id, offer_type, offered_price)
        VALUES (?, ?, 'purchase', ?)
        """,
        [book_id, user_id, offered_price]
    )


def create_exchange_offer(book_id, user_id, offered_book_id):
    execute(
        """
        INSERT INTO offers
        (book_id, user_id, offer_type, offered_book_id)
        VALUES (?, ?, 'exchange', ?)
        """,
        [book_id, user_id, offered_book_id]
    )

def get_received_offers(user_id):
    return query(
        """
        SELECT
            offers.id,
            offers.offer_type,
            offers.offered_price,
            offers.status,
            offers.created_at,
            books.title AS book_title,
            users.username AS offer_username,
            offered_books.title AS offered_book_title
        FROM offers
        JOIN books ON offers.book_id = books.id
        JOIN users ON offers.user_id = users.id
        LEFT JOIN books AS offered_books
            ON offers.offered_book_id = offered_books.id
        WHERE books.user_id = ?
        ORDER BY offers.created_at DESC
        """,
        [user_id]
    )
def get_sent_offers(user_id):
    return query(
        """
        SELECT
            offers.id,
            offers.offer_type,
            offers.offered_price,
            offers.status,
            offers.created_at,
            books.title AS book_title,
            users.username AS seller_username,
            offered_books.title AS offered_book_title
        FROM offers
        JOIN books ON offers.book_id = books.id
        JOIN users ON books.user_id = users.id
        LEFT JOIN books AS offered_books
            ON offers.offered_book_id = offered_books.id
        WHERE offers.user_id = ?
        ORDER BY offers.created_at DESC
        """,
        [user_id]
    )

def get_pending_offer(offer_id, user_id):
    return query(
        """
        SELECT
            offers.id,
            offers.book_id,
            offers.user_id,
            offers.offer_type,
            offers.offered_book_id
        FROM offers
        JOIN books ON offers.book_id = books.id
        WHERE offers.id = ?
        AND books.user_id = ?
        AND offers.status = 'pending'
        """,
        [offer_id, user_id]
    )


def reject_offer(offer_id):
    execute(
        "UPDATE offers SET status = 'rejected' WHERE id = ?",
        [offer_id]
    )


def validate_offered_book(book_id, user_id):
    return query(
        """
        SELECT id FROM books
        WHERE id = ?
        AND user_id = ?
        AND status = 'available'
        """,
        [book_id, user_id]
    )


def accept_purchase_offer(offer_id, book_id):
    execute_transaction([
        (
            "UPDATE offers SET status = 'accepted' WHERE id = ?",
            [offer_id]
        ),
        (
            "UPDATE books SET status = 'sold' WHERE id = ?",
            [book_id]
        ),
        (
            """
            UPDATE offers
            SET status = 'rejected'
            WHERE book_id = ?
            AND id != ?
            AND status = 'pending'
            """,
            [book_id, offer_id]
        )
    ])


def accept_exchange_offer(
    offer_id,
    book_id,
    buyer_id,
    seller_id,
    offered_book_id
):
    execute_transaction([
        (
            "UPDATE books SET user_id = ?, status = 'sold' WHERE id = ?",
            [buyer_id, book_id]
        ),
        (
            "UPDATE books SET user_id = ?, status = 'sold' WHERE id = ?",
            [seller_id, offered_book_id]
        ),
        (
            "UPDATE offers SET status = 'accepted' WHERE id = ?",
            [offer_id]
        ),
        (
            """
            UPDATE offers
            SET status = 'rejected'
            WHERE book_id = ?
            AND id != ?
            AND status = 'pending'
            """,
            [book_id, offer_id]
        ),
        (
            """
            UPDATE offers
            SET status = 'rejected'
            WHERE book_id = ?
            AND status = 'pending'
            """,
            [offered_book_id]
        )
    ])

def delete_user_book(book_id, user_id):
    book = query(
        "SELECT id FROM books WHERE id = ? AND user_id = ?",
        [book_id, user_id]
    )

    if not book:
        return False

    execute_transaction([
        (
            "DELETE FROM offers WHERE book_id = ? OR offered_book_id = ?",
            [book_id, book_id]
        ),
        (
            "DELETE FROM book_genres WHERE book_id = ?",
            [book_id]
        ),
        (
            "DELETE FROM book_languages WHERE book_id = ?",
            [book_id]
        ),
        (
            "DELETE FROM book_formats WHERE book_id = ?",
            [book_id]
        ),
        (
            "DELETE FROM books WHERE id = ? AND user_id = ?",
            [book_id, user_id]
        )
    ])

    return True

def get_book_count():
    books = query("SELECT COUNT(*) AS count FROM books")
    return books[0]["count"]

def get_user_profile(user_id):
    return query(
        """
        SELECT id, username, created_at
        FROM users
        WHERE id = ?
        """,
        [user_id]
    )


def get_user_profile_stats(user_id):
    return query(
        """
        SELECT
            COUNT(*) AS total_books,
            SUM(CASE WHEN status = 'available' THEN 1 ELSE 0 END) AS available_books,
            SUM(CASE WHEN status = 'sold' THEN 1 ELSE 0 END) AS sold_books
        FROM books
        WHERE user_id = ?
        """,
        [user_id]
    )


def get_user_profile_books(user_id):
    return query(
        """
        SELECT
            books.id,
            books.title,
            books.author,
            books.description,
            books.price,
            books.status,
            conditions.name AS condition,

            (
                SELECT GROUP_CONCAT(genres.name, ', ')
                FROM book_genres
                JOIN genres ON book_genres.genre_id = genres.id
                WHERE book_genres.book_id = books.id
            ) AS genres,

            (
                SELECT GROUP_CONCAT(languages.name, ', ')
                FROM book_languages
                JOIN languages ON book_languages.language_id = languages.id
                WHERE book_languages.book_id = books.id
            ) AS languages,

            (
                SELECT GROUP_CONCAT(formats.name, ', ')
                FROM book_formats
                JOIN formats ON book_formats.format_id = formats.id
                WHERE book_formats.book_id = books.id
            ) AS formats

        FROM books
        JOIN conditions ON books.condition_id = conditions.id
        WHERE books.user_id = ?
        ORDER BY books.id DESC
        """,
        [user_id]
    )
