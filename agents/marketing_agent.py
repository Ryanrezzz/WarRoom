"""Marketing Agent — Evaluates customer perception and drafts communication."""

import logging
import os
from typing import TYPE_CHECKING
from groq import Groq
from dotenv import load_dotenv
from tools.sentiment_tools import summarize_sentiment, flag_critical_feedback

if TYPE_CHECKING:
    from graph.war_room_graph import WarRoomState

logger = logging.getLogger(__name__)


def _assess_perception_risk(sentiment_summary, critical_result):
    """Assess perception risk as HIGH, MEDIUM, or LOW."""
    negative_pct = sentiment_summary["percentages"]["negative"]
    critical_count = critical_result["critical_count"]
    
    if negative_pct > 40 or critical_count > 8:
        return "HIGH"
    elif negative_pct >= 25 or critical_count >= 4:
        return "MEDIUM"
    else:
        return "LOW"


def _generate_communications(sentiment_summary, critical_result, perception_risk):
    """Generate internal Slack and external customer messages using Groq LLM."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    
    top_themes = ", ".join(
        t["theme"].replace("_", " ") for t in sentiment_summary["top_complaint_themes"]
    )
    
    if not api_key or api_key == "your_groq_api_key_here":
        logger.warning("No valid GROQ_API_KEY found. Using template communications.")
        
        internal = (
            f"🚨 War Room Update: Customer perception risk is {perception_risk}. "
            f"We're seeing {sentiment_summary['percentages']['negative']}% negative sentiment "
            f"with {critical_result['critical_count']} critical feedback entries. "
            f"Top complaint themes: {top_themes}. "
            f"Recommend immediate triage of checkout and payment issues."
        )
        
        external = (
            f"We're aware some of you are experiencing issues with our checkout process "
            f"and we sincerely apologize for the inconvenience. "
            f"Our team is actively working on a fix and we expect improvements within the next 24 hours."
        )
        
        return internal, external
    
    client = Groq(api_key=api_key)
    
    context = (
        f"Sentiment: {sentiment_summary['percentages']}. "
        f"Critical feedback count: {critical_result['critical_count']}. "
        f"Top complaint themes: {top_themes}. "
        f"Perception risk: {perception_risk}."
    )
    
    # Internal message
    internal_prompt = (
        f"You are a marketing lead at a tech company. Write a 3-4 sentence internal Slack message "
        f"to the team about post-launch customer sentiment. Be honest about the issues.\n\n"
        f"Context: {context}"
    )
    
    internal_resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": internal_prompt}],
        temperature=0.4,
        max_tokens=250
    )
    internal = internal_resp.choices[0].message.content.strip()
    
    # External message
    external_prompt = (
        f"You are a customer communications manager. Write a 2-3 sentence customer-facing message "
        f"acknowledging issues without technical jargon. Be calm and reassuring.\n\n"
        f"Context: {context}"
    )
    
    external_resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": external_prompt}],
        temperature=0.4,
        max_tokens=200
    )
    external = external_resp.choices[0].message.content.strip()
    
    return internal, external


def marketing_agent(state: "WarRoomState") -> "WarRoomState":
    """Marketing Agent node — analyzes sentiment and drafts communications."""
    logger.info("Marketing Agent: Starting analysis...")
    
    feedback_data = state["feedback_data"]
    
    sentiment_summary = summarize_sentiment(feedback_data)
    critical_result = flag_critical_feedback(feedback_data)
    perception_risk = _assess_perception_risk(sentiment_summary, critical_result)
    
    internal_msg, external_msg = _generate_communications(
        sentiment_summary, critical_result, perception_risk
    )
    
    marketing_analysis = {
        "sentiment_summary": sentiment_summary,
        "critical_feedback": critical_result,
        "perception_risk": perception_risk,
        "communication_plan": {
            "internal": internal_msg,
            "external": external_msg
        }
    }
    
    logger.info(f"Marketing Agent: Done. Perception risk = {perception_risk}")
    
    return {**state, "marketing_analysis": marketing_analysis}
