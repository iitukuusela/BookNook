
from flask import Flask, render_template, request, redirect, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
import db
import secrets

app = Flask(__name__)
app.secret_key = "booknook-secret-key"



@app.context_processor
def inject_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)

    return {"csrf_token": session["csrf_token"]}

@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("csrf_token")
        submitted_token = request.form.get("csrf_token")

        if not token or not submitted_token or not secrets.compare_digest(token, submitted_token):
            abort(403)



@app.route("/")
def index():
    books = db.query(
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

    return render_template("index.html", books=books)



@app.route("/test")
def test():
    books = db.query("SELECT * FROM books")
    return f"Kirjoja tietokannassa: {len(books)}"


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if len(username) < 3 or len(username) > 30:
            return render_template(
                "register.html",
                error="Käyttäjätunnuksen tulee olla 3–30 merkkiä pitkä."
            )

        if len(password) < 8 or len(password) > 128:
            return render_template(
                "register.html",
                error="Salasanan tulee olla vähintään 8 merkkiä pitkä."
            )

        existing_user = db.query(
            "SELECT id FROM users WHERE username = ?",
            [username]
        )

        if existing_user:
            return render_template(
                "register.html",
                error="Käyttäjätunnus on jo käytössä."
            )

        password_hash = generate_password_hash(password)

        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            [username, password_hash]
        )

        flash("Rekisteröityminen onnistui! Voit nyt kirjautua sisään.")

        return redirect("/")

    return render_template("register.html")




