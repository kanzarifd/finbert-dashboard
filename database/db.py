"""
Lab 2 — SQLite Database
يخزّن الأخبار وأسعار الأسهم
"""

import sqlite3
import os


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """يفتح connection لقاعدة البيانات"""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # باش نرجع دicts بدل tuples
    return conn


def init_db(db_path: str):
    """ينشئ الجداول إذا ما كانوش موجودين"""
    conn = get_db_connection(db_path)

    # ─── جدول الأخبار ───
    conn.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            headline  TEXT    NOT NULL,
            company   TEXT    DEFAULT 'UNKNOWN',
            sentiment TEXT    DEFAULT 'neutral',
            score     REAL    DEFAULT 0.0,
            date      TEXT    DEFAULT (datetime('now'))
        )
    """)

    # ─── جدول أسعار الأسهم ───
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stocks (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT    NOT NULL,
            price  REAL    NOT NULL,
            change REAL    DEFAULT 0.0,
            volume INTEGER DEFAULT 0,
            date   TEXT    DEFAULT (datetime('now'))
        )
    """)

    conn.commit()

    # ─── نحشو ببيانات تجريبية إذا الجداول فارغة ───
    _seed_sample_data(conn)
    conn.close()
    print(f"✅ Database initialized at: {db_path}")


def _seed_sample_data(conn: sqlite3.Connection):
    """يضيف بيانات تجريبية للتطوير"""

    news_count = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
    if news_count == 0:
        sample_news = [
            ("Tesla profits increase by 20% this quarter",    "TSLA", "positive", 0.95),
            ("Apple faces supply chain disruptions in Asia",  "AAPL", "negative", 0.87),
            ("Microsoft Azure revenue remains stable",        "MSFT", "neutral",  0.76),
            ("Amazon announces record Black Friday sales",    "AMZN", "positive", 0.91),
            ("Google faces antitrust investigation in EU",   "GOOGL", "negative", 0.83),
            ("NVIDIA GPU demand surges amid AI boom",        "NVDA", "positive", 0.98),
            ("Meta earnings beat analyst expectations",      "META", "positive", 0.89),
            ("Netflix subscriber growth slows in Q3",       "NFLX", "negative", 0.72),
        ]
        conn.executemany(
            "INSERT INTO news (headline, company, sentiment, score) VALUES (?, ?, ?, ?)",
            sample_news
        )

    stocks_count = conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0]
    if stocks_count == 0:
        sample_stocks = [
            ("TSLA",  248.50,  +5.2,  32_000_000),
            ("AAPL",  189.30,  -1.8,  55_000_000),
            ("MSFT",  415.70,  +2.1,  21_000_000),
            ("AMZN",  178.90,  +3.5,  28_000_000),
            ("GOOGL", 168.40,  -0.9,  18_000_000),
            ("NVDA",  875.30, +12.4,  42_000_000),
            ("META",  490.20,  +4.7,  25_000_000),
            ("NFLX",  628.10,  -2.3,  12_000_000),
        ]
        conn.executemany(
            "INSERT INTO stocks (symbol, price, change, volume) VALUES (?, ?, ?, ?)",
            sample_stocks
        )

    conn.commit()
