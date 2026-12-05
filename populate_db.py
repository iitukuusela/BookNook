
import sqlite3

connection = sqlite3.connect("database.db")

conditions = [
    ("Uusi",),
    ("Hyvä",),
    ("Tyydyttävä",),
    ("Heikko",)
]

genres = [
    ("Fantasia",),
    ("Romantiikka",),
    ("Jännitys",),
    ("Dekkarit",),
    ("Scifi",),
    ("Tietokirjat",),
    ("Elämäkerrat",),
    ("Lastenkirjat",)
]

languages = [
    ("Suomi",),
    ("Englanti",),
    ("Ruotsi",),
    ("Saksa",),
    ("Ranska",)
]

formats = [
    ("Kovakantinen",),
    ("Pokkari",),
    ("E-kirja",),
    ("Äänikirja",)
]

try:
    connection.executemany(
        "INSERT OR IGNORE INTO conditions (name) VALUES (?)",
        conditions
    )

    connection.executemany(
        "INSERT OR IGNORE INTO genres (name) VALUES (?)",
        genres
    )

    connection.executemany(
        "INSERT OR IGNORE INTO languages (name) VALUES (?)",
        languages
    )

    connection.executemany(
        "INSERT OR IGNORE INTO formats (name) VALUES (?)",
        formats
    )

    connection.commit()
    print("Luokittelutiedot lisätty tai ne olivat jo olemassa.")

except sqlite3.Error as error:
    connection.rollback()
    print("Luokittelutietojen lisääminen epäonnistui:", error)

finally:
    connection.close()

