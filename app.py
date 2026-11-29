
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import db

app = Flask(__name__)
app.secret_key = "booknook-secret-key"


@app.route("/")
def index():
    books = db.query(
        """
        SELECT books.id, books.user_id, books.title, books.author,
               books.description, books.price,
               conditions.name AS condition,
               users.username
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

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "").strip()
        condition_id = request.form.get("condition_id", "")

        if not title or len(title) > 100:
            return render_template(
                "add_book.html",
                conditions=conditions,
                error="Otsikko ei saa olla tyhjä tai yli 100 merkkiä pitkä."
            )

        if not author or len(author) > 100:
            return render_template(
                "add_book.html",
                conditions=conditions,
                error="Kirjailijan nimi ei saa olla tyhjä tai yli 100 merkkiä pitkä."
            )

        if len(description) > 1000:
            return render_template(
                "add_book.html",
                conditions=conditions,
                error="Kuvaus saa olla enintään 1000 merkkiä pitkä."
            )

        try:
            price = float(price)
        except ValueError:
            return render_template(
                "add_book.html",
                conditions=conditions,
                error="Anna hinnaksi kelvollinen numero."
            )

        if not 0 <= price < float("inf") or round(price, 2) != price:
            return render_template(
                "add_book.html",
                conditions=conditions,
                error="Hinnan tulee olla vähintään 0 € ja sisältää enintään kaksi desimaalia."
            )

        valid_condition = db.query(
            "SELECT id FROM conditions WHERE id = ?",
            [condition_id]
        )

        if not valid_condition:
            return render_template(
                "add_book.html",
                conditions=conditions,
                error="Valitse kelvollinen kuntoluokitus."
            )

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

        return redirect("/")

    return render_template("add_book.html", conditions=conditions)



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
            users.username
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
            conditions.name AS condition
        FROM books
        JOIN conditions ON books.condition_id = conditions.id
        WHERE books.user_id = ?
        ORDER BY books.id DESC
        """,
        [session["user_id"]]
    )

    return render_template("my_books.html", books=books)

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
        SELECT offers.id, offers.book_id, offers.offer_type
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
    offer_type = offer[0]["offer_type"]

    if action == "accept":
        db.execute(
            "UPDATE offers SET status = 'accepted' WHERE id = ?",
            [offer_id]
        )

        if offer_type == "purchase":
            db.execute(
                "UPDATE books SET status = 'sold' WHERE id = ?",
                [book_id]
            )

            db.execute(
                """
                UPDATE offers
                SET status = 'rejected'
                WHERE book_id = ?
                AND id != ?
                AND status = 'pending'
                """,
                [book_id, offer_id]
            )

    else:
        db.execute(
            "UPDATE offers SET status = 'rejected' WHERE id = ?",
            [offer_id]
        )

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

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "").strip()
        condition_id = request.form.get("condition_id", "")

        if not title or len(title) > 100:
            return render_template(
                "edit_book.html",
                book=book[0],
                conditions=conditions,
                error="Otsikko ei saa olla tyhjä tai yli 100 merkkiä pitkä."
            )

        if not author or len(author) > 100:
            return render_template(
                "edit_book.html",
                book=book[0],
                conditions=conditions,
                error="Kirjailijan nimi ei saa olla tyhjä tai yli 100 merkkiä pitkä."
            )

        if len(description) > 1000:
            return render_template(
                "edit_book.html",
                book=book[0],
                conditions=conditions,
                error="Kuvaus saa olla enintään 1000 merkkiä pitkä."
            )

        try:
            price = float(price)
        except ValueError:
            return render_template(
                "edit_book.html",
                book=book[0],
                conditions=conditions,
                error="Anna hinnaksi kelvollinen numero."
            )

        if not 0 <= price < float("inf") or round(price, 2) != price:
            return render_template(
                "edit_book.html",
                book=book[0],
                conditions=conditions,
                error="Hinnan tulee olla vähintään 0 € ja sisältää enintään kaksi desimaalia."
            )

        valid_condition = db.query(
            "SELECT id FROM conditions WHERE id = ?",
            [condition_id]
        )

        if not valid_condition:
            return render_template(
                "edit_book.html",
                book=book[0],
                conditions=conditions,
                error="Valitse kelvollinen kuntoluokitus."
            )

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

        return redirect("/my_books")

    return render_template(
        "edit_book.html",
        book=book[0],
        conditions=conditions
    )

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


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, port=5001)
