# GiftwiseAI
**Autonomous Multimodal & Multi-Objective Gifting Optimization Engine**

GiftWise AI tackles the cold-start, cross-persona gifting problem—where the buyer and the recipient have different tastes, budgets, and social constraints. Built as a 3rd-year AIML project tailored for India, it combines multimodal vision-language reasoning, live marketplace retrieval, dense vector semantic scoring, SQLite anti-repetition memory, and constrained combinatorial bundle optimization to architect cohesive 3-piece gift hampers.

---

## Key Features

- **Multimodal Persona & Aesthetic Extraction:** Accepts unstructured recipient bios alongside reference images (room setups, desks, outfits, moodboards) using `gemini-2.5-flash` with enforced JSON schema output (`response_mime_type="application/json"`).
- **India-Specific Cultural & Etiquette Reasoning:** Generates occasion context (including Indian festivals such as Raksha Bandhan, Diwali, Onam, and Karwa Chauth) and evaluates relationship boundaries and age appropriateness.
- **Live E-Commerce Grounding (`gl="in"`):** Fetches current Indian product listings and prices via SerpApi's `google_shopping` engine, with regex-based INR price normalization and title deduplication.
- **Quick-Commerce Delivery Routing:** Dynamically adapts queries for instant delivery platforms (`Blinkit`, `Zepto`, `Instamart`) versus standard planned e-commerce delivery.
- **Dense Vector Scoring & Anti-Repetition Memory:** Encodes the enriched persona, candidate product titles, and past recipient gifts into 768-dimensional embeddings via `models/text-embedding-004`, penalizing items semantically similar ($s_{\max} > 0.72$) to previously logged gifts in SQLite.
- **3-Piece Hamper Combinatorial Solver:** Solves a Multiple-Choice Knapsack Problem (MCKP) over tiered candidate pools to maximize total utility and budget utilization strictly within the user's maximum budget.
- **Digital Unwrap QR Card:** Generates a personalized gift note embedded into a scannable QR code using `qrcode` and `Pillow`.

---

## System Architecture

```text
Text Bio + Aesthetic Reference Images + Context (Occasion, Relationship, Budget, Delivery Mode)
                                      │
                                      ▼
            [1] llm_engine.py  (gemini-2.5-flash + JSON Schema)
                ├── Visual persona tags, festival history & etiquette check
                ├── 3-tier budget split (55% Hero / 30% Gourmet / 15% Keepsake)
                └── Search queries + personalized digital unwrap letter
                                      │
                                      ▼
            [2] shopping_engine.py  (SerpApi google_shopping, gl="in")
                ├── Standard e-commerce vs. Quick-Commerce query routing
                ├── Regex INR price parsing & tier ceiling filtering
                └── Title deduplication per tier
                                      │
                                      ▼
            [3] memory_db.py  (SQLite: giftwise_memory.db)
                └── Retrieves past gift records for the recipient
                                      │
                                      ▼
            [4] optimizer.py  (text-embedding-004 + NumPy + itertools)
                ├── 768-d cosine similarity & repetition penalty
                ├── Multi-objective utility scoring
                └── MCKP Cartesian search (top 4 per tier) + greedy fallback
                                      │
                                      ▼
            [5] app.py  (Streamlit UI + QR Unwrap Card + Memory Logging)
```

---

## Optimization Formulation

1. **Cosine Similarity:** For enriched persona vector $\mathbf{u}$ and candidate product vector $\mathbf{v}_i$:

   $$\text{sim}(\mathbf{u}, \mathbf{v}_i) = \frac{\mathbf{u} \cdot \mathbf{v}_i}{\Vert{}\mathbf{u}\Vert{}_2 \Vert{}\mathbf{v}_i\Vert{}_2}$$

2. **Semantic Anti-Repetition Penalty:** Given past gift embedding vectors $H_{\text{past}}$ for the recipient and $s_{\max} = \max_{\mathbf{h} \in H_{\text{past}}} \text{sim}(\mathbf{v}_i, \mathbf{h})$:

   $$P_{\text{rep}} = \begin{cases} 3.0 \cdot (s_{\max} - 0.72) & \text{if } s_{\max} > 0.72 \\ 0 & \text{otherwise} \end{cases}$$

