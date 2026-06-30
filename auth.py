from flask import Blueprint, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_connection

auth = Blueprint("auth", __name__)
@auth.route("/register", methods=["POST"])
def register():

    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    confirm = request.form["confirm_password"]

    if password != confirm:

        flash("Passwords do not match.")

        return redirect("/signup")

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email=?",
        (email,)
    )

    user = cursor.fetchone()

    if user:

        flash("Email already exists.")

        conn.close()

        return redirect("/signup")

    hashed = generate_password_hash(password)

    cursor.execute(

        "INSERT INTO users(name,email,password) VALUES(?,?,?)",

        (name,email,hashed)

    )

    conn.commit()

    conn.close()

    flash("Account created successfully!")

    return redirect("/")

@auth.route("/login", methods=["POST"])
def login():

    email = request.form["email"]

    password = request.form["password"]

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(

        "SELECT * FROM users WHERE email=?",

        (email,)

    )

    user = cursor.fetchone()

    conn.close()

    if user and check_password_hash(user["password"], password):

        session["user"] = user["email"]
        session["name"] = user["name"]

        return redirect("/dashboard")

    flash("Invalid email or password.")

    return redirect("/")

@auth.route("/logout")
def logout():

    session.clear()

    return redirect("/")