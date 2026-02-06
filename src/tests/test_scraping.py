"""Unit tests for the Scraper class."""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from bs4 import BeautifulSoup


class TestDiscoverTotalPages:
    """Tests for discover_total_pages method."""

    def test_discover_total_pages_success(self, scraper, home_html):
        """Test successful page discovery."""
        mock_response = Mock()
        mock_response.text = home_html
        mock_response.raise_for_status = Mock()

        with patch.object(scraper.session, "get", return_value=mock_response):
            total_pages = scraper.discover_total_pages()
            assert total_pages == 50

    def test_discover_total_pages_no_pager(self, scraper):
        """Test when pager element is not found."""
        html_no_pager = "<html><body><p>No pager here</p></body></html>"
        mock_response = Mock()
        mock_response.text = html_no_pager
        mock_response.raise_for_status = Mock()

        with patch.object(scraper.session, "get", return_value=mock_response):
            total_pages = scraper.discover_total_pages()
            assert total_pages == 1

    def test_discover_total_pages_http_error(self, scraper):
        """Test handling of HTTP errors."""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = Exception("HTTP Error")

        with patch.object(scraper.session, "get", return_value=mock_response):
            with pytest.raises(Exception, match="HTTP Error"):
                scraper.discover_total_pages()


class TestGetTitle:
    """Tests for get_title method."""

    def test_get_title_success(self, scraper, detail_soup):
        """Test successful title extraction."""
        title = scraper.get_title(detail_soup)
        assert title == "A Light in the Attic"

    def test_get_title_missing(self, scraper):
        """Test when title is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        title = scraper.get_title(soup)
        assert title == "Unknown"


class TestGetPriceAdvertised:
    """Tests for get_price_advertised method."""

    def test_get_price_advertised_success(self, scraper, detail_soup):
        """Test successful price extraction."""
        price = scraper.get_price_advertised(detail_soup)
        assert price == 51.77

    def test_get_price_advertised_missing(self, scraper):
        """Test when price is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        price = scraper.get_price_advertised(soup)
        assert price == 0.00


class TestGetAvailability:
    """Tests for get_availability method."""

    def test_get_availability_success(self, scraper, detail_soup):
        """Test successful availability extraction."""
        availability = scraper.get_availability(detail_soup)
        assert availability == 22

    def test_get_availability_missing(self, scraper):
        """Test when availability is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        availability = scraper.get_availability(soup)
        assert availability == 0

    def test_get_availability_no_parentheses(self, scraper):
        """Test when availability text has no parentheses."""
        html = '<html><body><p class="instock availability">In stock</p></body></html>'
        soup = BeautifulSoup(html, "html.parser")
        availability = scraper.get_availability(soup)
        assert availability == 0


class TestGetRating:
    """Tests for get_rating method."""

    def test_get_rating_success(self, scraper, detail_soup):
        """Test successful rating extraction."""
        rating = scraper.get_rating(detail_soup)
        assert rating == 3

    def test_get_rating_missing(self, scraper):
        """Test when rating is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        rating = scraper.get_rating(soup)
        assert rating == 0

    @pytest.mark.parametrize(
        "rating_class,expected_rating",
        [
            ("One", 1),
            ("Two", 2),
            ("Three", 3),
            ("Four", 4),
            ("Five", 5),
        ],
    )
    def test_get_rating_all_values(self, scraper, rating_class, expected_rating):
        """Test all rating values."""
        html = f'<html><body><p class="star-rating {rating_class}"></p></body></html>'
        soup = BeautifulSoup(html, "html.parser")
        rating = scraper.get_rating(soup)
        assert rating == expected_rating


class TestGetImageUrl:
    """Tests for get_image_url method."""

    def test_get_image_url_success(self, scraper, detail_soup):
        """Test successful image URL extraction."""
        image_url = scraper.get_image_url(detail_soup)
        expected = "https://books.toscrape.com/media/cache/fe/72/fe72f0532301ec28892ae79a629a293c.jpg"
        assert image_url == expected

    def test_get_image_url_missing(self, scraper):
        """Test when image is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        image_url = scraper.get_image_url(soup)
        assert image_url is None


class TestGetDescription:
    """Tests for get_description method."""

    def test_get_description_success(self, scraper, detail_soup):
        """Test successful description extraction."""
        description = scraper.get_description(detail_soup)
        assert description is not None
        assert "It's hard to imagine a world without A Light in the Attic" in description

    def test_get_description_missing(self, scraper):
        """Test when description is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        description = scraper.get_description(soup)
        assert description is None

    def test_get_description_no_sibling(self, scraper):
        """Test when product_description header exists but no sibling paragraph."""
        html = '<html><body><div id="product_description"></div></body></html>'
        soup = BeautifulSoup(html, "html.parser")
        description = scraper.get_description(soup)
        assert description is None


