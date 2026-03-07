import os
import logging
import requests
from dotenv import load_dotenv


logger = logging.getLogger(__name__)
load_dotenv(".env")

TMDB_API_KEY = os.getenv('TMDB_API_KEY', None)
BASE_URL = os.getenv('BASE_URL', 'https://api.themoviedb.org/3')
IMAGE_URL = os.getenv('IMAGE_URL', 'https://image.tmdb.org/t/p/w500')

if not TMDB_API_KEY:
    raise ValueError("TMDB_API_KEY environment variable is not set")


def search_movies(query: str, page: int = 1, limit: int = 10):
    """
    Search for movies using TMDB API.

    Args:
        query: Movie title to search for
        page: Page number
        limit: Maximum number of results to return

    Returns:
        List of movie dictionaries with id, title, year, and rating
    """
    url = f"{BASE_URL}/search/movie"
    params = {
        'api_key': TMDB_API_KEY,
        'query': query,
        'include_adult': True,
        'language': 'en-US',
        'page': page
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        results = response.json().get('results', [])
        movies = []

        for movie in results[:limit]:
            release_date = movie.get('release_date', '')
            year = release_date.split('-')[0] if release_date else ''

            movies.append({
                'id': movie.get('id'),
                'title': movie.get('original_title'),
                'year': year,
                'rating': movie.get('vote_average'),
            })

        logger.info(f"Search '{query}' returned {len(movies)} results")
        return movies

    except requests.RequestException as e:
        logger.error(f"Error searching movies for '{query}': {e}")
        raise


def get_movie_details(movie_id: int):
    """
    Fetch detailed movie information from TMDB.

    Args:
        movie_id: TMDB movie ID

    Returns:
        Dictionary with movie details including title, year, rating, overview, poster_url
    """
    url = f"{BASE_URL}/movie/{movie_id}"
    params = {
        "api_key": TMDB_API_KEY,
        "language": "en-US"
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        poster_path = data.get('poster_path')
        poster_url = f"{IMAGE_URL}{poster_path}" if poster_path else None

        return {
            "title": data.get('title') or data.get('original_title'),
            "year": (data.get('release_date') or '')[:4],
            "rating": round(data.get('vote_average', 0), 1),
            "overview": data.get('overview'),
            "poster_url": poster_url
        }

    except requests.RequestException as e:
        logger.error(f"Error fetching details for movie {movie_id}: {e}")
        raise


def get_movie_providers(movie_id: int, region: str = "IN"):
    """
    Get streaming providers for a movie in a specific region.

    Args:
        movie_id: TMDB movie ID
        region: ISO 3166-1 alpha-2 country code (default: IN)

    Returns:
        List of provider dictionaries with name and type
    """
    url = f"{BASE_URL}/movie/{movie_id}/watch/providers"
    params = {'api_key': TMDB_API_KEY}

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        data = response.json().get('results', {})
        region_data = data.get(region, {})

        providers = []
        for provider_type in ['flatrate', 'rent', 'buy']:
            for provider in region_data.get(provider_type, []):
                providers.append({
                    "name": provider.get('provider_name'),
                    "type": provider_type
                })

        logger.info(f"Found {len(providers)} providers for movie {movie_id} in {region}")
        return providers

    except requests.RequestException as e:
        logger.error(f"Error fetching providers for movie {movie_id}: {e}")
        raise


def get_movie_trailer(movie_id: int):
    """
    Get YouTube trailer URL for a movie.

    Args:
        movie_id: TMDB movie ID

    Returns:
        YouTube trailer URL or None if not found
    """
    url = f"{BASE_URL}/movie/{movie_id}/videos"
    params = {'api_key': TMDB_API_KEY}

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        videos = response.json().get('results', [])

        for video in videos:
            if video.get('site') == "YouTube" and video.get('type') == "Trailer":
                return f"https://www.youtube.com/watch?v={video['key']}"

        logger.info(f"No trailer found for movie {movie_id}")
        return None

    except requests.RequestException as e:
        logger.error(f"Error fetching trailer for movie {movie_id}: {e}")
        return None
