from flask import Flask, render_template, request, redirect, session
from auth import auth
from database import create_tables, get_connection
from recommendations import recommend, search_movies, fetch_collection, fetch_similar, get_trending_movies, fetch_movie_details
from urllib.parse import unquote

app = Flask(__name__)
app.register_blueprint(auth)

app.secret_key = "change_this_secret_key"

create_tables()


@app.route("/")
def login():

    return render_template("login.html")


@app.route("/signup")
def signup():

    return render_template("signup.html")


@app.route("/dashboard")
def dashboard():

    trending = get_trending_movies()

    return render_template(
        "dashboard.html",
        trending=trending
    )

@app.route("/search", methods=["POST"])
def search():

    query = request.form["movie"]

    movies = search_movies(query)

    return render_template(
        "search_results.html",
        movies=movies
    )

@app.route("/add_to_watchlist/<path:movie>")
def add_to_watchlist(movie):

    movie = unquote(movie)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO watchlist(user_email,movie_title) VALUES(?,?)",
        (session["user"], movie)
    )

    conn.commit()
    conn.close()

    return redirect("/watchlist")

@app.route("/watchlist")
def watchlist():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(

        "SELECT movie_title FROM watchlist WHERE user_email=?",

        (session["user"],)

    )

    movies = cursor.fetchall()

    conn.close()

    return render_template(

        "watchlist.html",

        movies=movies

    )

@app.route("/recommend/<int:movie_id>/<movie_title>")
def recommendation_page(movie_id, movie_title):

    details = fetch_movie_details(movie_id)

    recommendations = recommend(movie_title)

    franchise = fetch_collection(movie_id)

    similar = fetch_similar(movie_id)

    return render_template(

        "results.html",

        movie=details,

        recommendations=recommendations,

        franchise=franchise,

        similar=similar

    )

if __name__ == "__main__":
    app.run(debug=True)