class TestGetTableInfo:
    """Tests for get_table_info method."""

    def test_get_table_info_success(self, scraper, detail_soup):
        """Test successful table info extraction."""
        table_info = scraper.get_table_info(detail_soup)
        assert table_info["UPC"] == "a897fe39b1053632"
        assert table_info["Product Type"] == "Books"
        assert "51.77" in table_info["Price (excl. tax)"]
        assert "51.77" in table_info["Price (incl. tax)"]
        assert "0.00" in table_info["Tax"]
        assert table_info["Number of reviews"] == "0"

    def test_get_table_info_missing(self, scraper):
        """Test when table is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        table_info = scraper.get_table_info(soup)
        assert table_info == {}


class TestGetCategory:
    """Tests for get_category method."""

    def test_get_category_success(self, scraper, detail_soup):
        """Test successful category extraction."""
        category = scraper.get_category(detail_soup)
        assert category == "Poetry"

    def test_get_category_missing(self, scraper):
        """Test when breadcrumb is missing."""
        soup = BeautifulSoup("<html><body></body></html>", "html.parser")
        category = scraper.get_category(soup)
        assert category == "Unknown"

    def test_get_category_insufficient_links(self, scraper):
        """Test when breadcrumb has insufficient links."""
        html = """
        <html><body>
            <ul class="breadcrumb">
                <li><a>Home</a></li>
                <li><a>Books</a></li>
            </ul>
        </body></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        category = scraper.get_category(soup)
        assert category == "Unknown"


class TestScrapeBook:
    """Tests for scrape_book method."""

    def test_scrape_book_success(self, scraper, detail_html):
        """Test successful book scraping."""
        mock_response = Mock()
        mock_response.text = detail_html
        mock_response.raise_for_status = Mock()

        test_url = "https://books.toscrape.com/catalogue/book_1/index.html"

        with patch.object(scraper.session, "get", return_value=mock_response):
            book_data = scraper.scrape_book(test_url)

        assert book_data is not None
        assert book_data["title"] == "A Light in the Attic"
        assert book_data["url"] == test_url
        assert book_data["upc"] == "a897fe39b1053632"
        assert book_data["product_type"] == "Books"
        assert book_data["price_advertised"] == 51.77
        assert book_data["price_excl_tax"] == 51.77
        assert book_data["price_incl_tax"] == 51.77
        assert book_data["tax"] == 0.00
        assert book_data["available"] == 22
        assert book_data["number_of_reviews"] == 0
        assert book_data["rating"] == 3
        assert book_data["category"] == "Poetry"
        assert book_data["description"] is not None
        assert book_data["image_url"] is not None

    def test_scrape_book_http_error(self, scraper):
        """Test handling of HTTP errors during book scraping."""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = Exception("HTTP Error")

        test_url = "https://books.toscrape.com/catalogue/book_1/index.html"

        with patch.object(scraper.session, "get", return_value=mock_response):
            book_data = scraper.scrape_book(test_url)

        assert book_data is None


class TestAggregateResults:
    """Tests for aggregate_results method."""

    def test_aggregate_results_success(self, scraper, tmp_path):
        """Test successful aggregation of results."""
        # Override OUTPUT_DIR for testing
        scraper.OUTPUT_DIR = tmp_path

        page_results = [
            {
                "books": [
                    {
                        "title": "Book 1",
                        "category": "Fiction",
                        "price_advertised": 10.00,
                    },
                    {
                        "title": "Book 2",
                        "category": "Fiction",
                        "price_advertised": 15.00,
                    },
                ],
                "failed_count": 1,
            },
            {
                "books": [
                    {
                        "title": "Book 3",
                        "category": "Poetry",
                        "price_advertised": 20.00,
                    },
                ],
                "failed_count": 0,
            },
        ]

        result = scraper.aggregate_results(page_results)

        assert result["total_books"] == 3
        assert result["total_categories"] == 2
        assert result["failed_books"] == 1
        assert "output_file" in result
        assert "duration_seconds" in result

        # Verify the output file was created
        output_file = Path(result["output_file"])
        assert output_file.exists()

    def test_aggregate_results_empty(self, scraper, tmp_path):
        """Test aggregation with no results."""
        scraper.OUTPUT_DIR = tmp_path

        page_results = []

        result = scraper.aggregate_results(page_results)

        assert result["total_books"] == 0
        assert result["total_categories"] == 0
        assert result["failed_books"] == 0

    def test_aggregate_results_creates_directory(self, scraper, tmp_path):
        """Test that aggregation creates output directory if it doesn't exist."""
        # Set OUTPUT_DIR to a non-existent subdirectory
        scraper.OUTPUT_DIR = tmp_path / "new_output_dir"

        page_results = [
            {
                "books": [
                    {
                        "title": "Test Book",
                        "category": "Test",
                        "price_advertised": 10.00,
                    },
                ],
                "failed_count": 0,
            },
        ]

        result = scraper.aggregate_results(page_results)

        # Verify the output file was created
        output_file = Path(result["output_file"])
        assert output_file.exists()
        assert output_file.parent == scraper.OUTPUT_DIR