@app.route("/add_book", methods=["GET", "POST"])
def add_book():
    if "user_id" not in session:
        return redirect("/login")

    conditions = db.query("SELECT * FROM conditions")
    genres = db.query("SELECT * FROM genres")
    languages = db.query("SELECT * FROM languages")
    formats = db.query("SELECT * FROM formats")

    def show_form(error=None):
        return render_template(
            "add_book.html",
            conditions=conditions,
            genres=genres,
            languages=languages,
            formats=formats,
            selected_genres=request.form.getlist("genres"),
            selected_languages=request.form.getlist("languages"),
            selected_formats=request.form.getlist("formats"),
            error=error
        )

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "").strip()
        condition_id = request.form.get("condition_id", "")

        selected_genres = request.form.getlist("genres")
        selected_languages = request.form.getlist("languages")
        selected_formats = request.form.getlist("formats")

        if not title or len(title) > 100:
            return show_form("Otsikko ei saa olla tyhjä tai yli 100 merkkiä pitkä.")

        if not author or len(author) > 100:
            return show_form("Kirjailijan nimi ei saa olla tyhjä tai yli 100 merkkiä pitkä.")

        if len(description) > 1000:
            return show_form("Kuvaus saa olla enintään 1000 merkkiä pitkä.")

        try:
            price = float(price)
        except ValueError:
            return show_form("Anna hinnaksi kelvollinen numero.")

        if not 0 <= price < float("inf") or round(price, 2) != price:
            return show_form("Hinnan tulee olla vähintään 0 € ja sisältää enintään kaksi desimaalia.")

        valid_condition = db.query(
            "SELECT id FROM conditions WHERE id = ?",
            [condition_id]
        )

        if not valid_condition:
            return show_form("Valitse kelvollinen kuntoluokitus.")

        if not selected_genres and not selected_languages and not selected_formats:
            return show_form("Valitse vähintään yksi luokittelu.")

        selections = [
            ("genres", selected_genres),
            ("languages", selected_languages),
            ("formats", selected_formats)
        ]

        for table, selected_ids in selections:
            if selected_ids:
                placeholders = ",".join("?" for _ in selected_ids)
                valid_ids = db.query(
                    f"SELECT id FROM {table} WHERE id IN ({placeholders})",
                    selected_ids
                )

                if len(valid_ids) != len(set(selected_ids)):
                    return show_form("Valitse vain kelvollisia luokitteluvaihtoehtoja.")

        db.execute(
            """
            INSERT INTO books
            (user_id, title, author, description, price, condition_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                session["user_id"],
                title,
                author,
                description,
                price,
                condition_id
            ]
        )

        book_id = db.last_insert_id()

        for genre_id in selected_genres:
            db.execute(
                "INSERT INTO book_genres (book_id, genre_id) VALUES (?, ?)",
                [book_id, genre_id]
            )

        for language_id in selected_languages:
            db.execute(
                "INSERT INTO book_languages (book_id, language_id) VALUES (?, ?)",
                [book_id, language_id]
            )

        for format_id in selected_formats:
            db.execute(
                "INSERT INTO book_formats (book_id, format_id) VALUES (?, ?)",
                [book_id, format_id]
            )

        return redirect("/")

    return show_form()





@app.route("/books")
def books():
    search = request.args.get("search", "")

    books = db.query(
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

    return render_template("books.html", books=books, search=search)


@app.route("/make_offer/<int:book_id>", methods=["GET", "POST"])
def make_offer(book_id):
    if "user_id" not in session:
        return redirect("/login")

    book = db.query(
        """
        SELECT books.*, users.username
        FROM books
        JOIN users ON books.user_id = users.id
        WHERE books.id = ? AND books.status = 'available'
        """,
        [book_id]
    )

    if not book:
        return "Kirjaa ei löytynyt."

    if book[0]["user_id"] == session["user_id"]:
        return "Et voi tehdä tarjousta omasta kirjastasi."

    own_books = db.query(
        """
        SELECT id, title, author
        FROM books
        WHERE user_id = ? AND status = 'available'
        """,
        [session["user_id"]]
    )

    if request.method == "POST":
        offer_type = request.form.get("offer_type")
        offered_price = request.form.get("offered_price", "").strip()
        offered_book_id = request.form.get("offered_book_id", "")

        if offer_type == "purchase":
            try:
                offered_price = float(offered_price)
            except ValueError:
                offered_price = -1

            if not 0 <= offered_price < float("inf") or round(offered_price, 2) != offered_price:
                return render_template(
                    "make_offer.html",
                    book=book[0],
                    own_books=own_books,
                    error="Anna kelvollinen tarjoushinta."
                )

            db.execute(
                """
                INSERT INTO offers
                (book_id, user_id, offer_type, offered_price)
                VALUES (?, ?, 'purchase', ?)
                """,
                [book_id, session["user_id"], offered_price]
            )

        elif offer_type == "exchange":
            valid_book = db.query(
                """
                SELECT id FROM books
                WHERE id = ? AND user_id = ? AND status = 'available'
                """,
                [offered_book_id, session["user_id"]]
            )

            if not valid_book:
                return render_template(
                    "make_offer.html",
                    book=book[0],
                    own_books=own_books,
                    error="Valitse oma myynnissä oleva kirjasi vaihtoon."
                )

            db.execute(
                """
                INSERT INTO offers
                (book_id, user_id, offer_type, offered_book_id)
                VALUES (?, ?, 'exchange', ?)
                """,
                [book_id, session["user_id"], offered_book_id]
            )

        else:
            return render_template(
                "make_offer.html",
                book=book[0],
                own_books=own_books,
                error="Valitse kelvollinen tarjoustyyppi."
            )

        return redirect("/books")

    return render_template(
        "make_offer.html",
        book=book[0],
        own_books=own_books
    )




@app.route("/my_books")
def my_books():
    if "user_id" not in session:
        return redirect("/login")

    books = db.query(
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
        [session["user_id"]]
    )

    return render_template("my_books.html", books=books)




    books = db.query(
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



@app.route("/offers")
def offers():
    if "user_id" not in session:
        return redirect("/login")

    offers = db.query(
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
        [session["user_id"]]
    )

    return render_template("offers.html", offers=offers)

@app.route("/my_offers")
def my_offers():
    if "user_id" not in session:
        return redirect("/login")

    offers = db.query(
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
        [session["user_id"]]
    )

    return render_template("my_offers.html", offers=offers)




@app.route("/update_offer/<int:offer_id>", methods=["POST"])
def update_offer(offer_id):
    if "user_id" not in session:
        return redirect("/login")

    action = request.form.get("action")

    if action not in ["accept", "reject"]:
        return "Virheellinen toiminto."

    offer = db.query(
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
        [offer_id, session["user_id"]]
    )

    if not offer:
        return "Tarjousta ei löytynyt."

    book_id = offer[0]["book_id"]
    buyer_id = offer[0]["user_id"]
    offer_type = offer[0]["offer_type"]
    offered_book_id = offer[0]["offered_book_id"]

    if action == "reject":
        db.execute(
            "UPDATE offers SET status = 'rejected' WHERE id = ?",
            [offer_id]
        )
        return redirect("/offers")

    if offer_type == "purchase":
        db.execute_transaction([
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

    elif offer_type == "exchange":
        offered_book = db.query(
            """
            SELECT id FROM books
            WHERE id = ?
            AND user_id = ?
            AND status = 'available'
            """,
            [offered_book_id, buyer_id]
        )

        if not offered_book:
            return "Vaihdossa tarjottu kirja ei ole enää saatavilla."

        db.execute_transaction([
            (
                "UPDATE books SET user_id = ?, status = 'sold' WHERE id = ?",
                [buyer_id, book_id]
            ),
            (
                "UPDATE books SET user_id = ?, status = 'sold' WHERE id = ?",
                [session["user_id"], offered_book_id]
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

    return redirect("/offers")




@app.route("/edit_book/<int:book_id>", methods=["GET", "POST"])
def edit_book(book_id):
    if "user_id" not in session:
        return redirect("/login")

    book = db.query(
        "SELECT * FROM books WHERE id = ? AND user_id = ?",
        [book_id, session["user_id"]]
    )

    if not book:
        return "Kirjaa ei löytynyt tai se ei kuulu sinulle."

    conditions = db.query("SELECT * FROM conditions")
    genres = db.query("SELECT * FROM genres")
    languages = db.query("SELECT * FROM languages")
    formats = db.query("SELECT * FROM formats")

    # Haetaan kirjan nykyiset luokittelut
    selected_genres = [
        str(row["genre_id"]) for row in db.query(
            "SELECT genre_id FROM book_genres WHERE book_id = ?",
            [book_id]
        )
    ]

    selected_languages = [
        str(row["language_id"]) for row in db.query(
            "SELECT language_id FROM book_languages WHERE book_id = ?",
            [book_id]
        )
    ]

    selected_formats = [
        str(row["format_id"]) for row in db.query(
            "SELECT format_id FROM book_formats WHERE book_id = ?",
            [book_id]
        )
    ]

    def show_form(error=None):
        return render_template(
            "edit_book.html",
            book=book[0],
            conditions=conditions,
            genres=genres,
            languages=languages,
            formats=formats,
            selected_genres=selected_genres,
            selected_languages=selected_languages,
            selected_formats=selected_formats,
            error=error
        )

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "").strip()
        condition_id = request.form.get("condition_id", "")

        selected_genres = request.form.getlist("genres")
        selected_languages = request.form.getlist("languages")
        selected_formats = request.form.getlist("formats")

        if not title or len(title) > 100:
            return show_form("Otsikko ei saa olla tyhjä tai yli 100 merkkiä pitkä.")

        if not author or len(author) > 100:
            return show_form("Kirjailijan nimi ei saa olla tyhjä tai yli 100 merkkiä pitkä.")

        if len(description) > 1000:
            return show_form("Kuvaus saa olla enintään 1000 merkkiä pitkä.")

        try:
            price = float(price)
        except ValueError:
            return show_form("Anna hinnaksi kelvollinen numero.")

        if not 0 <= price < float("inf") or round(price, 2) != price:
            return show_form("Hinnan tulee olla vähintään 0 € ja sisältää enintään kaksi desimaalia.")

        valid_condition = db.query(
            "SELECT id FROM conditions WHERE id = ?",
            [condition_id]
        )

        if not valid_condition:
            return show_form("Valitse kelvollinen kuntoluokitus.")

        if not selected_genres and not selected_languages and not selected_formats:
            return show_form("Valitse vähintään yksi luokittelu.")

        selections = [
            ("genres", selected_genres),
            ("languages", selected_languages),
            ("formats", selected_formats)
        ]

        for table, selected_ids in selections:
            if selected_ids:
                placeholders = ",".join("?" for _ in selected_ids)
                valid_ids = db.query(
                    f"SELECT id FROM {table} WHERE id IN ({placeholders})",
                    selected_ids
                )

                if len(valid_ids) != len(set(selected_ids)):
                    return show_form("Valitse vain kelvollisia luokitteluvaihtoehtoja.")

        # Päivitetään kirjan perustiedot
        db.execute(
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
                session["user_id"]
            ]
        )

        # Poistetaan vanhat luokittelut
        db.execute("DELETE FROM book_genres WHERE book_id = ?", [book_id])
        db.execute("DELETE FROM book_languages WHERE book_id = ?", [book_id])
        db.execute("DELETE FROM book_formats WHERE book_id = ?", [book_id])

        # Tallennetaan uudet luokittelut
        for genre_id in selected_genres:
            db.execute(
                "INSERT INTO book_genres (book_id, genre_id) VALUES (?, ?)",
                [book_id, genre_id]
            )

        for language_id in selected_languages:
            db.execute(
                "INSERT INTO book_languages (book_id, language_id) VALUES (?, ?)",
                [book_id, language_id]
            )

        for format_id in selected_formats:
            db.execute(
                "INSERT INTO book_formats (book_id, format_id) VALUES (?, ?)",
                [book_id, format_id]
            )

        return redirect("/my_books")

    return show_form()


@app.route("/delete_book/<int:book_id>", methods=["POST"])
def delete_book(book_id):
    if "user_id" not in session:
        return redirect("/login")

    db.execute(
        "DELETE FROM books WHERE id = ? AND user_id = ?",
        [book_id, session["user_id"]]
    )

    return redirect("/my_books")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect("/")


    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = db.query(
            "SELECT * FROM users WHERE username = ?",
            [username]
        )

        if user and check_password_hash(user[0]["password_hash"], password):
            session["user_id"] = user[0]["id"]
            session["username"] = user[0]["username"]

            return redirect("/")

        return render_template(
            "login.html",
            error="Virheellinen käyttäjätunnus tai salasana."
        )

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, port=5001)
