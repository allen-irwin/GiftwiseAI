import json
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def generate_gift_blueprint(
    recipient_name: str,
    bio: str,
    relationship: str,
    occasion: str,
    age_group: str,
    gift_vibe: str,
    delivery_mode: str,
    budget: float,
    currency: str,
    past_gifts: list,
    pil_images: list = None,
):
    model = genai.GenerativeModel("gemini-2.5-flash")

    past_gifts_str = (
        ", ".join([f"{g['title']} ({g['occasion']})" for g in past_gifts])
        if past_gifts
        else "None recorded yet"
    )

    vision_instruction = (
        "Analyze the attached reference images (recipient's room, desk, outfit, or aesthetic moodboard). "
        "Extract specific colors, materials, textures, and subculture vibes to enrich the search queries."
        if pil_images
        else "No reference images provided; infer aesthetic style from the bio and vibe."
    )

    urgency_instruction = (
        "CRITICAL DELIVERY CONSTRAINT: The user needs INSTANT delivery (<30 mins in India). "
        "Tailor search queries toward items readily available on Indian quick-commerce platforms "
        "(e.g., gourmet chocolates, specialty coffee beans, scented candles, grooming kits, board games, desk accessories)."
        if "Quick-Commerce" in delivery_mode
        else "Standard/Planned E-commerce delivery across India (Amazon India, Flipkart, Tata CLiQ, IGP, niche brands)."
    )

    prompt = f"""
    You are an elite Multimodal AI Gifting Architect and Cultural Etiquette Concierge in India.

    Recipient Profile:
    - Name: {recipient_name or 'Recipient'}
    - Age Group: {age_group}
    - Relationship to Sender: {relationship}
    - Hobbies / Bio: {bio}
    - Previously Gifted Items (DO NOT REPEAT THESE): {past_gifts_str}

    Gifting Context:
    - Occasion / Festival: {occasion}
    - Desired Vibe: {gift_vibe}
    - Delivery Mode: {delivery_mode}
    - Total Maximum Budget: {currency} {budget}

    Instructions:
    1. {vision_instruction}
    2. {urgency_instruction}
    3. Cultural & Festival Context: Write a concise, engaging paragraph on the historical origin and cultural essence of '{occasion}' (especially rich for Indian festivals like Raksha Bandhan, Diwali, Onam, Karwa Chauth, Eid, etc.).
    4. Social Etiquette Check: Evaluate relationship boundaries, age appropriateness, and Indian cultural norms. Explicitly note if any past gifts were avoided.
    5. 3-Piece Hamper Architecture: Design a cohesive, themed 3-piece gift hamper that fits within {currency} {budget} total:
       - Tier 1 ("Hero Anchor Gift" ~55% of budget): The centerpiece item.
       - Tier 2 ("Gourmet / Experiential Add-On" ~30% of budget): A consumable, sensory, or experiential companion item.
       - Tier 3 ("Keepsake / Accent" ~15% of budget): A small finishing touch.
       Generate 1 crisp, e-commerce-optimized search query per tier that works well on Indian shopping sites.
    6. Digital Unwrap Letter: Write a warm, personalized 3-4 sentence note from the sender to {recipient_name or 'them'} explaining the thought behind this curated hamper.

    Return ONLY valid JSON with this exact schema:
    {{
        "visual_persona_tags": ["tag1", "tag2", "tag3", "tag4"],
        "occasion_history": "Cultural origin and meaning of the occasion.",
        "etiquette_analysis": "Social boundary and cultural appropriateness check.",
        "hamper_theme": "Creative luxury title for the 3-piece hamper",
        "tiers": [
            {{
                "role": "Hero Anchor Gift",
                "allocated_budget": {round(budget * 0.55, 2)},
                "search_query": "specific Indian e-commerce search query 1",
                "rationale": "Why this anchors the hamper"
            }},
            {{
                "role": "Gourmet / Sensory Add-On",
                "allocated_budget": {round(budget * 0.30, 2)},
                "search_query": "specific Indian e-commerce search query 2",
                "rationale": "How this complements the hero item"
            }},
            {{
                "role": "Keepsake Accent",
                "allocated_budget": {round(budget * 0.15, 2)},
                "search_query": "specific Indian e-commerce search query 3",
                "rationale": "The finishing touch"
            }}
        ],
        "unwrap_letter": "Heartfelt personalized message for the QR unwrap card."
    }}
    """

    contents = [prompt]
    if pil_images:
        contents.extend(pil_images)

    response = model.generate_content(
        contents, generation_config={"response_mime_type": "application/json"}
    )

    try:
        return json.loads(response.text)
    except Exception:
        return {
            "visual_persona_tags": [gift_vibe, age_group, "Curated"],
            "occasion_history": f"Celebrating {occasion}—a meaningful moment to honor bonds and share thoughtful gestures.",
            "etiquette_analysis": f"Balanced for a {relationship} within Indian gifting etiquette.",
            "hamper_theme": f"The Signature {occasion} Collection",
            "tiers": [
                {
                    "role": "Hero Anchor Gift",
                    "allocated_budget": round(budget * 0.55, 2),
                    "search_query": f"{bio} premium gift",
                    "rationale": "Primary centerpiece aligned with core interests.",
                },
                {
                    "role": "Gourmet / Sensory Add-On",
                    "allocated_budget": round(budget * 0.30, 2),
                    "search_query": "artisan gourmet gift box India",
                    "rationale": "Elevates the unboxing experience.",
                },
                {
                    "role": "Keepsake Accent",
                    "allocated_budget": round(budget * 0.15, 2),
                    "search_query": "minimalist desk keepsake gift",
                    "rationale": "Lasting memento.",
                },
            ],
            "unwrap_letter": f"Wishing you a wonderful {occasion}! Put together a few thoughtful things tailored just for you.",
        }