3. **Multi-Objective Utility Score:** Combining semantic alignment, target-tier budget fit $B_{\text{fit}} = \max(0, 1 - \vert{}1 - \min(p_i / B_{\text{tier}}, 1.5)\vert{})$, and repetition penalty:

   $$U_i = 0.70 \cdot \max(0, \text{sim}(\mathbf{u}, \mathbf{v}_i)) + 0.20 \cdot B_{\text{fit}} - 0.10 \cdot P_{\text{rep}}$$

4. **Multiple-Choice Knapsack Bundle Objective:** Searches up to $4^3 = 64$ combinations across the top 4 unique items per tier (with a greedy fallback if no 3-item combination fits under $B_{\max}$):

   $$\max_{x_1 \in T_1,\, x_2 \in T_2,\, x_3 \in T_3} \left( \sum_{k=1}^{3} U(x_k) + 15 \cdot \frac{\sum_{k=1}^{3} p(x_k)}{B_{\max}} \right) \quad \text{subject to} \quad \sum_{k=1}^{3} p(x_k) \le B_{\max}$$

---

## Project Structure

```text
giftwise-ai/
├── app.py               # Streamlit frontend, session state, QR card rendering
├── llm_engine.py        # Multimodal blueprint generator (generate_gift_blueprint)
├── shopping_engine.py   # Live Google Shopping (India) retriever (fetch_tiered_products)
├── optimizer.py         # Embedding scorer & MCKP solver (score_and_optimize_gifts)
├── memory_db.py         # SQLite persistence layer (gift_history table)
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
├── .gitignore           # Excludes .env and giftwise_memory.db
└── README.md
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend & UI** | Streamlit, HTML/CSS, `Pillow`, `qrcode` |
| **Multimodal LLM** | Google Gemini API (`gemini-2.5-flash`) via `google-generativeai` |
| **Live Retrieval** | SerpApi (`google_shopping`, `gl="in"`, `hl="en"`) |
| **Vector Scoring & Optimization** | `models/text-embedding-004`, `NumPy`, Python `itertools` |
| **Memory Persistence** | SQLite (`sqlite3`, local `giftwise_memory.db`) |
| **Configuration** | `python-dotenv` |

---

## Getting Started

### 1. Clone the repository

```bash
git clone [https://github.com/](https://github.com/)<your-username>/giftwise-ai.git
cd giftwise-ai
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install streamlit google-generativeai google-search-results python-dotenv pillow qrcode numpy
```

*(If your clone already includes `requirements.txt`, you can run `pip install -r requirements.txt` instead.)*

### 3. Configure environment variables

Copy `.env.example` to `.env` and add your API keys:

```text
GEMINI_API_KEY=your_gemini_api_key_here
SERPAPI_KEY=your_serpapi_key_here
```

### 4. Run the application

```bash
streamlit run app.py
```

Open `http://127.0.0.1:8501` in your browser. The SQLite database (`giftwise_memory.db`) initializes automatically on first use.

---

## Evaluation Approach

Because GiftWise AI operates over live marketplace inventory rather than a static labeled dataset, evaluation uses runtime signal profiling and ranking/optimization metrics instead of a classification confusion matrix:

- **Cosine Similarity Distribution:** Measures semantic alignment between enriched persona vectors and retrieved product titles.
- **Ranking Quality (`nDCG@6` & `Precision@6`):** Evaluates top-$K$ ordering quality and etiquette safety across sample personas.
- **Budget Feasibility & Utilization Rate:** Verifies $\sum p(x_k) \le B_{\max}$ and tracks how effectively the solver utilizes the target budget.
- **Anti-Repetition Suppression:** Confirms penalties trigger when candidate embeddings exceed the $0.72$ similarity threshold against `gift_history`.
- **JSON Schema Compliance:** Verifies structured blueprint parsing with deterministic fallback handling.

---

## Roadmap

- Migrate from legacy `google-generativeai` to the unified `google-genai` SDK.
- Update embedding and generation model strings to current Gemini API models.
- Add unit tests and an automated golden-set benchmark script (`evaluate.py`) for CI.
- Migrate SerpApi integration from `google-search-results` to the newer `serpapi` SDK.
