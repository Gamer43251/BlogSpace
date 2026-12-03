
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
import logging
import sqlite3


app = Flask(__name__)
app.secret_key = "blogspace-development-secret"
log_handler = logging.FileHandler("blogspace.log")
log_handler.setLevel(logging.INFO)

log_format = logging.Formatter(
    "%(asctime)s %(levelname)s: %(message)s"
)

log_handler.setFormatter(log_format)

app.logger.addHandler(log_handler)
app.logger.setLevel(logging.INFO)

failed_login_attempts = {}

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

            app.logger.info("New account registered: %s", username)

            flash("Account created successfully! You can now log in.")
            return redirect(url_for("home"))

        except sqlite3.IntegrityError:
            app.logger.warning("Registration failed: username already exists (%s)", username)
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

                app.logger.info("Successful login: %s", username)
                failed_login_attempts.pop(username, None)
                flash("You have successfully logged in!")
                return redirect(url_for("dashboard"))

            failed_login_attempts[username] = failed_login_attempts.get(username, 0) + 1

            app.logger.warning(
                "Failed login attempt for %s. Total failures: %s",
                username,
                failed_login_attempts[username]
            )

            if failed_login_attempts[username] == 5:
                app.logger.error(
                    "Monitoring alert: 5 or more failed login attempts for %s",
                    username
                )
            flash("Invalid username or password.")

        finally:
            connection.close()

    return render_template("login.html")


@app.route("/logout")
def logout():
    username = session.get("username", "Unknown user")

    app.logger.info("User logged out: %s", username)

    session.clear()
    flash("You have successfully logged out.")
    return redirect(url_for("login"))



@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please log in to access your dashboard.")
        return redirect(url_for("login"))

    search_query = request.args.get("search", "").strip()

    connection = get_db_connection()

    try:
        if search_query:
            posts = connection.execute(
                """
                SELECT * FROM Posts
                WHERE User_ID = ?
                AND (Post_Title || ' ' || Post_Content) LIKE ?
                ORDER BY Post_ID DESC
                """,
                (session["user_id"], f"%{search_query}%")
            ).fetchall()
        else:
            posts = connection.execute(
                """
                SELECT * FROM Posts
                WHERE User_ID = ?
                ORDER BY Post_ID DESC
                """,
                (session["user_id"],)
            ).fetchall()
    finally:
        connection.close()

    return render_template(
        "dashboard.html",
        posts=posts,
        search_query=search_query
    )


@app.route("/create-post", methods=["GET", "POST"])
def create_post():
    if "user_id" not in session:
        flash("Please log in to create a post.")
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        body = request.form["body"]

        connection = get_db_connection()

        try:
            connection.execute(
                """INSERT INTO Posts (User_ID, Post_Title, Post_Content)
                   VALUES (?, ?, ?)""",
                (session["user_id"], title, body)
            )
            connection.commit()

            flash("Blog post created successfully!")
            return redirect(url_for("dashboard"))

        finally:
            connection.close()

    return render_template("create_post.html")


@app.route("/post/<int:post_id>")
def view_post(post_id):
    if "user_id" not in session:
        flash("Please log in to view blog posts.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        post = connection.execute(
            """SELECT * FROM Posts
               WHERE Post_ID = ? AND User_ID = ?""",
            (post_id, session["user_id"])
        ).fetchone()

    finally:
        connection.close()

    if post is None:
        flash("Blog post not found.")
        return redirect(url_for("dashboard"))

    return render_template("view_post.html", post=post)


@app.route("/edit-post/<int:post_id>", methods=["GET", "POST"])
def edit_post(post_id):
    if "user_id" not in session:
        flash("Please log in to edit blog posts.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        post = connection.execute(
            """SELECT * FROM Posts
               WHERE Post_ID = ? AND User_ID = ?""",
            (post_id, session["user_id"])
        ).fetchone()

        if post is None:
            flash("Blog post not found.")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            title = request.form["title"]
            body = request.form["body"]

            connection.execute(
                """UPDATE Posts
                   SET Post_Title = ?, Post_Content = ?
                   WHERE Post_ID = ? AND User_ID = ?""",
                (title, body, post_id, session["user_id"])
            )
            connection.commit()

            flash("Blog post updated successfully!")
            return redirect(url_for("dashboard"))

    finally:
        connection.close()

    return render_template("edit_post.html", post=post)


@app.route("/delete-post/<int:post_id>", methods=["POST"])
def delete_post(post_id):
    if "user_id" not in session:
        flash("Please log in to delete blog posts.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        connection.execute(
            """DELETE FROM Posts
               WHERE Post_ID = ? AND User_ID = ?""",
            (post_id, session["user_id"])
        )
        connection.commit()

        flash("Blog post deleted successfully!")

    finally:
        connection.close()

    return redirect(url_for("dashboard"))

@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    response.headers["Content-Security-Policy"] = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'"
    )

    return response

if __name__ == '__main__':
    app.run(debug=True)