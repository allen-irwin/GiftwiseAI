from io import BytesIO
from PIL import Image
import qrcode
import streamlit as st

from llm_engine import generate_gift_blueprint
from memory_db import get_all_history, get_past_gifts, init_db, save_gift_record
from optimizer import score_and_optimize_gifts
from shopping_engine import fetch_tiered_products

st.set_page_config(page_title="GiftWise AI | Autonomous Concierge", page_icon="🎁", layout="wide")
init_db()

# Luxury Dark & Gold Theme CSS
st.markdown(
    """
<style>
    .stApp {
        background-color: #0d0d0d;
        color: #f2f2f2;
        font-family: 'Helvetica Neue', sans-serif;
    }
    h1, h2, h3 {
        color: #d4af37 !important;
        font-weight: 400 !important;
        letter-spacing: 0.8px;
    }
    .stButton > button {
        background: linear-gradient(135deg, #d4af37, #b8860b);
        color: #0d0d0d;
        border: none;
        border-radius: 6px;
        padding: 0.55rem 1rem;
        font-weight: 700;
        letter-spacing: 0.5px;
        transition: 0.25s;
        width: 100%;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #f0c94d, #d4af37);
        transform: translateY(-1px);
        box-shadow: 0 4px 15px rgba(212, 175, 55, 0.35);
    }
    .product-card {
        background-color: #171717;
        border: 1px solid #2e2e2e;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 16px;
        transition: 0.3s;
    }
    .product-card:hover {
        border-color: #d4af37;
        box-shadow: 0 0 14px rgba(212, 175, 55, 0.18);
    }
    .tier-badge {
        display: inline-block;
        background-color: #29220e;
        color: #f0c94d;
        border: 1px solid #d4af37;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 8px;
    }
    .metric-pill {
        display: inline-block;
        background-color: #222;
        color: #9be7a8;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.78rem;
        margin-right: 6px;
    }
    .history-box {
        background-color: #181818;
        border-left: 4px solid #d4af37;
        padding: 14px 18px;
        margin: 10px 0 18px 0;
        color: #d6d6d6;
        border-radius: 0 6px 6px 0;
    }
    .unwrap-card {
        background: linear-gradient(145deg, #1c1912, #121212);
        border: 1px solid #d4af37;
        border-radius: 12px;
        padding: 24px;
        color: #f5e6b3;
        font-family: Georgia, serif;
        line-height: 1.7;
    }
</style>
""",
    unsafe_allow_html=True,
)


