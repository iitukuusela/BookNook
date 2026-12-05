
import sqlite3

connection = sqlite3.connect("database.db")

try:
    with open("schema.sql", "r", encoding="utf-8") as file:
        connection.executescript(file.read())

    print("Tietokanta alustettu onnistuneesti!")

except sqlite3.Error as error:
    connection.rollback()
    print("Tietokannan alustaminen epäonnistui:", error)

finally:
    connection.close()
