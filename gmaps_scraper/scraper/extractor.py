"""
scraper/extractor.py -- Per-listing data extraction from Google Maps place pages.
"""

import asyncio
import re
from datetime import datetime

from playwright.async_api import BrowserContext, TimeoutError as PlaywrightTimeoutError
from tenacity import retry, wait_random, stop_after_attempt

import config
from utils.logger import log_warning, log_error

# Regex pattern for US phone numbers
PHONE_RE = re.compile(r'[\(]?\d{3}[\)\-\s]\d{3}[\-\s]\d{4}')

# Regex for detecting street addresses (simple US pattern)
ADDRESS_RE = re.compile(r'\d+\s[\w\s]+(?:St|Ave|Blvd|Rd|Dr|Ln|Way|Ct|Pl|Hwy|Route|Rte)\.?', re.IGNORECASE)


async def _try_selectors_text(page, selectors: list[str]) -> str:
    """Try each selector in order; return inner_text() of first match, or ''."""
    for sel in selectors:
        try:
            el = await page.query_selector(sel)
            if el:
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass
    return ""


async def _extract_phone(page) -> str:
    """Multi-strategy phone extraction."""
    # Strategy 1 & 2: data-item-id or aria-label selectors
    for sel in [
        '[data-item-id*="phone"]',
        'button[aria-label*="Phone"]',
        '[data-tooltip="Copy phone number"]',
    ]:
        try:
            el = await page.query_selector(sel)
            if el:
                # Try aria-label first (often contains the number)
                aria = await el.get_attribute("aria-label")
                if aria:
                    match = PHONE_RE.search(aria)
                    if match:
                        return match.group(0).strip()
                text = await el.inner_text()
                if text:
                    match = PHONE_RE.search(text)
                    if match:
                        return match.group(0).strip()
        except Exception:
            pass

    # Strategy 3: Scan rogA2c divs for phone pattern
    try:
        divs = await page.query_selector_all("div.rogA2c")
        for div in divs:
            text = await div.inner_text()
            if text:
                match = PHONE_RE.search(text)
                if match:
                    return match.group(0).strip()
    except Exception:
        pass

    return ""


async def _extract_address(page) -> str:
    """Multi-strategy address extraction."""
    for sel in [
        '[data-item-id="address"]',
        'button[aria-label*="Address"]',
    ]:
        try:
            el = await page.query_selector(sel)
            if el:
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass

    # Scan rogA2c and Io6YTe divs for address-like text
    for cls in ["div.rogA2c", "div.Io6YTe"]:
        try:
            divs = await page.query_selector_all(cls)
            for div in divs:
                text = await div.inner_text()
                if text and ADDRESS_RE.search(text):
                    return text.strip()
        except Exception:
            pass

    return ""


async def _extract_website(page) -> str:
    """Multi-strategy website extraction. CRITICAL: prefer false-positive detection."""
    for sel in [
        '[data-item-id="authority"]',
        'a[data-item-id="authority"]',
        '[aria-label*="Website"]',
    ]:
        try:
            el = await page.query_selector(sel)
            if el:
                # Try href first
                href = await el.get_attribute("href")
                if href and href.strip():
                    return href.strip()
                # Try inner_text
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass

    # Scan all anchors for non-Google http links
    try:
        anchors = await page.query_selector_all("a[href]")
        for anchor in anchors:
            href = await anchor.get_attribute("href")
            if not href:
                continue
            href = href.strip()
            if href.startswith("http") and "maps.google.com" not in href and "google.com" not in href:
                return href
    except Exception:
        pass

    return ""


async def _extract_name(page) -> str:
    """Multi-strategy business name extraction."""
    for sel in ["h1.DUwDvf", 'h1[class*="fontHeadlineLarge"]']:
        try:
            el = await page.query_selector(sel)
            if el:
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass

    # Fall back to page title
    try:
        title = await page.title()
        if title:
            name = title.replace(" - Google Maps", "").strip()
            if name:
                return name
    except Exception:
        pass

    return ""


async def _extract_category(page) -> str:
    try:
        el = await page.query_selector('button[jsaction*="category"]')
        if el:
            text = await el.inner_text()
            if text and text.strip():
                return text.strip()
    except Exception:
        pass

    # Try common category selectors
    for sel in ["div.skqShb", "span.mgr77e", 'button[class*="DkEaL"]']:
        try:
            el = await page.query_selector(sel)
            if el:
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass

    return ""


async def _extract_rating(page) -> str:
    for sel in ["div.F7nice span", 'span[aria-label*="stars"]', "div.MW4etd"]:
        try:
            el = await page.query_selector(sel)
            if el:
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass
    return ""


async def _extract_review_count(page) -> str:
    for sel in ["div.F7nice span:nth-child(2)", 'button[aria-label*="reviews"]', "span.UY7F9"]:
        try:
            el = await page.query_selector(sel)
            if el:
                text = await el.inner_text()
                if text and text.strip():
                    return text.strip()
        except Exception:
            pass
    return ""


@retry(
    wait=wait_random(config.RETRY_WAIT_MIN, config.RETRY_WAIT_MAX),
    stop=stop_after_attempt(config.MAX_RETRIES),
    reraise=True,
)
async def _do_extract(context: BrowserContext, url: str) -> dict | None:
    """Inner extraction function wrapped with Tenacity retry."""
    page = await context.new_page()
    try:
        # Navigate to listing
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
        except PlaywrightTimeoutError:
            log_warning(f"Timeout navigating to listing: {url}")
            return None
        except Exception as e:
            log_warning(f"Error navigating to {url}: {e}")
            return None

        # CAPTCHA check
        try:
            title = await page.title()
            content = await page.content()
            if "unusual traffic" in title.lower() or "captcha" in content.lower():
                log_warning("CAPTCHA on listing page. Sleeping 60s...")
                await asyncio.sleep(60)
                return None
        except Exception:
            pass

        # Check for redirect / 404 (page loaded but went to homepage)
        try:
            current_url = page.url
            if "maps/place" not in current_url and "maps/search" not in current_url:
                log_warning(f"Redirected away from listing: {current_url}")
                return None
        except Exception:
            pass

        # Extract all fields concurrently
        name, phone, address, website, category, rating, review_count = await asyncio.gather(
            _extract_name(page),
            _extract_phone(page),
            _extract_address(page),
            _extract_website(page),
            _extract_category(page),
            _extract_rating(page),
            _extract_review_count(page),
        )

        return {
            "name": name,
            "phone": phone,
            "address": address,
            "website": website,
            "category": category,
            "rating": rating,
            "review_count": review_count,
            "maps_url": url,
            "scraped_at": datetime.now().isoformat(),
        }

    finally:
        try:
            await page.close()
        except Exception:
            pass


async def extract_business(context: BrowserContext, url: str) -> dict | None:
    """
    Extract structured business data from a Google Maps place URL.
    Wraps _do_extract with Tenacity retry. Returns None on final failure.
    """
    try:
        return await _do_extract(context, url)
    except Exception as e:
        log_error(f"Failed to extract {url}: {e}")
        return None
