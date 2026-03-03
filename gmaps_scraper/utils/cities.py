"""
utils/cities.py -- City list helpers and batching utilities.
"""

from config import US_CITIES


def get_city_string(city_tuple: tuple) -> str:
    """Convert a (city, state) tuple to a search-friendly string e.g. 'Boston, MA'."""
    city, state = city_tuple
    return f"{city}, {state}"


def batch_cities(cities: list[tuple], batch_size: int) -> list[list[tuple]]:
    """Split a city list into batches of `batch_size`."""
    return [cities[i : i + batch_size] for i in range(0, len(cities), batch_size)]


def parse_city_arg(city_str: str) -> list[tuple]:
    """
    Parse a comma-separated CLI city string into a list of (city, state) tuples.

    Example input:  "Boston, MA|Chicago, IL"
    Returns: [("Boston", "MA"), ("Chicago", "IL")]
    """
    results = []
    for part in city_str.split("|"):
        part = part.strip()
        if "," in part:
            city, state = part.rsplit(",", 1)
            results.append((city.strip(), state.strip()))
        else:
            # Try to match against config list
            match = next(
                (c for c in US_CITIES if c[0].lower() == part.lower()),
                None,
            )
            if match:
                results.append(match)
    return results
