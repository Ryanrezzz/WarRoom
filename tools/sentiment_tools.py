"""Sentiment analysis tools for the War Room system."""

import json
import os
import re
from collections import Counter


CRITICAL_KEYWORDS = ["freeze", "fail", "crash", "error", "broken", "payment"]
COMPLAINT_KEYWORDS = {
    "freezing": ["freeze", "froze", "freezing", "frozen"],
    "payment_failure": ["payment", "pay", "credit card", "transaction"],
    "slow_performance": ["slow", "loading", "takes forever", "5 seconds"],
    "crashes": ["crash", "crashed", "crashes", "crashing", "restart"],
    "errors": ["error", "broken", "fail", "failed", "wrong"]
}


def summarize_sentiment(feedback_data):
    """Analyze feedback sentiment distribution and identify complaint themes.
    
    Returns counts, percentages, top complaint themes, and a summary string.
    """
    entries = feedback_data["feedback"]
    total = len(entries)
    
    counts = Counter(entry["sentiment_label"] for entry in entries)
    positive = counts.get("positive", 0)
    neutral = counts.get("neutral", 0)
    negative = counts.get("negative", 0)
    
    percentages = {
        "positive": round(positive / total * 100, 1),
        "neutral": round(neutral / total * 100, 1),
        "negative": round(negative / total * 100, 1)
    }
    
    # Identify complaint themes from negative feedback
    negative_texts = [
        entry["text"].lower()
        for entry in entries
        if entry["sentiment_label"] == "negative"
    ]
    
    theme_counts = {}
    for theme, keywords in COMPLAINT_KEYWORDS.items():
        count = 0
        for text in negative_texts:
            if any(kw in text for kw in keywords):
                count += 1
        if count > 0:
            theme_counts[theme] = count
    
    # Top 3 complaint themes
    top_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    top_themes_list = [{"theme": t[0], "mentions": t[1]} for t in top_themes]
    
    # Summary string
    dominant = max(counts, key=counts.get)
    summary_text = (
        f"Overall sentiment is predominantly {dominant} with {negative} out of {total} "
        f"responses expressing dissatisfaction ({percentages['negative']}%). "
        f"The most recurring complaints center around {', '.join(t[0].replace('_', ' ') for t in top_themes[:2])}, "
        f"suggesting systemic issues with the recent update."
    )
    
    return {
        "total_feedback": total,
        "counts": {"positive": positive, "neutral": neutral, "negative": negative},
        "percentages": percentages,
        "top_complaint_themes": top_themes_list,
        "summary": summary_text
    }


def flag_critical_feedback(feedback_data):
    """Flag feedback entries containing critical issue keywords.
    
    Returns critical entries and a count of unique issues.
    """
    entries = feedback_data["feedback"]
    critical_entries = []
    matched_keywords_set = set()
    
    for entry in entries:
        text_lower = entry["text"].lower()
        matched = [kw for kw in CRITICAL_KEYWORDS if kw in text_lower]
        if matched:
            critical_entries.append({
                "id": entry["id"],
                "text": entry["text"],
                "sentiment_label": entry["sentiment_label"],
                "matched_keywords": matched
            })
            matched_keywords_set.update(matched)
    
    return {
        "critical_feedback": critical_entries,
        "critical_count": len(critical_entries),
        "unique_issues": len(matched_keywords_set),
        "issue_types": list(matched_keywords_set)
    }


if __name__ == "__main__":
    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "feedback.json")
    with open(data_path) as f:
        feedback_data = json.load(f)
    
    print("=" * 60)
    print("SENTIMENT SUMMARY")
    print("=" * 60)
    summary = summarize_sentiment(feedback_data)
    print(f"Total feedback: {summary['total_feedback']}")
    print(f"Counts: {summary['counts']}")
    print(f"Percentages: {summary['percentages']}")
    print(f"Top complaint themes: {summary['top_complaint_themes']}")
    print(f"Summary: {summary['summary']}")
    
    print("\n" + "=" * 60)
    print("CRITICAL FEEDBACK")
    print("=" * 60)
    critical = flag_critical_feedback(feedback_data)
    print(f"Critical entries: {critical['critical_count']}")
    print(f"Unique issue types: {critical['unique_issues']} — {critical['issue_types']}")
    for entry in critical["critical_feedback"]:
        print(f"\n  [ID {entry['id']}] ({entry['sentiment_label']})")
        print(f"  Keywords: {entry['matched_keywords']}")
        print(f"  \"{entry['text'][:80]}...\"" if len(entry["text"]) > 80 else f"  \"{entry['text']}\"")
