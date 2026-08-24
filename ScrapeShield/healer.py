import json
import os
import re

from bs4 import BeautifulSoup


class SelfHealer:

    def repair_selector(
        self,
        html: str,
        field: str,
        old_selector: str
    ):

        # First try deterministic DOM analysis.
        heuristic = self._heuristic_repair(
            html,
            field
        )

        if heuristic:
            return heuristic

        # Optional AI fallback.
        llm = self._llm_repair(
            html,
            field,
            old_selector
        )

        if llm:
            return llm

        return {
            "success": False,
            "reason": (
                f"Could not find a replacement selector "
                f"for {field}."
            )
        }

    def _heuristic_repair(
        self,
        html: str,
        field: str
    ):

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        keywords = {

            "product": [
                "product",
                "title",
                "name",
                "book"
            ],

            "price": [
                "price",
                "cost",
                "amount",
                "value"
            ],

            "rating": [
                "rating",
                "stars",
                "score"
            ],

            "availability": [
                "availability",
                "stock",
                "status"
            ],

        }.get(field, [field])

        candidates = []

        for tag in soup.find_all(
            [
                "h1",
                "h2",
                "h3",
                "h4",
                "span",
                "div",
                "p",
                "strong",
                "a",
            ]
        ):

            text = tag.get_text(
                " ",
                strip=True
            )

            classes = " ".join(
                tag.get("class", [])
            )

            element_id = tag.get(
                "id",
                ""
            )

            haystack = (
                f"{classes} "
                f"{element_id}"
            ).lower()

            score = 0

            # Keyword matching
            for keyword in keywords:

                if keyword in haystack:
                    score += 3

            # Price detection
            if field == "price":

                if re.search(
                    r"[$€£]\s?\d+(?:[.,]\d{1,2})?",
                    text
                ):
                    score += 8

            # Rating detection
            if field == "rating":

                if (
                    "star-rating" in haystack
                    or "rating" in haystack
                    or "stars" in haystack
                ):
                    score += 6

            # Availability detection
            if field == "availability":

                availability_words = [
                    "in stock",
                    "out of stock",
                    "available",
                    "unavailable",
                ]

                if any(
                    word in text.lower()
                    for word in availability_words
                ):
                    score += 7

            if score > 0:

                selector = self._selector_for(tag)

                if selector:

                    candidates.append(
                        (
                            score,
                            selector
                        )
                    )

        if not candidates:
            return None

        candidates.sort(
            reverse=True
        )

        score, selector = candidates[0]

        # Validate the proposed selector.
        try:

            matches = soup.select(
                selector
            )

            if not matches:
                return None

        except Exception:
            return None

        confidence = min(
            99,
            60 + score * 5
        )

        return {
            "success": True,
            "selector": selector,
            "method": "DOM heuristic",
            "confidence": f"{confidence}%",
        }

    def _selector_for(self, tag):

        # Prefer ID.
        if tag.get("id"):

            safe_id = re.sub(
                r"[^a-zA-Z0-9_-]",
                "",
                tag["id"]
            )

            if safe_id:

                return f"#{safe_id}"

        # Then classes.
        classes = [
            re.sub(
                r"[^a-zA-Z0-9_-]",
                "",
                c
            )
            for c in tag.get(
                "class",
                []
            )
        ]

        classes = [
            c for c in classes
            if c
        ]

        if classes:

            return (
                tag.name
                + "."
                + ".".join(
                    classes[:2]
                )
            )

        return None

    def _llm_repair(
        self,
        html,
        field,
        old_selector
    ):

        api_key = os.getenv(
            "OPENAI_API_KEY"
        )

        if not api_key:
            return None

        try:

            from openai import OpenAI

            client = OpenAI(
                api_key=api_key
            )

            soup = BeautifulSoup(
                html,
                "html.parser"
            )

            compact_html = str(
                soup.body or soup
            )[:18000]

            prompt = f"""
You are repairing a web scraper.

Requested field:
{field}

Broken selector:
{old_selector}

Analyze the HTML below.

Return ONLY JSON in this format:

{{"selector":"CSS_SELECTOR"}}

The selector must match the requested
field and must exist in the supplied HTML.

HTML:

{compact_html}
"""

            response = client.responses.create(
                model=os.getenv(
                    "OPENAI_MODEL",
                    "gpt-4.1-mini"
                ),
                input=prompt
            )

            raw = response.output_text.strip()

            data = json.loads(raw)

            selector = data.get(
                "selector",
                ""
            ).strip()

            if selector:

                matches = soup.select(
                    selector
                )

                if matches:

                    return {
                        "success": True,
                        "selector": selector,
                        "method": "LLM",
                        "confidence": "validated",
                    }

        except Exception:
            return None

        return None