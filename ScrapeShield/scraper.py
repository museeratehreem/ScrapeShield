import re
import requests
from bs4 import BeautifulSoup


FIELDS = ["product", "price", "rating", "availability"]


def clean_text(value):
    if not value:
        return ""
    return " ".join(value.get_text(" ", strip=True).split())


def scrape_html(html: str, rules: dict):
    """
    Scrape using known CSS selectors.
    Used by both the demo website and the self-healing system.
    """

    soup = BeautifulSoup(html, "html.parser")

    broken_fields = []

    for field in FIELDS:
        selector = rules.get(field)

        if not selector or not soup.select(selector):
            broken_fields.append(field)

    if broken_fields:
        return {
            "healthy": False,
            "rows": [],
            "broken_fields": broken_fields,
            "count": 0,
        }

    product_nodes = soup.select(rules["product"])
    rows = []

    for product_node in product_nodes:

        # Try to find the surrounding product/card container.
        container = (
            product_node.find_parent("article")
            or product_node.find_parent("li")
            or product_node.find_parent(
                class_=lambda x: x and (
                    "product" in str(x).lower()
                    or "item" in str(x).lower()
                    or "card" in str(x).lower()
                )
            )
        )

        if container is None:
            container = product_node.parent

        def extract(selector):
            if not selector:
                return ""

            element = container.select_one(selector)

            if element:
                return clean_text(element)

            return ""

        rows.append({
            "Product": clean_text(product_node),
            "Price": extract(rules["price"]),
            "Rating": extract(rules["rating"]),
            "Availability": extract(rules["availability"]),
        })

    return {
        "healthy": len(rows) > 0,
        "rows": rows,
        "broken_fields": [] if rows else FIELDS,
        "count": len(rows),
    }


def scrape_url(url: str, rules=None):
    """
    Fetch a public webpage and attempt to scrape it.

    If no rules are supplied, automatically discover common
    e-commerce selectors.
    """

    if not url.strip():
        raise ValueError("Please enter a URL.")

    response = requests.get(
        url,
        timeout=20,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
            )
        },
    )

    response.raise_for_status()

    html = response.text

    # If the user supplied rules, use them first.
    if rules:
        result = scrape_html(html, rules)

        if result["healthy"]:
            return result

    # Otherwise automatically discover the page structure.
    discovered = discover_selectors(html)

    if not discovered["success"]:
        return {
            "healthy": False,
            "rows": [],
            "broken_fields": discovered["missing_fields"],
            "count": 0,
            "discovered_rules": discovered.get("rules", {}),
            "message": discovered["message"],
        }

    result = scrape_html(html, discovered["rules"])

    result["discovered_rules"] = discovered["rules"]
    result["discovery_message"] = discovered["message"]

    return result


def discover_selectors(html: str):
    """
    Automatically detect common product-page structures.

    This is intentionally heuristic rather than site-specific.
    """

    soup = BeautifulSoup(html, "html.parser")

    # -------------------------
    # PRODUCT TITLE
    # -------------------------

    title_candidates = [
        "article h3 a",
        "article h2 a",
        "article h3",
        "article h2",
        ".product_pod h3 a",
        ".product_pod h3",
        ".product-title",
        ".product-name",
        ".title",
        "[class*='product'][class*='title']",
        "[class*='product'][class*='name']",
    ]

    product_selector = find_first_existing(
        soup,
        title_candidates
    )

    # -------------------------
    # PRICE
    # -------------------------

    price_candidates = [
        ".price_color",
        ".price",
        ".product-price",
        ".product-cost",
        ".current-price",
        ".price-value",
        "[class*='price']",
        "[class*='cost']",
    ]

    price_selector = find_first_matching_text(
        soup,
        price_candidates,
        lambda text: bool(
            re.search(
                r"[$€£]\s?\d+(?:[.,]\d{1,2})?",
                text
            )
        ),
    )

    # -------------------------
    # RATING
    # -------------------------

    rating_selector = find_first_rating(soup)

    # -------------------------
    # AVAILABILITY
    # -------------------------

    availability_selector = find_first_matching_text(
        soup,
        [
            ".availability",
            ".stock",
            ".stock-status",
            ".availability-status",
            "[class*='availability']",
            "[class*='stock']",
        ],
        lambda text: any(
            word in text.lower()
            for word in [
                "in stock",
                "out of stock",
                "available",
                "unavailable",
            ]
        ),
    )

    rules = {
        "product": product_selector,
        "price": price_selector,
        "rating": rating_selector,
        "availability": availability_selector,
    }

    missing = [
        field
        for field, selector in rules.items()
        if not selector
    ]

    # Product + price are the minimum useful fields.
    if not product_selector or not price_selector:

        return {
            "success": False,
            "rules": rules,
            "missing_fields": missing,
            "message": (
                "Could not confidently identify product titles "
                "and prices on this page."
            ),
        }

    return {
        "success": True,
        "rules": rules,
        "missing_fields": missing,
        "message": (
            "Automatically discovered selectors from the page."
        ),
    }


def find_first_existing(soup, selectors):

    for selector in selectors:

        try:
            if soup.select(selector):
                return selector
        except Exception:
            continue

    return None


def find_first_matching_text(
    soup,
    selectors,
    condition
):

    for selector in selectors:

        try:

            elements = soup.select(selector)

            for element in elements:

                text = clean_text(element)

                if condition(text):
                    return selector

        except Exception:
            continue

    return None


def find_first_rating(soup):

    rating_selectors = [
        ".star-rating",
        ".rating",
        ".stars",
        ".review-rating",
        "[class*='rating']",
        "[class*='stars']",
    ]

    for selector in rating_selectors:

        try:

            elements = soup.select(selector)

            if elements:
                return selector

        except Exception:
            continue

    # Books to Scrape stores ratings as classes such as:
    # <p class="star-rating Three">
    for element in soup.find_all(
        class_=lambda x: x and "star-rating" in str(x)
    ):

        return ".star-rating"

    return None