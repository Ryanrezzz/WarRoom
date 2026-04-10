"""Risk Agent — Challenges other agents' findings and identifies risks."""

import logging
import os
from typing import TYPE_CHECKING
from groq import Groq
from dotenv import load_dotenv

if TYPE_CHECKING:
    from graph.war_room_graph import WarRoomState

logger = logging.getLogger(__name__)


def _generate_risk_register(pm_analysis, data_analysis, marketing_analysis):
    """Generate a risk register with exactly 4 risks using Groq LLM."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    
    # Gather context from other agents
    pm_lean = pm_analysis.get("go_nogo_lean", "Unknown")
    failing_metrics = pm_analysis.get("metrics_failing", 0)
    anomaly_count = data_analysis.get("anomaly_count", 0)
    perception_risk = marketing_analysis.get("perception_risk", "Unknown")
    
    top_concerns = data_analysis.get("top_concerns", [])
    concern_names = [c["metric"] for c in top_concerns]
    
    payment_rate = pm_analysis.get("threshold_results", {}).get(
        "payment_success_rate", {}
    ).get("average", 1.0)
    
    if not api_key or api_key == "your_groq_api_key_here":
        logger.warning("No valid GROQ_API_KEY found. Using template risk register.")
        
        risk_register = [
            {
                "risk": f"Payment success rate has dropped to {payment_rate:.2%}, creating direct revenue impact "
                        f"and potential customer churn as users cannot complete purchases.",
                "severity": "HIGH",
                "mitigation": "Immediately investigate payment gateway timeout handling and deploy hotfix to "
                              "payment routing logic. Consider rolling back to v2.1.4 for payment flow."
            },
            {
                "risk": f"Crash rate has increased significantly with {anomaly_count} anomalies detected, "
                        f"indicating systemic stability issues in the new checkout flow.",
                "severity": "HIGH",
                "mitigation": "Enable enhanced crash reporting, identify top crash stack traces, and deploy "
                              "a stability patch within 12 hours."
            },
            {
                "risk": f"Customer perception risk is {perception_risk} with growing negative sentiment — "
                        f"prolonged exposure risks brand damage and app store rating drops.",
                "severity": "MEDIUM",
                "mitigation": "Proactively communicate known issues to affected users, offer compensation "
                              "for failed transactions, and accelerate the fix timeline."
            },
            {
                "risk": f"API latency degradation may worsen under increased load, creating cascading "
                        f"failures across dependent services and further degrading user experience.",
                "severity": "MEDIUM",
                "mitigation": "Scale backend infrastructure, enable circuit breakers on high-latency endpoints, "
                              "and set up real-time alerting for p95 latency breaches."
            }
        ]
        return risk_register
    
    client = Groq(api_key=api_key)
    
    context = (
        f"PM lean: {pm_lean}, Failing metrics: {failing_metrics}, "
        f"Top concerns: {concern_names}, Anomalies: {anomaly_count}, "
        f"Perception risk: {perception_risk}, Payment success rate avg: {payment_rate:.4f}"
    )
    
    prompt = (
        f"You are a Risk Analyst in a war room. Generate exactly 4 risks based on this data.\n\n"
        f"Context: {context}\n\n"
        f"For each risk, provide:\n"
        f"1. A specific risk description (1-2 sentences with numbers)\n"
        f"2. Severity: HIGH, MEDIUM, or LOW\n"
        f"3. A specific mitigation action\n\n"
        f"At least 2 risks must be HIGH severity. Payment issues must always be flagged as HIGH.\n"
        f"Return as a JSON array with keys: risk, severity, mitigation"
    )
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=600
    )
    
    import json
    content = response.choices[0].message.content.strip()
    
    # Try to parse JSON from response
    try:
        # Handle markdown code blocks
        if "```" in content:
            json_start = content.find("[")
            json_end = content.rfind("]") + 1
            content = content[json_start:json_end]
        risk_register = json.loads(content)
        if len(risk_register) != 4:
            raise ValueError("Expected exactly 4 risks")
    except (json.JSONDecodeError, ValueError):
        logger.warning("Failed to parse LLM risk register, falling back to template.")
        return _generate_risk_register.__wrapped__(pm_analysis, data_analysis, marketing_analysis)
    
    return risk_register


def risk_agent(state: "WarRoomState") -> "WarRoomState":
    """Risk Agent node — reviews all agent findings and produces risk register + recommendation."""
    logger.info("Risk Agent: Starting analysis...")
    
    pm_analysis = state.get("pm_analysis", {})
    data_analysis = state.get("data_analysis", {})
    marketing_analysis = state.get("marketing_analysis", {})
    
    # Generate risk register
    risk_register = _generate_risk_register(pm_analysis, data_analysis, marketing_analysis)
    
    # Check payment success rate — always HIGH risk if below 0.95
    payment_avg = pm_analysis.get("threshold_results", {}).get(
        "payment_success_rate", {}
    ).get("average", 1.0)
    
    payment_critical = payment_avg < 0.95
    
    # Identify contradictions
    pm_lean = pm_analysis.get("go_nogo_lean", "Unknown")
    perception_risk = marketing_analysis.get("perception_risk", "LOW")
    anomaly_count = data_analysis.get("anomaly_count", 0)
    
    contradictions = []
    if pm_lean == "Proceed" and perception_risk == "HIGH":
        contradictions.append(
            "PM recommends proceeding but customer perception risk is HIGH — this is dangerously optimistic."
        )
    if pm_lean == "Proceed" and anomaly_count > 5:
        contradictions.append(
            f"PM recommends proceeding despite {anomaly_count} detected anomalies — risk is being underplayed."
        )
    
    # Risk Agent's own recommendation
    high_risks = sum(1 for r in risk_register if r["severity"] == "HIGH")
    
    if payment_critical or high_risks >= 3:
        recommendation = "Roll Back"
    elif high_risks >= 2 or perception_risk == "HIGH":
        recommendation = "Pause"
    else:
        recommendation = "Proceed"
    
    # Override: payment below 0.95 is always at least Pause
    if payment_critical and recommendation == "Proceed":
        recommendation = "Pause"
    
    risk_analysis = {
        "risk_register": risk_register,
        "recommendation": recommendation,
        "payment_critical": payment_critical,
        "payment_avg": round(payment_avg, 4),
        "contradictions": contradictions,
        "high_risk_count": high_risks
    }
    
    logger.info(f"Risk Agent: Done. Recommendation = {recommendation}, HIGH risks = {high_risks}")
    
    return {**state, "risk_analysis": risk_analysis}
