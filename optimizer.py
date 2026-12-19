import itertools
import os
import numpy as np
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def _cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    denom = np.linalg.norm(vec_a) * np.linalg.norm(vec_b)
    return float(np.dot(vec_a, vec_b) / denom) if denom > 0 else 0.0


def score_and_optimize_gifts(
    bio: str,
    visual_tags: list,
    tiered_products: dict,
    past_gifts: list,
    max_budget: float,
    top_k: int = 6,
):
    all_products = []
    for role, items in tiered_products.items():
        all_products.extend(items)

    unique_map = {}
    for p in all_products:
        if p["title"] not in unique_map:
            unique_map[p["title"]] = p
    products = list(unique_map.values())

    if not products:
        return {"hamper_bundle": [], "hamper_total": 0.0, "top_individual": []}

    enriched_persona = f"{bio}. Aesthetic & style signals: {', '.join(visual_tags)}"

    try:
        persona_resp = genai.embed_content(
            model="models/text-embedding-004", content=enriched_persona
        )
        persona_vec = np.array(persona_resp["embedding"])

        titles = [p["title"] for p in products]
        prod_resp = genai.embed_content(
            model="models/text-embedding-004", content=titles
        )
        prod_vecs = [np.array(e) for e in prod_resp["embedding"]]

        past_vecs = []
        if past_gifts:
            past_titles = [g["title"] for g in past_gifts]
            past_resp = genai.embed_content(
                model="models/text-embedding-004", content=past_titles
            )
            past_vecs = [np.array(e) for e in past_resp["embedding"]]

        for idx, product in enumerate(products):
            p_vec = prod_vecs[idx]
            sem_score = max(0.0, _cosine_similarity(persona_vec, p_vec))

            target = max(product.get("target_budget", max_budget / 3), 1.0)
            price_ratio = product["raw_price"] / target
            budget_fit = max(0.0, 1.0 - abs(1.0 - min(price_ratio, 1.5)))

            rep_penalty = 0.0
            if past_vecs:
                max_past_sim = max(_cosine_similarity(p_vec, pv) for pv in past_vecs)
                if max_past_sim > 0.72:
                    rep_penalty = (max_past_sim - 0.72) * 3.0

            utility = (0.70 * sem_score) + (0.20 * budget_fit) - (0.10 * rep_penalty)

            product["semantic_score"] = round(sem_score * 100, 1)
            product["repetition_penalty"] = round(rep_penalty * 100, 1)
            product["utility_score"] = round(max(utility, 0.01) * 100, 1)

    except Exception as e:
        print(f"Embedding optimization fallback: {e}")
        for product in products:
            product["semantic_score"] = 78.0
            product["repetition_penalty"] = 0.0
            product["utility_score"] = 78.0

    sorted_individual = sorted(products, key=lambda x: x["utility_score"], reverse=True)

    tier_lists = []
    for role, items in tiered_products.items():
        scored_tier = [unique_map[i["title"]] for i in items if i["title"] in unique_map]
        scored_tier.sort(key=lambda x: x["utility_score"], reverse=True)
        if scored_tier:
            tier_lists.append(scored_tier[:4])

    best_bundle = []
    best_bundle_score = -1.0

    if len(tier_lists) >= 2:
        for combo in itertools.product(*tier_lists):
            if len({item["title"] for item in combo}) < len(combo):
                continue
            total_cost = sum(item["raw_price"] for item in combo)
            if total_cost <= max_budget:
                utilization_bonus = (total_cost / max_budget) * 15.0
                combo_score = sum(item["utility_score"] for item in combo) + utilization_bonus
                if combo_score > best_bundle_score:
                    best_bundle_score = combo_score
                    best_bundle = list(combo)

    if not best_bundle and sorted_individual:
        running_total = 0.0
        used_roles = set()
        for item in sorted_individual:
            if (
                running_total + item["raw_price"] <= max_budget
                and item["tier_role"] not in used_roles
            ):
                best_bundle.append(item)
                running_total += item["raw_price"]
                used_roles.add(item["tier_role"])
            if len(best_bundle) == 3:
                break

    hamper_total = sum(item["raw_price"] for item in best_bundle)

    return {
        "hamper_bundle": best_bundle,
        "hamper_total": hamper_total,
        "top_individual": sorted_individual[:top_k],
    }