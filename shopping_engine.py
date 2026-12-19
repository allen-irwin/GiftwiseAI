import os
import re
from dotenv import load_dotenv
from serpapi import GoogleSearch

load_dotenv()


def extract_numeric_price(price_str: str) -> float:
    try:
        clean_str = re.sub(r"[^\d.]", "", str(price_str))
        return float(clean_str) if clean_str else 0.0
    except Exception:
        return 0.0


def fetch_tiered_products(
    tiers: list, total_budget: float, delivery_mode: str, location: str = "India"
) -> dict:
    api_key = os.getenv("SERPAPI_KEY")
    tiered_results = {}

    for tier in tiers:
        role = tier.get("role", "Gift Item")
        base_query = tier.get("search_query", "")
        tier_ceiling = min(
            total_budget * 0.80,
            max(tier.get("allocated_budget", total_budget) * 1.35, 300),
        )

        query = (
            f"{base_query} Blinkit OR Zepto OR Instamart"
            if "Quick-Commerce" in delivery_mode
            else base_query
        )

        params = {
            "engine": "google_shopping",
            "q": query,
            "location": location,
            "gl": "in",
            "hl": "en",
            "api_key": api_key,
            "num": 8,
        }

        candidates = []
        try:
            search = GoogleSearch(params)
            results = search.get_dict().get("shopping_results", [])

            for item in results:
                extracted_price = item.get("extracted_price")
                if not extracted_price:
                    extracted_price = extract_numeric_price(item.get("price", "0"))

                if 0 < extracted_price <= tier_ceiling:
                    candidates.append(
                        {
                            "title": item.get("title"),
                            "price": item.get("price"),
                            "raw_price": float(extracted_price),
                            "source": item.get("source", "Indian Store"),
                            "link": item.get("link", "#"),
                            "thumbnail": item.get("thumbnail"),
                            "tier_role": role,
                            "target_budget": tier.get("allocated_budget", total_budget / 3),
                            "rationale": tier.get("rationale", ""),
                        }
                    )
        except Exception as e:
            print(f"SerpApi error on tier '{role}': {e}")

        unique_candidates = list({p["title"]: p for p in candidates}.values())
        tiered_results[role] = unique_candidates

    return tiered_results