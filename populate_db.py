
import sqlite3

connection = sqlite3.connect("database.db")

conditions = [
    ("Uusi",),
    ("Hyvä",),
    ("Tyydyttävä",),
    ("Heikko",)
]

try:
    connection.executemany(
        "INSERT OR IGNORE INTO conditions (name) VALUES (?)",
        conditions
    )

    connection.commit()
    print("Kuntoluokitukset lisätty tai ne olivat jo olemassa.")

except sqlite3.Error as error:
    connection.rollback()
    print("Luokittelutietojen lisääminen epäonnistui:", error)

finally:
    connection.close()
