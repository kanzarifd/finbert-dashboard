"""
Lab 5 — Tests
يتأكد أن كل شيء يخدم صح
"""

import pytest
import sys, os, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db import init_db, get_db_connection
from models.sentiment import analyze_sentiment
from backend.app import app as flask_app


# ─────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────
@pytest.fixture
def tmp_db(tmp_path):
    db_path = str(tmp_path / "test_finance.db")
    init_db(db_path)
    return db_path

@pytest.fixture
def client(tmp_db):
    flask_app.config["TESTING"] = True
    # نشير للـ DB التجريبية
    import backend.app as app_module
    app_module.DB_PATH = tmp_db
    with flask_app.test_client() as c:
        yield c


# ─────────────────────────────────────────
# 🗄️ Lab 2 — Database Tests
# ─────────────────────────────────────────
class TestDatabase:
    def test_init_creates_tables(self, tmp_db):
        conn = get_db_connection(tmp_db)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        names = {t[0] for t in tables}
        assert "news"   in names
        assert "stocks" in names
        conn.close()

    def test_seed_data_inserted(self, tmp_db):
        conn = get_db_connection(tmp_db)
        news_count   = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
        stocks_count = conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0]
        assert news_count   > 0, "يلزم يكون في أخبار"
        assert stocks_count > 0, "يلزم يكون في أسهم"
        conn.close()

    def test_insert_news(self, tmp_db):
        conn = get_db_connection(tmp_db)
        conn.execute(
            "INSERT INTO news (headline, company, sentiment, score) VALUES (?,?,?,?)",
            ("Test headline", "TEST", "positive", 0.9)
        )
        conn.commit()
        row = conn.execute("SELECT * FROM news WHERE company='TEST'").fetchone()
        assert row is not None
        assert row["headline"] == "Test headline"
        conn.close()


# ─────────────────────────────────────────
# 🤖 Lab 3 — Sentiment Tests
# ─────────────────────────────────────────
class TestSentiment:
    def test_positive_news(self):
        result = analyze_sentiment("Tesla profits increase by 20%")
        assert result["label"] in ("positive", "neutral", "negative")
        assert 0.0 <= result["score"] <= 1.0

    def test_negative_news(self):
        result = analyze_sentiment("Company faces massive losses and layoffs")
        assert result["label"] in ("positive", "neutral", "negative")
        assert 0.0 <= result["score"] <= 1.0

    def test_empty_text(self):
        result = analyze_sentiment("")
        assert result["label"] == "neutral"

    def test_output_structure(self):
        result = analyze_sentiment("Apple revenue remains stable")
        assert "label" in result
        assert "score" in result
        assert result["label"] in ("positive", "neutral", "negative")


# ─────────────────────────────────────────
# 🧪 Lab 1 — Flask API Tests
# ─────────────────────────────────────────
class TestFlaskAPI:
    def test_home_endpoint(self, client):
        res = client.get("/")
        assert res.status_code == 200
        data = res.get_json()
        assert "status" in data

    def test_get_news_all(self, client):
        res = client.get("/get-news")
        assert res.status_code == 200
        data = res.get_json()
        assert "news"  in data
        assert "count" in data

    def test_get_news_by_company(self, client):
        res = client.get("/get-news?company=TSLA")
        assert res.status_code == 200
        data = res.get_json()
        for item in data["news"]:
            assert item["company"] == "TSLA"

    def test_get_stocks(self, client):
        res = client.get("/get-stocks")
        assert res.status_code == 200
        data = res.get_json()
        assert "stocks" in data

    def test_analyze_valid(self, client):
        res = client.post("/analyze",
                          json={"text": "Tesla profits surge 30%", "company": "TSLA"},
                          content_type="application/json")
        assert res.status_code == 200
        data = res.get_json()
        assert "sentiment" in data
        assert "score"     in data
        assert "emoji"     in data

    def test_analyze_missing_text(self, client):
        res = client.post("/analyze", json={}, content_type="application/json")
        assert res.status_code == 400

    def test_analyze_empty_text(self, client):
        res = client.post("/analyze", json={"text": "  "},
                          content_type="application/json")
        assert res.status_code == 400
