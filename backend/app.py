"""
Lab 1 — Flask Backend API
يستقبل طلبات ويردّ بيانات مالية
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import os
import sys

# نضيف المسار باش نقدر نستورد modules أخرى
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db import init_db, get_db_connection
from models.sentiment import analyze_sentiment

app = Flask(__name__)
CORS(app)  # نسمح للـ frontend يكلم الـ backend

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "finance.db")


# ─────────────────────────────────────────
# 🏠 Route رئيسي — للتأكد أن السيرفر شاغل
# ─────────────────────────────────────────
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "✅ Server is running",
        "endpoints": ["/get-news", "/get-stocks", "/analyze"]
    })


# ─────────────────────────────────────────
# 📰 /get-news — يجيب الأخبار من قاعدة البيانات
# ─────────────────────────────────────────
@app.route("/get-news", methods=["GET"])
def get_news():
    company = request.args.get("company", "").upper()

    conn = get_db_connection(DB_PATH)
    if company:
        rows = conn.execute(
            "SELECT * FROM news WHERE company = ? ORDER BY date DESC LIMIT 20",
            (company,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM news ORDER BY date DESC LIMIT 50"
        ).fetchall()
    conn.close()

    news_list = [dict(row) for row in rows]
    return jsonify({
        "status": "ok",
        "count": len(news_list),
        "news": news_list
    })


# ─────────────────────────────────────────
# 📊 /get-stocks — يجيب أسعار الأسهم
# ─────────────────────────────────────────
@app.route("/get-stocks", methods=["GET"])
def get_stocks():
    symbol = request.args.get("symbol", "").upper()

    conn = get_db_connection(DB_PATH)
    if symbol:
        rows = conn.execute(
            "SELECT * FROM stocks WHERE symbol = ? ORDER BY date DESC LIMIT 30",
            (symbol,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM stocks ORDER BY date DESC LIMIT 100"
        ).fetchall()
    conn.close()

    stocks_list = [dict(row) for row in rows]
    return jsonify({
        "status": "ok",
        "count": len(stocks_list),
        "stocks": stocks_list
    })


# ─────────────────────────────────────────
# 🤖 /analyze — يحلل خبر بـ FinBERT
# ─────────────────────────────────────────
@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()

    if not data or "text" not in data:
        return jsonify({"error": "⚠️ أرسل JSON فيه حقل 'text'"}), 400

    text = data["text"].strip()
    if not text:
        return jsonify({"error": "⚠️ النص فارغ"}), 400

    result = analyze_sentiment(text)

    # نخزّن النتيجة في قاعدة البيانات
    conn = get_db_connection(DB_PATH)
    conn.execute(
        "INSERT INTO news (headline, company, sentiment, score, date) VALUES (?, ?, ?, ?, datetime('now'))",
        (text, data.get("company", "UNKNOWN"), result["label"], result["score"])
    )
    conn.commit()
    conn.close()

    return jsonify({
        "status": "ok",
        "text": text,
        "sentiment": result["label"],
        "score": round(result["score"], 4),
        "emoji": {"positive": "👍", "neutral": "😐", "negative": "👎"}.get(result["label"], "❓")
    })


# ─────────────────────────────────────────
# 🚀 تشغيل السيرفر
# ─────────────────────────────────────────
if __name__ == "__main__":
    init_db(DB_PATH)
    print("🚀 Flask server running on http://localhost:5000")
    app.run(debug=True, port=5000)
