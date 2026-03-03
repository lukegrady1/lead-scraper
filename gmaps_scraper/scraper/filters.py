"""
scraper/filters.py -- Website detection and lead validation logic.
"""

import re

# Common TLD endings to detect website strings
_TLD_PATTERN = re.compile(
    r'\.(com|net|org|io|co|biz|info|us|gov|edu|me|app|dev|shop|online|site|web)(\b|/)',
    re.IGNORECASE,
)


def has_website(business: dict) -> bool:
    """
    Return True if the business appears to have a website (should be EXCLUDED).
    Errs on the side of exclusion: false positives are acceptable.
    """
    website = (business.get("website") or "").strip()

    if not website:
        return False

    # Starts with common protocol or www
    if website.lower().startswith(("http", "www.")):
        return True

    # Contains a TLD pattern
    if _TLD_PATTERN.search(website):
        return True

    # maps_url contains an embedded website parameter (rare)
    maps_url = (business.get("maps_url") or "").lower()
    if "website=" in maps_url or "url=" in maps_url:
        return True

    return False


def is_valid_lead(business: dict) -> bool:
    """
    Return True only if the business passes all lead quality checks.
    """
    # Must not have a website
    if has_website(business):
        return False

    # Must have a name
    name = (business.get("name") or "").strip()
    if not name:
        return False

    # Must not be permanently closed
    if "permanently closed" in name.lower():
        return False

    # Must have at least one contact signal (phone OR address)
    phone = (business.get("phone") or "").strip()
    address = (business.get("address") or "").strip()
    if not phone and not address:
        return False

    return True
