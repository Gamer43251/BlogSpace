
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "blogspace-development-secret"
init_db()

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        connection = get_db_connection()

        try:
            connection.execute(
                "INSERT INTO Users (Username, Password_Hash) VALUES (?, ?)",
                (username, generate_password_hash(password))
            )
            connection.commit()
            flash("Account created successfully! You can now log in.")
            return redirect(url_for("home"))

        except sqlite3.IntegrityError:
            flash("That username is already taken.")

        finally:
            connection.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        connection = get_db_connection()

        try:
            user = connection.execute(
                "SELECT * FROM Users WHERE Username = ?",
                (username,)
            ).fetchone()

            if user and check_password_hash(user["Password_Hash"], password):
                session["user_id"] = user["User_ID"]
                session["username"] = user["Username"]

                flash("You have successfully logged in!")
                return redirect(url_for("home"))

            flash("Invalid username or password.")

        finally:
            connection.close()

    return render_template("login.html")


@app.route('/')
def home():
    return "<h1>Welcome to BlogSpace</h1?<p> Your Blogging Application is running!</p>"

if __name__ == '__main__':
    app.run(debug=True)