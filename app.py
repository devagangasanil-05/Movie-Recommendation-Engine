from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
from recommendations import (
    recommend, 
    search_movies, 
    fetch_collection, 
    fetch_similar, 
    get_trending_movies, 
    fetch_movie_details,
    advanced_hybrid_recommend,
    log_user_interaction,
    get_movie_id
)

app = Flask(__name__)
app.secret_key = "your_secret_key_here"  # Change this to a secure key for production

# -------------------- DATABASE SETUP --------------------
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Users table for proper authentication
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Watchlist table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            movie_title TEXT,
            movie_id INTEGER
        )
    ''')
    
    # Explicit Ratings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            movie_id INTEGER,
            rating INTEGER,
            UNIQUE(user_email, movie_id)
        )
    ''')
    
    # Implicit Interactions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            movie_id INTEGER,
            time_spent REAL,
            total_duration REAL,
            rewinds INTEGER,
            implicit_score REAL
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

# -------------------- ROUTES --------------------

@app.route("/")
def home():
    if "user_email" not in session:
        return redirect(url_for("login"))
    
    user_email = session.get("user_email")
    user_name = session.get("name", "User")
    trending_movies = get_trending_movies()
    
    return render_template(
        "dashboard.html", 
        trending=trending_movies, 
        user_email=user_email,
        user_name=user_name
    )


@app.route("/search", methods=["GET", "POST"])
def search():
    if "user_email" not in session:
        return redirect(url_for("login"))
        
    if request.method == "POST":
        query = request.form.get("query", "").strip()
    else:
        query = request.args.get("query", "").strip()
        
    print(f"--- DEBUG SEARCH QUERY: '{query}' ---")
    movies = search_movies(query)
    print(f"--- DEBUG MOVIES RETURNED: {len(movies)} items ---")
    
    return render_template("search_results.html", movies=movies, query=query)


@app.route("/recommend/<int:movie_id>/<movie_title>")
def recommendation_page(movie_id, movie_title):
    if "user_email" not in session:
        return redirect(url_for("login"))

    # Get current logged-in user's email from session
    user_email = session.get('user_email')

    # Fetch movie details with safe fallback
    details = fetch_movie_details(movie_id, movie_title)

    # Use your advanced hybrid recommendation engine
    recommendations = advanced_hybrid_recommend(movie_title, user_email)

    franchise = fetch_collection(movie_id)
    similar = fetch_similar(movie_id)

    return render_template(
        "results.html",
        movie=details,
        recommendations=recommendations,
        franchise=franchise,
        similar=similar
    )


@app.route("/rate_movie", methods=["POST"])
def rate_movie():
    if 'user_email' not in session:
        return redirect(url_for('login'))
        
    user_email = session['user_email']
    movie_id = request.form.get('movie_id')
    movie_title = request.form.get('movie_title')
    rating = request.form.get('rating')
    
    if movie_id and rating:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO ratings (user_email, movie_id, rating)
            VALUES (?, ?, ?)
            ON CONFLICT(user_email, movie_id) 
            DO UPDATE SET rating = excluded.rating
        ''', (user_email, movie_id, int(rating)))
        conn.commit()
        conn.close()
        
    return redirect(f'/recommend/{movie_id}/{movie_title}')

@app.route("/dashboard")
def dashboard():
    return redirect(url_for("home"))

@app.route("/log_interaction", methods=["POST"])
def log_interaction():
    if 'user_email' not in session:
        return '', 204
        
    data = request.get_json(silent=True)
    if not data:
        return '', 400
        
    user_email = session['user_email']
    movie_id = data.get('movie_id')
    time_spent = float(data.get('time_spent', 0))
    total_duration = float(data.get('total_duration', 120))
    rewinds = int(data.get('rewinds', 0))
    
    # Call your implicit score function from recommendations.py
    log_user_interaction(user_email, movie_id, time_spent, total_duration, rewinds)
    
    return '', 204

@app.route("/watchlist")
def watchlist():
    if "user_email" not in session:
        return redirect(url_for("login"))
        
    user_email = session["user_email"]
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT movie_id, movie_title FROM watchlist WHERE user_email = ?", (user_email,))
    user_watchlist_items = cursor.fetchall()
    conn.close()
    
    # Fetch detail objects for rendering
    watchlist_movies = []
    for item in user_watchlist_items:
        m_id, m_title = item[0], item[1]
        details = fetch_movie_details(m_id, m_title)
        if details:
            watchlist_movies.append(details)
            
    return render_template("watchlist.html", movies=watchlist_movies)

@app.route("/add_to_watchlist/<path:movie_title>")
def add_to_watchlist(movie_title):
    if 'user_email' not in session:
        return redirect(url_for('login'))
        
    user_email = session['user_email']
    movie_id = get_movie_id(movie_title)
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    # Optional check to avoid exact duplicates for the same user
    cursor.execute('''
        SELECT id FROM watchlist WHERE user_email = ? AND movie_id = ?
    ''', (user_email, movie_id))
    existing = cursor.fetchone()
    
    if not existing:
        cursor.execute('''
            INSERT INTO watchlist (user_email, movie_title, movie_id)
            VALUES (?, ?, ?)
        ''', (user_email, movie_title, movie_id))
        conn.commit()
    conn.close()
    
    return redirect(request.referrer or url_for('home'))

@app.route("/remove_from_watchlist/<int:movie_id>")
def remove_from_watchlist(movie_id):
    if "user_email" not in session:
        return redirect(url_for("login"))
        
    user_email = session["user_email"]
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM watchlist WHERE user_email = ? AND movie_id = ?", (user_email, movie_id))
    conn.commit()
    conn.close()
    
    return redirect(url_for("watchlist"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        
        if not name or not email or not password:
            return render_template("register.html", error="All fields are required.")
            
        try:
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", (name, email, password))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Email already registered.")
            
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT name, email FROM users WHERE email = ? AND password = ?", (email, password))
        user = cursor.fetchone()
        conn.close()
        
        # Verify credentials against database records strictly
        if user:
            session['name'] = user[0]
            session['user_email'] = user[1]
            return redirect(url_for('home'))
        else:
            return render_template("login.html", error="Invalid email or password. Please check your credentials.")
            
    return render_template("login.html")


@app.route(" /logout" if False else "/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)