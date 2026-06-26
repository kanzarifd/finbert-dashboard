"""
Lab 3 — FinBERT Sentiment Analysis
يستخدم FinBERT باش يحلل الأخبار المالية
"""

from typing import Dict

# ──────────────────────────────────────────────────────────
# نجرب نحمّل FinBERT — إذا ما كانش مثبّت نستخدم fallback
# ──────────────────────────────────────────────────────────
try:
    from transformers import pipeline
    _sentiment_pipeline = pipeline(
        "text-classification",
        model="ProsusAI/finbert",
        tokenizer="ProsusAI/finbert"
    )
    _USE_FINBERT = True
    print("✅ FinBERT loaded successfully")
except Exception as e:
    _USE_FINBERT = False
    print(f"⚠️  FinBERT not available ({e}), using rule-based fallback")


# ──────────────────────────────────────────────────────────
# Fallback بسيط بالكلمات
# ──────────────────────────────────────────────────────────
_POSITIVE_WORDS = {
    "increase", "profit", "surge", "record", "beat", "growth",
    "gain", "rise", "boom", "strong", "up", "high", "success",
    "revenue", "outperform", "rally", "win", "soar", "expand"
}
_NEGATIVE_WORDS = {
    "decrease", "loss", "drop", "fall", "decline", "miss",
    "investigation", "disruption", "slow", "down", "low", "fail",
    "lawsuit", "fine", "layoff", "cut", "crisis", "warning", "risk"
}


def _rule_based_sentiment(text: str) -> Dict:
    """Fallback بالكلمات إذا ما كانش FinBERT"""
    words = set(text.lower().split())
    pos = len(words & _POSITIVE_WORDS)
    neg = len(words & _NEGATIVE_WORDS)

    if pos > neg:
        return {"label": "positive", "score": 0.6 + min(pos * 0.05, 0.35)}
    elif neg > pos:
        return {"label": "negative", "score": 0.6 + min(neg * 0.05, 0.35)}
    else:
        return {"label": "neutral", "score": 0.55}


def analyze_sentiment(text: str) -> Dict:
    """
    يحلل النص المالي ويرجع:
    {
        "label": "positive" | "neutral" | "negative",
        "score": float  (0.0 → 1.0)
    }
    """
    if not text or not text.strip():
        return {"label": "neutral", "score": 0.5}

    if _USE_FINBERT:
        try:
            result = _sentiment_pipeline(text[:512])[0]
            label = result["label"].lower()
            # FinBERT يرجع: positive / neutral / negative
            return {"label": label, "score": result["score"]}
        except Exception as e:
            print(f"⚠️  FinBERT inference error: {e}")

    # Fallback
    return _rule_based_sentiment(text)


# ──────────────────────────────────────────────────────────
# تجربة مباشرة من command line
# ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    examples = [
        "Tesla profits increase by 20% this quarter",
        "Apple faces major supply chain disruptions",
        "Microsoft Azure revenue remains stable",
    ]
    print("\n📊 FinBERT Sentiment Analysis Demo")
    print("=" * 50)
    for text in examples:
        result = analyze_sentiment(text)
        emoji = {"positive": "👍", "neutral": "😐", "negative": "👎"}[result["label"]]
        print(f"{emoji} [{result['label'].upper():8s}] {result['score']:.2f} | {text}")
