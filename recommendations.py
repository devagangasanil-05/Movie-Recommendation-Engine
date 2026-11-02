import requests
from requests.exceptions import RequestException
from config import TMDB_API_KEY
import pandas as pd
import ast
import sqlite3
from nltk.stem.porter import PorterStemmer
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ps = PorterStemmer()

# Load datasets
movies = pd.read_csv("data/tmdb_5000_movies.csv")
credits = pd.read_csv("data/tmdb_5000_credits.csv")

# Merge datasets
movies = movies.merge(credits, on="title")

# Keep only required columns
movies = movies[['movie_id', 'title', 'overview', 'genres', 'keywords', 'cast', 'crew']]

# Remove missing values
movies.dropna(inplace=True)


# -------------------- FUNCTIONS --------------------

def convert(text):
    L = []
    for i in ast.literal_eval(text):
        L.append(i['name'])
    return L


def convert3(text):
    L = []
    counter = 0

    for i in ast.literal_eval(text):
        if counter != 3:
            L.append(i['name'])
            counter += 1
        else:
            break

    return L


def fetch_director(text):
    L = []

    for i in ast.literal_eval(text):
        if i['job'] == 'Director':
            L.append(i['name'])
            break

    return L


def stem(text):
    y = []

    for i in text.split():
        y.append(ps.stem(i))

    return " ".join(y)


# -------------------- DATA CLEANING --------------------

movies['genres'] = movies['genres'].apply(convert)
movies['keywords'] = movies['keywords'].apply(convert)
movies['cast'] = movies['cast'].apply(convert3)
movies['crew'] = movies['crew'].apply(fetch_director)

movies['overview'] = movies['overview'].apply(lambda x: x.split())

movies['genres'] = movies['genres'].apply(lambda x: [i.replace(" ", "") for i in x])
movies['keywords'] = movies['keywords'].apply(lambda x: [i.replace(" ", "") for i in x])
movies['cast'] = movies['cast'].apply(lambda x: [i.replace(" ", "") for i in x])
movies['crew'] = movies['crew'].apply(lambda x: [i.replace(" ", "") for i in x])

# Create tags column
movies['tags'] = (
    movies['overview']
    + movies['genres']
    + movies['keywords']
    + movies['cast']
    + movies['crew']
)

# New dataframe
new_df = movies[['movie_id', 'title', 'tags']].copy()

new_df['tags'] = new_df['tags'].apply(lambda x: " ".join(x))
new_df['tags'] = new_df['tags'].apply(lambda x: x.lower())
new_df['tags'] = new_df['tags'].apply(stem)

# Vectorization
cv = CountVectorizer(max_features=5000, stop_words='english')

vectors = cv.fit_transform(new_df['tags']).toarray()

# Cosine Similarity
similarity = cosine_similarity(vectors)


# -------------------- MOVIE & API FUNCTIONS --------------------

def fetch_movie_details(movie_id, movie_title=None):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}"
    movie = {}
    
    try:
        response = requests.get(url, params={"api_key": TMDB_API_KEY}, timeout=10)
        if response.status_code == 200:
            movie = response.json()
    except RequestException:
        pass

    poster = ""
    if movie.get("poster_path"):
        poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]
    
    elif movie_title:
        search_url = "https://api.themoviedb.org/3/search/movie"
        try:
            search_resp = requests.get(search_url, params={"api_key": TMDB_API_KEY, "query": movie_title}, timeout=10)
            search_data = search_resp.json()
            results = search_data.get("results", [])
            if results:
                best_match = results[0]
                if best_match.get("poster_path"):
                    poster = "https://image.tmdb.org/t/p/w500" + best_match["poster_path"]
                
                correct_id = best_match.get("id")
                if correct_id:
                    correct_url = f"https://api.themoviedb.org/3/movie/{correct_id}"
                    corr_resp = requests.get(correct_url, params={"api_key": TMDB_API_KEY}, timeout=10)
                    if corr_resp.status_code == 200:
                        movie = corr_resp.json()
        except RequestException:
            pass

    if not movie or "id" not in movie:
        return None

    if not poster and movie.get("poster_path"):
        poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]

    genres = ", ".join([genre["name"] for genre in movie.get("genres", [])])

    trailer = f"https://www.youtube.com/results?search_query={movie.get('title', movie_title)} Official Trailer"

    return {
        "id": movie.get("id", movie_id),
        "title": movie.get("title", movie_title),
        "poster": poster,
        "overview": movie.get("overview", ""),
        "rating": round(movie.get("vote_average", 0), 1),
        "release": movie.get("release_date", ""),
        "runtime": movie.get("runtime", ""),
        "genres": genres,
        "trailer": trailer
    }


