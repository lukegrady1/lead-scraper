"""
scraper/maps.py -- Google Maps search and scroll logic.
"""

import asyncio
import random
import urllib.parse

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

import config
from utils.logger import log_info, log_warning


async def search_google_maps(page: Page, query: str, location: str) -> list[str]:
    """
    Search Google Maps for `query` in `location` and collect listing URLs by
    scrolling the results feed.

    Returns a list of Google Maps place URLs (up to MAX_LISTINGS_PER_SEARCH).
    """
    search_term = f"{query} {location}"
    url = f"https://www.google.com/maps/search/{urllib.parse.quote(search_term)}"

    # ------------------------------------------------------------------
    # Step 1 -- Navigate
    # ------------------------------------------------------------------
    try:
        await page.goto(url, wait_until="networkidle", timeout=30000)
    except PlaywrightTimeoutError:
        log_warning(f"Navigation timeout for: {search_term}")
        return []
    except Exception as e:
        log_warning(f"Navigation error for '{search_term}': {e}")
        return []

    await asyncio.sleep(random.uniform(config.PAGE_LOAD_DELAY_MIN, config.PAGE_LOAD_DELAY_MAX))

    # ------------------------------------------------------------------
    # CAPTCHA / unusual traffic detection
    # ------------------------------------------------------------------
    try:
        title = await page.title()
        content = await page.content()
        if "unusual traffic" in title.lower() or "captcha" in content.lower():
            log_warning("Possible CAPTCHA detected. Sleeping 60s...")
            await asyncio.sleep(60)
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(random.uniform(config.PAGE_LOAD_DELAY_MIN, config.PAGE_LOAD_DELAY_MAX))
            title = await page.title()
            content = await page.content()
            if "unusual traffic" in title.lower() or "captcha" in content.lower():
                log_warning("Still blocked after retry. Returning empty list.")
                return []
    except Exception:
        pass

    # ------------------------------------------------------------------
    # Step 2 -- Handle consent / cookie popups and sign-in modal
    # ------------------------------------------------------------------
    try:
        consent_btn = await page.query_selector('button[aria-label*="Accept"]')
        if consent_btn:
            await consent_btn.click()
            await asyncio.sleep(1)
    except Exception:
        pass

    try:
        consent_form = await page.query_selector('form[action*="consent"]')
        if consent_form:
            btn = await consent_form.query_selector("button")
            if btn:
                await btn.click()
                await asyncio.sleep(1)
    except Exception:
        pass

    # Dismiss sign-in modal if present
    try:
        await page.keyboard.press("Escape")
        await asyncio.sleep(0.5)
    except Exception:
        pass

    # ------------------------------------------------------------------
    # Step 3 -- Wait for results feed
    # ------------------------------------------------------------------
    try:
        await page.wait_for_selector('div[role="feed"]', timeout=15000)
    except PlaywrightTimeoutError:
        # Check for "No results found"
        try:
            body_text = await page.inner_text("body")
            if "no results" in body_text.lower():
                log_info(f"No results found for: {search_term}")
            else:
                log_warning(f"Results feed not found for: {search_term}")
        except Exception:
            log_warning(f"Results feed not found for: {search_term}")
        return []
    except Exception as e:
        log_warning(f"Unexpected error waiting for feed: {e}")
        return []

    # ------------------------------------------------------------------
    # Step 4 -- Scroll loop to collect listing URLs
    # ------------------------------------------------------------------
    urls: set[str] = set()
    no_new_count = 0

    for attempt in range(config.SCROLL_ATTEMPTS):
        # Collect current visible links
        try:
            links = await page.query_selector_all('a[href*="/maps/place/"]')
            for link in links:
                href = await link.get_attribute("href")
                if href:
                    urls.add(href)
        except Exception as e:
            log_warning(f"Error collecting links on scroll {attempt}: {e}")

        prev_count = len(urls)

        # Scroll the feed panel
        try:
            await page.evaluate(
                'document.querySelector(\'div[role="feed"]\').scrollTop += 1200'
            )
        except Exception:
            # Feed may have disappeared; break gracefully
            break

        await asyncio.sleep(random.uniform(config.SCROLL_DELAY_MIN, config.SCROLL_DELAY_MAX))

        # Check for end-of-list indicator
        try:
            end_marker = await page.query_selector("text=You've reached the end of the list")
            if end_marker:
                log_info("Reached end of results list.")
                break
        except Exception:
            pass

        # Early exit if no new URLs in 3 consecutive scrolls
        if len(urls) == prev_count:
            no_new_count += 1
            if no_new_count >= 3:
                log_info(f"No new URLs in 3 consecutive scrolls. Stopping early at attempt {attempt + 1}.")
                break
        else:
            no_new_count = 0

        if len(urls) >= config.MAX_LISTINGS_PER_SEARCH:
            break

    result = list(urls)[: config.MAX_LISTINGS_PER_SEARCH]
    log_info(f"Collected {len(result)} listing URLs for '{search_term}'")
    return result
