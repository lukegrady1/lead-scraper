"""
scraper/browser.py -- Playwright browser management with stealth injection.
"""

import random
from playwright.async_api import async_playwright, Browser, BrowserContext

from config import USER_AGENTS

# ---------------------------------------------------------------------------
# Stealth init script (Section 3.2)
# ---------------------------------------------------------------------------
STEALTH_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
window.chrome = { runtime: {} };
"""

VIEWPORTS = [
    {"width": 1366, "height": 768},
    {"width": 1920, "height": 1080},
]


class BrowserManager:
    """
    Async context manager that launches a Chromium browser with anti-detection
    settings and provides context creation with stealth init script injection.

    Usage:
        async with BrowserManager(headless=True) as bm:
            context = await bm.create_context()
            ...
    """

    def __init__(self, headless: bool = True, slow_mo: int = 0):
        self.headless = headless
        self.slow_mo = slow_mo
        self._playwright = None
        self._browser: Browser | None = None

    async def __aenter__(self) -> "BrowserManager":
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-web-security",
                "--disable-features=IsolateOrigins,site-per-process",
                "--disable-dev-shm-usage",
            ],
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def create_context(self) -> BrowserContext:
        """
        Create a fresh browser context with a random user agent, random viewport,
        and stealth init script injected. Never reuse contexts across cities.
        """
        user_agent = random.choice(USER_AGENTS)
        viewport = random.choice(VIEWPORTS)

        context = await self._browser.new_context(
            user_agent=user_agent,
            viewport=viewport,
        )
        await context.add_init_script(STEALTH_SCRIPT)
        return context
