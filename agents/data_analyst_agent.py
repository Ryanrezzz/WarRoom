"""Data Analyst Agent — Deep-dives into metrics, anomalies, and trends."""

import logging
import os
from typing import TYPE_CHECKING
from groq import Groq
from dotenv import load_dotenv
from tools.metric_tools import aggregate_metrics, detect_anomalies

if TYPE_CHECKING:
    from graph.war_room_graph import WarRoomState

logger = logging.getLogger(__name__)


def _identify_top_concerns(summary, anomalies):
    """Identify the top 3 most concerning metrics based on anomaly count and trend."""
    metric_scores = {}
    
    for metric, info in summary.items():
        score = 0
        anomaly_count = sum(1 for a in anomalies if a["metric"] == metric)
        score += anomaly_count * 2
        
        high_severity = sum(1 for a in anomalies if a["metric"] == metric and a["severity"] == "HIGH")
        score += high_severity * 3
        
        if info["trend"] == "degrading":
            score += 2
        
        if score > 0:
            metric_scores[metric] = {
                "concern_score": score,
                "anomaly_count": anomaly_count,
                "trend": info["trend"],
                "average": info["average"]
            }
    
    sorted_concerns = sorted(metric_scores.items(), key=lambda x: x[1]["concern_score"], reverse=True)
    return sorted_concerns[:3]


def _generate_narrative(summary, anomalies, top_concerns):
    """Generate a 4-5 sentence analytical narrative using Groq LLM."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    
    concerns_text = "\n".join(
        f"- {name}: score={info['concern_score']}, anomalies={info['anomaly_count']}, "
        f"trend={info['trend']}, avg={info['average']}"
        for name, info in top_concerns
    )
    
    anomaly_examples = "\n".join(
        f"- {a['metric']}: actual={a['actual_value']} on Day {a['day']} "
        f"(expected {a['expected_range']['low']}-{a['expected_range']['high']}), severity={a['severity']}"
        for a in anomalies[:6]
    )
    
    if not api_key or api_key == "your_groq_api_key_here":
        logger.warning("No valid GROQ_API_KEY found. Using template narrative.")
        top_names = [c[0] for c in top_concerns]
        worst = anomalies[0] if anomalies else None
        narrative = (
            f"Analysis of the 10-day post-launch data reveals significant degradation across multiple metrics. "
            f"The most concerning metrics are {', '.join(top_names)}, showing consistent downward trends. "
        )
        if worst:
            narrative += (
                f"{worst['metric'].replace('_', ' ')} peaked at {worst['actual_value']} on Day {worst['day']}, "
                f"well outside the expected range of {worst['expected_range']['low']}-{worst['expected_range']['high']}. "
            )
        narrative += (
            f"A total of {len(anomalies)} anomalous data points were detected across all metrics. "
            f"The data strongly suggests that the Smart Checkout Flow v2 launch has introduced regressions "
            f"that require immediate attention."
        )
        return narrative
    
    client = Groq(api_key=api_key)
    
    prompt = (
        f"You are a Data Analyst reviewing post-launch metrics. Write exactly 4-5 sentences with specific numbers.\n\n"
        f"Top concerns:\n{concerns_text}\n\n"
        f"Key anomalies:\n{anomaly_examples}\n\n"
        f"Total anomalies detected: {len(anomalies)}. Reference specific metric values and days in your analysis."
    )
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=400
    )
    return response.choices[0].message.content.strip()


def data_analyst_agent(state: "WarRoomState") -> "WarRoomState":
    """Data Analyst Agent node — performs deep metric and anomaly analysis."""
    logger.info("Data Analyst Agent: Starting analysis...")
    
    metrics_data = state["metrics_data"]
    summary = aggregate_metrics(metrics_data)
    anomalies = detect_anomalies(metrics_data)
    
    top_concerns = _identify_top_concerns(summary, anomalies)
    narrative = _generate_narrative(summary, anomalies, top_concerns)
    
    # Build trend summary
    trend_summary = {metric: info["trend"] for metric, info in summary.items()}
    
    data_analysis = {
        "metric_summary": summary,
        "anomalies": anomalies,
        "anomaly_count": len(anomalies),
        "top_concerns": [
            {"metric": name, **info} for name, info in top_concerns
        ],
        "trend_summary": trend_summary,
        "narrative": narrative
    }
    
    logger.info(f"Data Analyst Agent: Done. Anomalies = {len(anomalies)}, Top concerns = {[c[0] for c in top_concerns]}")
    
    return {**state, "data_analysis": data_analysis}
