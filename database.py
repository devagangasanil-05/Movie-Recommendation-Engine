import sqlite3

DATABASE = "users.db"

def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""

    CREATE TABLE IF NOT EXISTS users(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT NOT NULL,

        email TEXT UNIQUE NOT NULL,

        password TEXT NOT NULL

    )

    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS watchlist(

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_email TEXT NOT NULL,

    movie_title TEXT NOT NULL

    )
    """)

    conn.commit()

    conn.close()