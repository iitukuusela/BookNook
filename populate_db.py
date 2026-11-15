import sqlite3

connection = sqlite3.connect("database.db")

conditions = [
    ("Uusi",),
    ("Hyvä",),
    ("Tyydyttävä",),
    ("Heikko",)
]

connection.executemany(
    "INSERT INTO conditions (name) VALUES (?)",
    conditions
)

connection.commit()
connection.close()

print("Kuntoluokitukset lisätty!")

