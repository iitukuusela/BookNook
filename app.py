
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