def recommend(movie):
    movie = movie.strip()
    if movie not in new_df['title'].values:
        return []

    movie_index = new_df[new_df['title'] == movie].index[0]
    distances = similarity[movie_index]

    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]
    recommendations = []

    for i in movies_list:
        movie_id = new_df.iloc[i[0]].movie_id
        movie_title = new_df.iloc[i[0]].title
        details = fetch_movie_details(movie_id, movie_title)
        if details:
            recommendations.append(details)

    return recommendations


def search_movies(query):
    query = str(query).strip()
    if not query:
        return []

    movies_list = []
    query_lower = query.lower()

    # 1. LOCAL CSV SEARCH
    try:
        results_df = movies[
            movies['title'].astype(str).str.lower().str.contains(query_lower, na=False) |
            movies['cast'].astype(str).str.lower().str.contains(query_lower, na=False) |
            movies['crew'].astype(str).str.lower().str.contains(query_lower, na=False)
        ]

        for _, row in results_df.head(12).iterrows():
            m_id = row['movie_id']
            m_title = row['title']
            details = fetch_movie_details(m_id, m_title)
            if details:
                movies_list.append({
                    "id": details["id"],
                    "title": details["title"],
                    "year": details["release"][:4] if details["release"] else "",
                    "poster": details["poster"] if details["poster"] else "https://placehold.co/500x750?text=No+Poster"
                })
    except Exception as e:
        print(f"[SEARCH ERROR] Local CSV search failed: {e}")

    if movies_list:
        return movies_list

    # 2. TMDB MOVIE TITLE SEARCH
    url = "https://api.themoviedb.org/3/search/movie"
    try:
        resp = requests.get(url, params={"api_key": TMDB_API_KEY, "query": query}, timeout=10)
        if resp.status_code == 200:
            for item in resp.json().get("results", [])[:12]:
                poster = f"https://image.tmdb.org/t/p/w500{item['poster_path']}" if item.get("poster_path") else "https://placehold.co/500x750?text=No+Poster"
                movies_list.append({
                    "id": item["id"],
                    "title": item.get("title", ""),
                    "year": item.get("release_date", "")[:4] if item.get("release_date") else "",
                    "poster": poster
                })
        else:
            print(f"[SEARCH ERROR] TMDB API status code: {resp.status_code}")
    except Exception as e:
        print(f"[SEARCH ERROR] TMDB Movie Request failed: {e}")

    if movies_list:
        return movies_list

    # 3. TMDB PERSON SEARCH (Actors / Directors)
    person_url = "https://api.themoviedb.org/3/search/person"
    try:
        p_resp = requests.get(person_url, params={"api_key": TMDB_API_KEY, "query": query}, timeout=10)
        if p_resp.status_code == 200:
            persons = p_resp.json().get("results", [])
            if persons:
                person_id = persons[0]["id"]
                c_resp = requests.get(f"https://api.themoviedb.org/3/person/{person_id}/movie_credits", params={"api_key": TMDB_API_KEY}, timeout=10)
                if c_resp.status_code == 200:
                    combined = c_resp.json().get("cast", []) + c_resp.json().get("crew", [])
                    seen = set()
                    for item in combined:
                        if item["id"] not in seen and len(movies_list) < 12:
                            seen.add(item["id"])
                            poster = f"https://image.tmdb.org/t/p/w500{item['poster_path']}" if item.get("poster_path") else "https://placehold.co/500x750?text=No+Poster"
                            movies_list.append({
                                "id": item["id"],
                                "title": item.get("title", ""),
                                "year": item.get("release_date", "")[:4] if item.get("release_date") else "",
                                "poster": poster
                            })
    except Exception as e:
        print(f"[SEARCH ERROR] TMDB Person Request failed: {e}")

    return movies_list

def fetch_collection(movie_id):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}"
    try:
        response = requests.get(url, params={"api_key": TMDB_API_KEY}, timeout=10)
        data = response.json()
    except RequestException:
        return []

    if not data.get("belongs_to_collection"):
        return []

    collection_id = data["belongs_to_collection"]["id"]
    coll_url = f"https://api.themoviedb.org/3/collection/{collection_id}"

    try:
        coll_resp = requests.get(coll_url, params={"api_key": TMDB_API_KEY}, timeout=10)
        collection = coll_resp.json()
    except RequestException:
        return []

    if "parts" not in collection:
        return []

    movies_col = []
    for movie in collection["parts"]:
        poster = ""
        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]
        movies_col.append({
            "title": movie.get("title", ""),
            "poster": poster,
            "release": movie.get("release_date", "")
        })

    return sorted(movies_col, key=lambda x: x["release"] if x["release"] else "")


