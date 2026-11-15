import sqlite3
from flask import g


def get_connection():
    connection = sqlite3.connect("database.db")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def execute(sql, params=None):
    connection = get_connection()
    cursor = connection.execute(sql, params or ())
    connection.commit()

    g.last_insert_id = cursor.lastrowid

    connection.close()


def last_insert_id():
    return g.last_insert_id


def query(sql, params=None):
    connection = get_connection()
    results = connection.execute(sql, params or ()).fetchall()
    connection.close()

    return results

