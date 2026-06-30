# 🎬 CineMatch – Movie Recommendation Engine

CineMatch is a Flask-based movie recommendation web application that helps users discover new movies through intelligent recommendations. It combines content-based filtering with real-time movie data from The Movie Database (TMDb) API to provide detailed movie information, trending titles, collections, similar movies, trailers, and a personalized watchlist.

---

## Features

- User Registration & Login Authentication
- Search for movies using TMDb API
- Multiple search results for movies with similar names
- Content-based movie recommendation system
- Movie details including:
  - Poster
  - Rating
  - Release Date
  - Runtime
  - Genres
  - Overview
- Watch official movie trailers
- View movie collections (prequels & sequels)
- Discover similar movies
- Trending movies section
- Personal Watchlist
- Responsive and modern user interface
- SQLite database for user accounts and watchlist

---

## Tech Stack

### Frontend
- HTML5
- CSS3
- Bootstrap 5
- Font Awesome
- Google Fonts

### Backend
- Python
- Flask

### Database
- SQLite

### APIs
- TMDb (The Movie Database) API

### Machine Learning
- Pandas
- Scikit-learn
- Count Vectorizer
- Cosine Similarity
- NLTK (Porter Stemmer)

---

## Project Structure

```
MovieRecommendationEngine/
│
├── static/
│   ├── css/
│   └── images/
│
├── templates/
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── search_results.html
│   ├── results.html
│   ├── watchlist.html
│   └── navbar.html
│
├── data/
│   ├── tmdb_5000_movies.csv
│   └── tmdb_5000_credits.csv
│
├── app.py
├── auth.py
├── database.py
├── recommendations.py
├── config.py
├── users.db
└── requirements.txt
```

---

## Installation

### Clone the repository

```bash
git clone https://github.com/yourusername/CineMatch.git
cd CineMatch
```

### Create a virtual environment

```bash
python -m venv venv
```

### Activate the virtual environment

Windows

```bash
venv\Scripts\activate
```

Mac/Linux

```bash
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

---

## TMDb API Setup

Create a file named `config.py`

```python
TMDB_API_KEY = "YOUR_API_KEY"
```

You can obtain a free API key by creating an account on TMDb.

---

## Run the application

```bash
python app.py
```

Open your browser and visit

```
http://127.0.0.1:5000
```

---

## How It Works

1. Users create an account or log in.
2. Search for any movie.
3. Select the correct movie from the search results.
4. View complete movie details.
5. Watch the official trailer.
6. Explore recommended movies.
7. Browse similar movies and movie collections.
8. Save movies to a personal watchlist.

---

## Future Enhancements

- Movie reviews and ratings
- Genre-based recommendations
- Remove movies from watchlist
- User profile page
- Dark/Light mode
- Pagination
- Streaming platform availability
- Search filters
- Recommendation history

---

## Screenshots

Add screenshots of:

- Login Page
- Dashboard
- Search Results
- Movie Details
- Watchlist

---

## Acknowledgements

- The Movie Database (TMDb)
- Flask
- Scikit-learn
- Bootstrap
- NLTK

---

## License

This project is developed for educational and portfolio purposes.

---

## Author

**Devaganga Sanilchandran**

GitHub: https://github.com/devagangasanil-05