def generate_qr_bytes(payload_text: str) -> bytes:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(payload_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# Header
st.title("✨ GiftWise AI — Autonomous Gifting & Hamper Architect")
st.markdown(
    "<p style='color: #999; font-size: 1.05rem; margin-top: -12px;'>"
    "Multimodal Aesthetic Extraction • Constrained Hamper Optimization • Cultural Etiquette & Relationship Memory"
    "</p>",
    unsafe_allow_html=True,
)

# Sidebar Inputs
st.sidebar.header("🎁 Recipient & Context")
recipient_name = st.sidebar.text_input(
    "Recipient Name (for Memory Graph)", placeholder="e.g., Ananya, Rohan, Mom"
)

relationship = st.sidebar.selectbox(
    "Relationship",
    [
        "Spouse / Partner",
        "Close Friend",
        "Sibling",
        "Parent / Family",
        "Boss / Manager",
        "Colleague",
        "Acquaintance",
    ],
)

age_group = st.sidebar.selectbox(
    "Age Group",
    [
        "Kids (4-12)",
        "Teens (13-19)",
        "Young Adults (20-30)",
        "Adults (31-50)",
        "Seniors (50+)",
    ],
    index=2,
)

occasion = st.sidebar.selectbox(
    "Occasion / Indian Festival",
    [
        "Diwali",
        "Raksha Bandhan",
        "Birthday",
        "Anniversary",
        "Wedding",
        "Onam",
        "Pongal",
        "Durga Puja",
        "Ganesh Chaturthi",
        "Karwa Chauth",
        "Eid",
        "Christmas",
        "Farewell",
        "Housewarming",
    ],
)

gift_vibe = st.sidebar.selectbox(
    "Aesthetic / Gift Vibe",
    [
        "Imported / Niche",
        "Luxury / Premium",
        "Modern / Tech & Desk",
        "Traditional / Cultural",
        "Personalized & Sentimental",
        "Sustainable / Artisanal",
    ],
)

delivery_mode = st.sidebar.radio(
    "Delivery Speed",
    [
        "Planned E-Commerce (Amazon IN, Flipkart, Tata CLiQ, IGP)",
        "Quick-Commerce (< 30 Mins: Blinkit, Zepto, Instamart)",
    ],
)

currency = st.sidebar.selectbox("Currency", ["INR", "USD", "EUR", "GBP"])
budget = st.sidebar.number_input(
    "Total Maximum Budget", min_value=200, max_value=500000, value=5000, step=500
)

bio = st.sidebar.text_area(
    "Recipient Personality & Hobbies",
    placeholder="e.g., Loves specialty filter coffee, minimal walnut desk setups, Japanese stationery, and reading fantasy novels.",
    height=95,
)

uploaded_files = st.sidebar.file_uploader(
    "📸 Optional: Upload Aesthetic / Desk / Outfit Photos (Multimodal Vision)",
    type=["png", "jpg", "jpeg", "webp"],
    accept_multiple_files=True,
)

run_btn = st.sidebar.button("Architect Perfect Gift Hamper ✨")

# Execute Pipeline & Save in Session State
if run_btn:
    if not bio.strip() and not uploaded_files:
        st.warning("Please enter a short personality bio or upload at least one reference photo.")
    else:
        pil_images = [Image.open(f) for f in uploaded_files[:3]] if uploaded_files else []
        past_gifts = get_past_gifts(recipient_name)

        with st.spinner("1/3 • Running Multimodal Vision-Language & Cultural Etiquette Analysis..."):
            blueprint = generate_gift_blueprint(
                recipient_name=recipient_name,
                bio=bio,
                relationship=relationship,
                occasion=occasion,
                age_group=age_group,
                gift_vibe=gift_vibe,
                delivery_mode=delivery_mode,
                budget=budget,
                currency=currency,
                past_gifts=past_gifts,
                pil_images=pil_images,
            )

        with st.spinner("2/3 • Sourcing Live Multi-Tier Products Across Indian Marketplaces..."):
            tiered_products = fetch_tiered_products(
                tiers=blueprint.get("tiers", []),
                total_budget=budget,
                delivery_mode=delivery_mode,
            )

        with st.spinner("3/3 • Solving Constrained Utility Optimization & Semantic Anti-Repetition..."):
            optimized = score_and_optimize_gifts(
                bio=bio,
                visual_tags=blueprint.get("visual_persona_tags", []),
                tiered_products=tiered_products,
                past_gifts=past_gifts,
                max_budget=budget,
                top_k=6,
            )

        st.session_state["results"] = {
            "recipient_name": recipient_name,
            "relationship": relationship,
            "occasion": occasion,
            "budget": budget,
            "currency": currency,
            "past_gifts": past_gifts,
            "blueprint": blueprint,
            "optimized": optimized,
        }

# Render Results from Session State
if "results" in st.session_state:
    res = st.session_state["results"]
    bp = res["blueprint"]
    opt = res["optimized"]

    # Top Context Row: Extracted Visual Tags & Past Memory Alert
    tags = bp.get("visual_persona_tags", [])
    if tags:
        st.markdown(
            "**🧠 Extracted Persona & Visual Aesthetic Signals:** "
            + " ".join([f"<span class='tier-badge'>{t}</span>" for t in tags]),
            unsafe_allow_html=True,
        )

    if res["past_gifts"]:
        st.warning(
            f"**Relationship Memory Active for {res['recipient_name'].title()}:** "
            f"Found {len(res['past_gifts'])} past gift(s). Semantic anti-repetition penalty applied to avoid duplicates."
        )

    # Cultural Origin & Etiquette Columns
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(f"📜 Cultural Essence of {res['occasion']}")
        st.markdown(
            f"<div class='history-box'>{bp.get('occasion_history', '')}</div>",
            unsafe_allow_html=True,
        )
    with c2:
        st.subheader("🛡️ Etiquette & Social Boundary Check")
        st.markdown(
            f"<div class='history-box'>{bp.get('etiquette_analysis', '')}</div>",
            unsafe_allow_html=True,
        )

    # Tabs for Deliverables
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "🎁 Curated 3-Piece Hamper (Optimized Bundle)",
            "🛍️ Individual Top Ranked Picks",
            "💌 Digital Unwrap QR Card",
            "🧠 Relationship Memory Log",
        ]
    )

    with tab1:
        hamper_items = opt.get("hamper_bundle", [])
        hamper_total = opt.get("hamper_total", 0.0)
        st.subheader(f"✨ {bp.get('hamper_theme', 'Curated Signature Hamper')}")

        if not hamper_items:
            st.warning("Could not assemble a multi-item bundle within this budget. Try increasing the budget slightly.")
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric("Bundle Items", f"{len(hamper_items)} Curated Pieces")
            m2.metric("Combined Bundle Cost", f"{res['currency']} {hamper_total:,.0f}")
            m3.metric(
                "Budget Remaining",
                f"{res['currency']} {max(0, res['budget'] - hamper_total):,.0f}",
            )

            h_cols = st.columns(len(hamper_items))
            for idx, item in enumerate(hamper_items):
                with h_cols[idx]:
                    thumb = item.get("thumbnail") or "https://via.placeholder.com/200"
                    st.markdown(
                        f"""
                        <div class="product-card">
                            <span class="tier-badge">{item['tier_role']}</span>
                            <img src="{thumb}" style="width:100%; border-radius:6px; object-fit:cover; height:170px;">
                            <h4 style="margin-top:10px; color:#f2f2f2; font-size:0.95rem;">{item['title']}</h4>
                            <p style="color:#d4af37; font-weight:bold; font-size:1.1rem; margin:4px 0;">{item['price']}</p>
                            <p style="color:#999; font-size:0.85rem; margin-bottom:6px;">🏪 {item['source']}</p>
                            <div style="margin-bottom:8px;">
                                <span class="metric-pill">Semantic: {item['semantic_score']}%</span>
                                <span class="metric-pill">Utility: {item['utility_score']}</span>
                            </div>
                            <p style="color:#bbb; font-size:0.8rem; font-style:italic;">"{item['rationale']}"</p>
                            <a href="{item['link']}" target="_blank" style="text-decoration:none;">
                                <div style="background:#2b2b2b; color:#fff; text-align:center; padding:8px; border-radius:5px; font-weight:600; border:1px solid #d4af37; margin-top:8px;">
                                    View on {item['source']} ↗
                                </div>
                            </a>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if res["recipient_name"]:
                        if st.button(f"Log Gift to Memory 💾", key=f"save_hamper_{idx}"):
                            save_gift_record(
                                res["recipient_name"],
                                res["relationship"],
                                res["occasion"],
                                item["title"],
                                item["raw_price"],
                            )
                            st.success("Saved to Relationship Memory!")

    with tab2:
        indiv = opt.get("top_individual", [])
        st.subheader("Top Individual Recommendations (Ranked by Multi-Objective Utility)")
        if not indiv:
            st.info("No individual products matched within budget.")
        else:
            cols = st.columns(3)
            for idx, item in enumerate(indiv):
                with cols[idx % 3]:
                    thumb = item.get("thumbnail") or "https://via.placeholder.com/200"
                    st.markdown(
                        f"""
                        <div class="product-card">
                            <img src="{thumb}" style="width:100%; border-radius:6px; object-fit:cover; height:170px;">
                            <h4 style="margin-top:10px; color:#f2f2f2; font-size:0.95rem;">{item['title']}</h4>
                            <p style="color:#d4af37; font-weight:bold; font-size:1.1rem; margin:4px 0;">{item['price']}</p>
                            <p style="color:#999; font-size:0.85rem;">🏪 {item['source']}</p>
                            <div style="margin:8px 0;">
                                <span class="metric-pill">Semantic: {item['semantic_score']}%</span>
                                <span class="metric-pill">Utility: {item['utility_score']}</span>
                            </div>
                            <a href="{item['link']}" target="_blank" style="text-decoration:none;">
                                <div style="background:#2b2b2b; color:#fff; text-align:center; padding:8px; border-radius:5px; font-weight:600; border:1px solid #555;">
                                    Buy Now ↗
                                </div>
                            </a>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if res["recipient_name"]:
                        if st.button("Log Gift to Memory 💾", key=f"save_ind_{idx}"):
                            save_gift_record(
                                res["recipient_name"],
                                res["relationship"],
                                res["occasion"],
                                item["title"],
                                item["raw_price"],
                            )
                            st.success("Saved to Relationship Memory!")

    with tab3:
        st.subheader("💌 Hybrid Physical + Digital Unwrap Experience")
        st.caption("Print or attach this QR code to the gift box so the recipient scans a personalized digital reveal.")
        letter = bp.get("unwrap_letter", "")
        hamper_names = ", ".join([i["title"] for i in opt.get("hamper_bundle", [])])
        qr_payload = (
            f"🎁 GIFTWISE DIGITAL UNWRAP\n"
            f"Occasion: {res['occasion']}\n"
            f"Theme: {bp.get('hamper_theme', '')}\n\n"
            f"{letter}\n\n"
            f"Curated Items: {hamper_names}"
        )

        q_col1, q_col2 = st.columns([2, 1])
        with q_col1:
            st.markdown(
                f"<div class='unwrap-card'><h4>✨ {bp.get('hamper_theme', '')}</h4><p>{letter}</p></div>",
                unsafe_allow_html=True,
            )
        with q_col2:
            qr_bytes = generate_qr_bytes(qr_payload)
            st.image(qr_bytes, caption="Scan with any phone camera", width=210)
            st.download_button(
                label="Download Printable QR Card ⬇️",
                data=qr_bytes,
                file_name="GiftWise_Digital_Unwrap_QR.png",
                mime="image/png",
            )

    with tab4:
        st.subheader("🧠 Persistent SQLite Relationship Memory Graph")
        st.caption(
            "Logged gifts automatically trigger cosine-similarity anti-repetition penalties on future searches for the same recipient."
        )
        history_rows = get_all_history()
        if history_rows:
            st.dataframe(history_rows, use_container_width=True)
        else:
            st.info(
                "No gifts logged yet. Enter a Recipient Name in the sidebar and click 'Log Gift to Memory 💾' on any card to demonstrate anti-repetition tracking to your jury!"
            )