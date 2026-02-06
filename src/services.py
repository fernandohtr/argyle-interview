import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from requests import Session

from config import logger


class Scraper:
    start_time = datetime.now(UTC)
    session = Session()

    BASE_URL = "https://books.toscrape.com"
    OUTPUT_DIR = Path(__file__).parent.parent / "output"
    RATE_LIMIT = "5/s"

    def discover_total_pages(self) -> int:
        try:
            url = f"{self.BASE_URL}/catalogue/page-1.html"
            response = self.session.get(url, timeout=30.0, allow_redirects=True)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            pager = soup.find("li", class_="current")
            if not pager:
                return 1

            page_text = pager.text.strip()
            return int(page_text.split()[-1])
        except Exception:
            logger.exception("Failed to discover total pages")
            raise

    def scrape_page(self, page_number: int) -> tuple[list, list]:
        url = f"{self.BASE_URL}/catalogue/page-{page_number}.html"
        response = self.session.get(url, timeout=30.0, allow_redirects=True)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        articles = soup.find_all("article", class_="product_pod")
        book_urls = []

        for article in articles:
            h3 = article.find("h3")
            if h3 and h3.find("a"):
                relative_url = h3.find("a")["href"]
                book_url = f"{self.BASE_URL}/catalogue/{relative_url}"
                book_urls.append(book_url)

        logger.info(f"Found {len(book_urls)} books on page {page_number}")

        book_results = []
        for url in book_urls:
            try:
                result = self.scrape_book(url)
                book_results.append(result)
            except Exception as exc:
                logger.error(f"Failed to scrape book {url}: {exc}")
                book_results.append(None)

        valid_books = [book for book in book_results if book is not None]
        return book_results, valid_books

    def scrape_book(self, book_url: str) -> dict[str, Any] | None:
        try:
            logger.info(f"Scraping book: {book_url}")

            response = self.session.get(book_url, timeout=30.0, allow_redirects=True)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            title = self.get_title(soup)

            product_info = self.get_table_info(soup)

            upc = product_info.get("UPC")
            product_type = product_info.get("Product Type")
            price_excl_tax = float(product_info.get("Price (excl. tax)", "000")[2:])
            price_incl_tax = float(product_info.get("Price (incl. tax)", "000")[2:])
            tax = float(product_info.get("Tax", "000")[2:])
            num_reviews = int(product_info.get("Number of reviews", "0"))

            book_data = {
                "title": title,
                "url": book_url,
                "upc": upc,
                "product_type": product_type,
                "price_advertised": self.get_price_advertised(soup),
                "price_excl_tax": price_excl_tax,
                "price_incl_tax": price_incl_tax,
                "tax": tax,
                "available": self.get_availability(soup),
                "number_of_reviews": num_reviews,
                "rating": self.get_rating(soup),
                "description": self.get_description(soup),
                "image_url": self.get_image_url(soup),
                "category": self.get_category(soup),
            }

            logger.info("Successfully scraped: %s", title)

        except Exception:
            logger.exception("Failed to scrape book %s", book_url)
            return None

        else:
            return book_data

    def get_title(self, soup) -> str:
        title_elem = soup.find("h1")
        return title_elem.text.strip() if title_elem else "Unknown"

    def get_price_advertised(self, soup) -> float:
        price_elem = soup.find("p", class_="price_color")
        price_text = price_elem.text.strip()[2:] if price_elem else "0.00"
        return float(price_text)

    def get_availability(self, soup) -> int:
        availability_elem = soup.find("p", class_="instock availability")
        if availability_elem:
            avail_text = availability_elem.text.strip()
            if "(" in avail_text:
                return int(avail_text.split("(")[1].split()[0])
        return 0

    def get_image_url(self, soup) -> str | None:
        img_elem = soup.find("img")
        if img_elem and img_elem.get("src"):
            return self.BASE_URL + "/" + img_elem["src"].replace("../", "")
        return None

    def get_description(self, soup) -> str | None:
        desc_header = soup.find(id="product_description")
        if desc_header:
            desc_elem = desc_header.find_next_sibling("p")
            return desc_elem.text.strip() if desc_elem else None
        return None

    def get_rating(self, soup) -> int:
        rating_elem = soup.find("p", class_="star-rating")
        if rating_elem:
            rating_classes = rating_elem.get("class", [])
            rating_text = next(c for c in rating_classes if c != "star-rating")
            rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
            return rating_map.get(rating_text, 0)
        return 0

    def get_table_info(self, soup) -> dict[str, str]:
        table = soup.find("table", class_="table table-striped")
        product_info = {}

        if table:
            for row in table.find_all("tr"):
                header = row.find("th")
                value = row.find("td")
                if header and value:
                    product_info[header.text.strip()] = value.text.strip()

        return product_info

    def get_category(self, soup) -> str:
        breadcrumb = soup.find("ul", class_="breadcrumb")
        if breadcrumb:
            category_links = breadcrumb.find_all("a")
            minimum_length = 3
            if len(category_links) >= minimum_length:
                return category_links[2].text.strip()
        return "Unknown"

    def aggregate_results(self, page_results: list[dict[str, Any]]) -> dict[str, Any]:
        logger.info("Starting result aggregation")

        all_books = []
        total_pages = len(page_results)
        total_failed = 0

        for page_result in page_results:
            if page_result and "books" in page_result:
                all_books.extend(page_result["books"])
                total_failed += page_result.get("failed_count", 0)

        logger.info(f"Aggregating {len(all_books)} books from {total_pages} pages")

        valid_books = all_books
        failed_count = total_failed

        categories_dict = defaultdict(list)
        for book in valid_books:
            categories_dict[book["category"]].append(book)

        categories = [
            {
                "name": cat_name,
                "book_count": len(books),
                "books": sorted(books, key=lambda x: x["title"]),
            }
            for cat_name, books in sorted(categories_dict.items())
        ]

        end_time = datetime.now(UTC)
        duration = (end_time - self.start_time).total_seconds()

        output_data = {
            "scrape_metadata": {
                "timestamp": self.start_time.isoformat(),
                "duration_seconds": duration,
                "total_pages": total_pages,
                "total_books": len(valid_books),
                "failed_books": failed_count,
                "total_categories": len(categories),
                "scraping_method": "pagination-based",
            },
            "categories": categories,
        }

        output_file = self.OUTPUT_DIR / "books_data.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with output_file.open("w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        logger.info(
            "Aggregation complete. Wrote %s books to %s",
            len(valid_books),
            output_file,
        )
        logger.info(
            "Categories: %s, Failed: %s, Duration: %.1f s",
            len(categories),
            failed_count,
            duration,
        )

        return {
            "output_file": str(output_file),
            "total_books": len(valid_books),
            "total_categories": len(categories),
            "failed_books": failed_count,
            "duration_seconds": duration,
        }
