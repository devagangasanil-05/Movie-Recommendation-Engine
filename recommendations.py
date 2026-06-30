import requests
from config import TMDB_API_KEY
import pandas as pd
import ast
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


# -------------------- RECOMMENDATION FUNCTION --------------------
import requests
from requests.exceptions import RequestException
from config import TMDB_API_KEY


def fetch_movie_details(movie_id):

    url = f"https://api.themoviedb.org/3/movie/{movie_id}"

    response = requests.get(
        url,
        params={"api_key": TMDB_API_KEY}
    )

    movie = response.json()

    poster = ""

    if movie.get("poster_path"):
        poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]

    genres = ", ".join(
        [genre["name"] for genre in movie.get("genres", [])]
    )

    trailer = (
        f"https://www.youtube.com/results?search_query="
        f"{movie['title']} Official Trailer"
    )

    return {

        "id": movie["id"],

        "title": movie["title"],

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

    movies_list = sorted(
        list(enumerate(distances)),
        reverse=True,
        key=lambda x: x[1]
    )[1:6]

    recommendations = []

    for i in movies_list:

        movie_id = new_df.iloc[i[0]].movie_id

        details = fetch_movie_details(movie_id)

        if details:
            recommendations.append(details)

    return recommendations

def search_movies(query):

    url = "https://api.themoviedb.org/3/search/movie"

    params = {
        "api_key": TMDB_API_KEY,
        "query": query
    }

    response = requests.get(url, params=params)

    data = response.json()

    movies = []

    for movie in data.get("results", []):

        poster = ""

        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]

        movies.append({
            "id": movie["id"],
            "title": movie["title"],
            "year": movie["release_date"][:4] if movie["release_date"] else "",
            "poster": poster
        })

    return movies

def fetch_collection(movie_id):

    url = f"https://api.themoviedb.org/3/movie/{movie_id}"

    params = {
        "api_key": TMDB_API_KEY
    }

    response = requests.get(url, params=params)
    data = response.json()

    if not data.get("belongs_to_collection"):
        return []

    collection_id = data["belongs_to_collection"]["id"]

    url = f"https://api.themoviedb.org/3/collection/{collection_id}"

    response = requests.get(
        url,
        params={"api_key": TMDB_API_KEY}
    )

    collection = response.json()

    movies = []

    for movie in collection["parts"]:

        poster = ""

        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]

        movies.append({

            "title": movie["title"],

            "poster": poster,

            "release": movie["release_date"]

        })

    return sorted(
        movies,
        key=lambda x: x["release"]
    )

def fetch_similar(movie_id):

    url = f"https://api.themoviedb.org/3/movie/{movie_id}/similar"

    response = requests.get(
        url,
        params={"api_key": TMDB_API_KEY}
    )

    data = response.json()

    movies = []

    for movie in data["results"][:8]:

        poster = ""

        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]

        movies.append({

            "title": movie["title"],

            "poster": poster,

            "rating": movie["vote_average"]

        })

    return movies

def get_trending_movies():

    url = "https://api.themoviedb.org/3/trending/movie/week"

    response = requests.get(
        url,
        params={"api_key": TMDB_API_KEY}
    )

    data = response.json()

    movies = []

    for movie in data["results"][:12]:

        poster = ""

        if movie.get("poster_path"):
            poster = "https://image.tmdb.org/t/p/w500" + movie["poster_path"]

        movies.append({

            "id": movie["id"],
            "title": movie["title"],
            "poster": poster,
            "rating": round(movie["vote_average"],1)

        })

    return movies