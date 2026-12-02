import sqlite3

DATABASE_NAME = "blogspace.db"

def get_db_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            User_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Username VARCHAR(50) NOT NULL UNIQUE,
            Password_Hash VARCHAR(255) NOT NULL
            )
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS Posts (
            Post_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            User_ID INTEGER NOT NULL,
            Post_Title VARCHAR(255) NOT NULL,
            Post_Content TEXT NOT NULL,
            FOREIGN KEY (User_ID) REFERENCES Users(User_ID)
            )
        """)

    connection.commit()
    connection.close()

 