def fetch_similar(movie_id):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}/similar"
    try:
        response = requests.get(url, params={"api_key": TMDB_API_KEY}, timeout=10)
        data = response.json()
    except RequestException:
        return []

    movies_sim = []
    for movie in data.get("results", [])[:8]:
        poster = ""
        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]
        movies_sim.append({
            "title": movie.get("title", ""),
            "poster": poster,
            "rating": movie.get("vote_average", 0)
        })

    return movies_sim


def get_trending_movies():
    url = "https://api.themoviedb.org/3/trending/movie/week"
    try:
        response = requests.get(url, params={"api_key": TMDB_API_KEY}, timeout=10)
        data = response.json()
    except RequestException:
        return []

    trending = []
    for movie in data.get("results", [])[:12]:
        poster = ""
        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]
        trending.append({
            "id": movie["id"],
            "title": movie["title"],
            "poster": poster,
            "rating": round(movie.get("vote_average", 0), 1)
        })

    return trending


# -------------------- IMPLICIT & HYBRID SCORING LOGIC --------------------

def calculate_implicit_score(time_spent, total_duration, rewinds):
    """Formula: (Time Spent / Total Duration) + (Rewinds * 1)"""
    if not total_duration or total_duration <= 0:
        ratio = 0.0
    else:
        ratio = time_spent / total_duration
    
    score = ratio + (rewinds * 1.0)
    return round(score, 2)


def log_user_interaction(user_email, movie_id, time_spent, total_duration, rewinds):
    """Logs implicit interaction into the database."""
    score = calculate_implicit_score(time_spent, total_duration, rewinds)
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO interactions (user_email, movie_id, time_spent, total_duration, rewinds, implicit_score)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_email, movie_id, time_spent, total_duration, rewinds, score))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging interaction: {e}")


def advanced_hybrid_recommend(movie_title, user_email=None, num_recs=5):
    """Blends content similarity, explicit ratings, and implicit interaction scores."""
    recommendations = []
    scored_movies = {}

    # 1. Get content-based recommendations for the current movie first
    content_recs = recommend(movie_title)
    
    # Give content recommendations a strong base score (e.g., 10.0 points)
    for index, rec in enumerate(content_recs):
        m_id = rec['id']
        # Earlier items in content list get slightly higher weight (10 - index)
        scored_movies[m_id] = scored_movies.get(m_id, 0.0) + (10.0 - index)

    # 2. Blend user history (ratings & interactions) if available
    if user_email:
        try:
            conn = sqlite3.connect('database.db')
            df_ratings = pd.read_sql_query(f"SELECT movie_id, rating FROM ratings WHERE user_email = '{user_email}'", conn)
            df_interactions = pd.read_sql_query(f"SELECT movie_id, implicit_score FROM interactions WHERE user_email = '{user_email}'", conn)
            conn.close()

            # Boost items the user explicitly rated highly
            for _, row in df_ratings.iterrows():
                m_id = int(row['movie_id'])
                if m_id in scored_movies:
                    scored_movies[m_id] += (row['rating'] * 1.5)

            # Boost items with high implicit engagement
            for _, row in df_interactions.iterrows():
                m_id = int(row['movie_id'])
                if m_id in scored_movies:
                    scored_movies[m_id] += row['implicit_score']
        except Exception:
            pass

    # Sort movies by their combined hybrid score
    sorted_movie_ids = sorted(scored_movies, key=scored_movies.get, reverse=True)

    for m_id in sorted_movie_ids:
        if len(recommendations) >= num_recs:
            break
        details = fetch_movie_details(m_id)
        if details and details['title'].lower() != movie_title.lower():
            if not any(r['title'].lower() == details['title'].lower() for r in recommendations):
                recommendations.append(details)

    # Fallback to pure content recommendations if needed
    if len(recommendations) < num_recs:
        for rec in content_recs:
            if len(recommendations) >= num_recs:
                break
            if rec['title'].lower() != movie_title.lower():
                if not any(r['title'].lower() == rec['title'].lower() for r in recommendations):
                    recommendations.append(rec)

    return recommendations[:num_recs]

def get_movie_id(title):
    """Helper to find a movie's ID from its title."""
    match = movies[movies['title'].str.lower() == title.strip().lower()]
    if not match.empty:
        return int(match.iloc[0]['movie_id'])
    return 0