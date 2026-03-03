"""
config.py -- Master configuration for Google Maps Lead Scraper
All tuneable parameters, categories, cities, and constants live here.
"""

import random
from pathlib import Path

# ---------------------------------------------------------------------------
# Section 2.1 -- Anti-Detection Timing Settings
# ---------------------------------------------------------------------------
MIN_DELAY = 1.5
MAX_DELAY = 3.8
PAGE_LOAD_DELAY_MIN = 2.0
PAGE_LOAD_DELAY_MAX = 5.0
SCROLL_DELAY_MIN = 0.8
SCROLL_DELAY_MAX = 1.8
BATCH_PAUSE_MIN = 8.0
BATCH_PAUSE_MAX = 18.0
MAX_RETRIES = 3
RETRY_WAIT_MIN = 2
RETRY_WAIT_MAX = 6

# ---------------------------------------------------------------------------
# Section 2.2 -- User Agent Pool (Chrome 118-122, Windows/Mac/Linux)
# ---------------------------------------------------------------------------
USER_AGENTS = [
    # Chrome 118 -- Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    # Chrome 119 -- Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    # Chrome 120 -- Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    # Chrome 121 -- Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    # Chrome 122 -- Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    # Chrome 120 -- macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    # Chrome 121 -- macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    # Chrome 122 -- macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    # Chrome 119 -- Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    # Chrome 120 -- Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# ---------------------------------------------------------------------------
# Section 2.3 -- Target Trade Categories (30 queries)
# ---------------------------------------------------------------------------
TRADE_CATEGORIES = [
    "HVAC contractor",
    "air conditioning repair",
    "heating and cooling",
    "furnace repair",
    "plumber",
    "plumbing contractor",
    "drain cleaning service",
    "electrician",
    "electrical contractor",
    "roofing contractor",
    "roofer",
    "gutter cleaning",
    "landscaping",
    "lawn care service",
    "tree service",
    "pressure washing",
    "house cleaning service",
    "carpet cleaning",
    "painting contractor",
    "handyman service",
    "garage door repair",
    "pest control",
    "window cleaning",
    "fence contractor",
    "concrete contractor",
    "drywall contractor",
    "general contractor",
    "pool service",
    "septic service",
    "locksmith",
]

# ---------------------------------------------------------------------------
# Section 2.4 -- Top 100 US Cities by 2020 Census Population
# Format: (city_name, state_abbr)
# ---------------------------------------------------------------------------
US_CITIES = [
    # Northeast
    ("New York", "NY"),
    ("Philadelphia", "PA"),
    ("Boston", "MA"),
    ("Baltimore", "MD"),
    ("Washington", "DC"),
    ("Newark", "NJ"),
    ("Jersey City", "NJ"),
    ("Providence", "RI"),
    ("Hartford", "CT"),
    ("Buffalo", "NY"),

    # Midwest
    ("Chicago", "IL"),
    ("Houston", "TX"),        # included for completeness (South/Midwest border)
    ("Columbus", "OH"),
    ("Indianapolis", "IN"),
    ("Detroit", "MI"),
    ("Nashville", "TN"),
    ("Louisville", "KY"),
    ("Memphis", "TN"),
    ("Milwaukee", "WI"),
    ("Kansas City", "MO"),
    ("Omaha", "NE"),
    ("Minneapolis", "MN"),
    ("Cleveland", "OH"),
    ("Cincinnati", "OH"),
    ("St. Louis", "MO"),

    # South
    ("Houston", "TX"),
    ("San Antonio", "TX"),
    ("Dallas", "TX"),
    ("Jacksonville", "FL"),
    ("Austin", "TX"),
    ("Fort Worth", "TX"),
    ("Charlotte", "NC"),
    ("El Paso", "TX"),
    ("Denver", "CO"),
    ("Oklahoma City", "OK"),
    ("Las Vegas", "NV"),
    ("Louisville", "KY"),
    ("Portland", "OR"),
    ("Tucson", "AZ"),
    ("Atlanta", "GA"),
    ("Raleigh", "NC"),
    ("Virginia Beach", "VA"),
    ("Colorado Springs", "CO"),
    ("Miami", "FL"),
    ("Tampa", "FL"),
    ("New Orleans", "LA"),
    ("Arlington", "TX"),
    ("Bakersfield", "CA"),
    ("Honolulu", "HI"),
    ("Anaheim", "CA"),
    ("Corpus Christi", "TX"),
    ("Riverside", "CA"),
    ("Lexington", "KY"),
    ("St. Paul", "MN"),
    ("Stockton", "CA"),
    ("Pittsburgh", "PA"),
    ("Anchorage", "AK"),
    ("Greensboro", "NC"),
    ("Plano", "TX"),
    ("Lincoln", "NE"),
    ("Henderson", "NV"),
    ("Buffalo", "NY"),
    ("Fort Wayne", "IN"),
    ("Norfolk", "VA"),
    ("St. Petersburg", "FL"),
    ("Laredo", "TX"),
    ("Madison", "WI"),
    ("Durham", "NC"),
    ("Lubbock", "TX"),
    ("Winston-Salem", "NC"),
    ("Garland", "TX"),
    ("Glendale", "AZ"),
    ("Hialeah", "FL"),
    ("Reno", "NV"),
    ("Baton Rouge", "LA"),
    ("Irvine", "CA"),
    ("Chesapeake", "VA"),
    ("Irving", "TX"),
    ("Scottsdale", "AZ"),
    ("North Las Vegas", "NV"),
    ("Fremont", "CA"),
    ("Gilbert", "AZ"),
    ("San Bernardino", "CA"),
    ("Birmingham", "AL"),
    ("Rochester", "NY"),
    ("Richmond", "VA"),
    ("Spokane", "WA"),
    ("Des Moines", "IA"),
    ("Montgomery", "AL"),
    ("Modesto", "CA"),
    ("Fayetteville", "NC"),
    ("Tacoma", "WA"),
    ("Shreveport", "LA"),
    ("Fontana", "CA"),
    ("Moreno Valley", "CA"),
    ("Glendale", "CA"),
    ("Akron", "OH"),
    ("Yonkers", "NY"),
    ("Huntington Beach", "CA"),
    ("Little Rock", "AR"),
    ("Augusta", "GA"),

    # West
    ("Los Angeles", "CA"),
    ("Phoenix", "AZ"),
    ("San Antonio", "TX"),
    ("San Diego", "CA"),
    ("San Jose", "CA"),
    ("Austin", "TX"),
    ("Jacksonville", "FL"),
    ("San Francisco", "CA"),
    ("Columbus", "OH"),
    ("Seattle", "WA"),
    ("Portland", "OR"),
    ("Sacramento", "CA"),
    ("Long Beach", "CA"),
    ("Mesa", "AZ"),
    ("Fresno", "CA"),
    ("Albuquerque", "NM"),
    ("Tucson", "AZ"),
    ("Oakland", "CA"),
    ("Chandler", "AZ"),
    ("Aurora", "CO"),
]

# De-duplicate while preserving order
_seen = set()
_deduped = []
for _city in US_CITIES:
    _key = (_city[0].lower(), _city[1].lower())
    if _key not in _seen:
        _seen.add(_key)
        _deduped.append(_city)
US_CITIES = _deduped

# ---------------------------------------------------------------------------
# Section 2.5 -- Scraping Limits
# ---------------------------------------------------------------------------
MAX_LISTINGS_PER_SEARCH = 120
SCROLL_ATTEMPTS = 30
CONCURRENCY = 1
OUTPUT_DIR = Path('./output')
DEDUP_KEY = "phone"
