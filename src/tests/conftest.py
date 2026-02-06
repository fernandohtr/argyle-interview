import pytest
from pathlib import Path

from bs4 import BeautifulSoup

from services import Scraper

@pytest.fixture(autouse=True)
def reset_scraper_start_time():
    """Reset Scraper.start_time before each test."""
    from datetime import UTC, datetime

    from services import Scraper

    # Store original value
    original_start_time = Scraper.start_time

    # Reset to current time for consistent test behavior
    Scraper.start_time = datetime.now(UTC)

    yield

    # Restore original value
    Scraper.start_time = original_start_time


@pytest.fixture
def mock_sleep(monkeypatch):
    """Mock time.sleep to speed up tests."""
    import time

    monkeypatch.setattr(time, "sleep", lambda x: None)


@pytest.fixture
def home_html():
    """Load the home page fixture."""
    fixture_path = Path(__file__).parent / "fixtures" / "home.html"
    return fixture_path.read_text(encoding="utf-8")


@pytest.fixture
def detail_html():
    """Load the detail page fixture."""
    fixture_path = Path(__file__).parent / "fixtures" / "detail.html"
    return fixture_path.read_text(encoding="utf-8")


@pytest.fixture
def home_soup(home_html):
    """Create BeautifulSoup object from home page."""
    return BeautifulSoup(home_html, "html.parser")


@pytest.fixture
def detail_soup(detail_html):
    """Create BeautifulSoup object from detail page."""
    return BeautifulSoup(detail_html, "html.parser")


@pytest.fixture
def scraper():
    """Create a Scraper instance."""
    return Scraper()