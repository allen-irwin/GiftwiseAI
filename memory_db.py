import sqlite3
from datetime import datetime

DB_PATH = "giftwise_memory.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS gift_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient_name TEXT NOT NULL,
            relationship TEXT,
            occasion TEXT,
            gift_title TEXT NOT NULL,
            price_inr REAL,
            timestamp TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def save_gift_record(
    recipient_name: str, relationship: str, occasion: str, gift_title: str, price_inr: float
):
    if not recipient_name or not recipient_name.strip():
        return
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO gift_history (recipient_name, relationship, occasion, gift_title, price_inr, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            recipient_name.strip().lower(),
            relationship,
            occasion,
            gift_title,
            price_inr,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        ),
    )
    conn.commit()
    conn.close()


def get_past_gifts(recipient_name: str) -> list:
    if not recipient_name or not recipient_name.strip():
        return []
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT gift_title, occasion, price_inr, timestamp
        FROM gift_history
        WHERE recipient_name = ?
        ORDER BY id DESC
        """,
        (recipient_name.strip().lower(),),
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"title": r[0], "occasion": r[1], "price": r[2], "date": r[3]} for r in rows
    ]


def get_all_history() -> list:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT recipient_name, relationship, occasion, gift_title, price_inr, timestamp
        FROM gift_history
        ORDER BY id DESC
        LIMIT 25
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "Recipient": r[0].title(),
            "Relationship": r[1],
            "Occasion": r[2],
            "Gifted Item": r[3],
            "Price (INR)": f"₹{r[4]:,.0f}",
            "Date": r[5],
        }
        for r in rows
    ]