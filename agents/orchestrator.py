"""Orchestrator — Final decision-maker that assembles all agent outputs into a decision."""

import json
import logging
import os
from typing import TYPE_CHECKING
from groq import Groq
from dotenv import load_dotenv

if TYPE_CHECKING:
    from graph.war_room_graph import WarRoomState

logger = logging.getLogger(__name__)


def _calculate_confidence(pm_analysis, risk_analysis):
    """Calculate confidence score from 0.0 to 1.0 based on passing metrics and risk severity."""
    score = 0.5
    
    # +0.1 for each passing metric (max +0.4 for the 6 threshold metrics)
    threshold_results = pm_analysis.get("threshold_results", {})
    passing = sum(1 for r in threshold_results.values() if r.get("passed", False))
    score += min(passing * 0.1, 0.4)
    
    # -0.15 for each HIGH risk, -0.05 for each MEDIUM risk
    risk_register = risk_analysis.get("risk_register", [])
    for risk in risk_register:
        severity = risk.get("severity", "LOW")
        if severity == "HIGH":
            score -= 0.15
        elif severity == "MEDIUM":
            score -= 0.05
    
    # Clamp between 0.1 and 0.95
    score = max(0.1, min(0.95, score))
    return round(score, 2)


def _determine_decision(pm_analysis, risk_analysis):
    """Apply decision rules based on PM and Risk agent recommendations."""
    pm_lean = pm_analysis.get("go_nogo_lean", "Pause")
    risk_rec = risk_analysis.get("recommendation", "Pause")
    
    # If Risk Agent says Roll Back → always Roll Back
    if risk_rec == "Roll Back":
        return "Roll Back"
    
    # If both say Pause → Pause
    if pm_lean == "Pause" and risk_rec == "Pause":
        return "Pause"
    
    # If PM says Proceed but Risk says Pause → Pause (conservative)
    if pm_lean == "Proceed" and risk_rec == "Pause":
        return "Pause"
    
    # If both say Proceed → Proceed
    if pm_lean == "Proceed" and risk_rec == "Proceed":
        return "Proceed"
    
    # Default: Pause (conservative fallback)
    return "Pause"


def _generate_rationale(decision, confidence, pm_analysis, data_analysis, marketing_analysis, risk_analysis):
    """Generate a 5-6 sentence rationale using Groq LLM."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    
    pm_lean = pm_analysis.get("go_nogo_lean", "Unknown")
    risk_rec = risk_analysis.get("recommendation", "Unknown")
    failing = pm_analysis.get("metrics_failing", 0)
    anomalies = data_analysis.get("anomaly_count", 0)
    perception = marketing_analysis.get("perception_risk", "Unknown")
    
    high_risks = risk_analysis.get("high_risk_count", 0)
    payment_avg = risk_analysis.get("payment_avg", 0)
    
    if not api_key or api_key == "your_groq_api_key_here":
        logger.warning("No valid GROQ_API_KEY found. Using template rationale.")
        return (
            f"After comprehensive analysis by all war room agents, the final decision is to {decision}. "
            f"The PM Agent assessed {failing} out of 6 tracked metrics as failing their success thresholds, "
            f"leading to a '{pm_lean}' lean. "
            f"The Data Analyst identified {anomalies} statistical anomalies across the 10-day post-launch window, "
            f"confirming a pattern of systemic degradation. "
            f"Customer perception risk was assessed as {perception} by the Marketing Agent, "
            f"with negative feedback centered around checkout freezing and payment failures. "
            f"The Risk Agent independently recommended '{risk_rec}' after identifying {high_risks} HIGH severity risks, "
            f"particularly noting that payment success rate averaged {payment_avg:.2%}, below the 95% threshold. "
            f"With a confidence score of {confidence}, the war room concludes that immediate corrective action is required "
            f"before the launch can safely proceed."
        )
    
    client = Groq(api_key=api_key)
    
    prompt = (
        f"You are the War Room Orchestrator making a final launch decision. Write exactly 5-6 sentences "
        f"explaining the rationale for the decision: '{decision}' with confidence {confidence}.\n\n"
        f"Key facts:\n"
        f"- PM lean: {pm_lean}, {failing} metrics failing\n"
        f"- {anomalies} anomalies detected\n"
        f"- Perception risk: {perception}\n"
        f"- Risk recommendation: {risk_rec}, {high_risks} HIGH risks\n"
        f"- Payment success rate: {payment_avg:.4f}\n\n"
        f"Reference specific numbers. Be decisive and professional."
    )
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=500
    )
    return response.choices[0].message.content.strip()


def _build_action_plan(decision, risk_analysis, marketing_analysis):
    """Build concrete action plan based on the decision."""
    actions = []
    
    if decision in ("Roll Back", "Pause"):
        actions.append({
            "action": "Initiate rollback to v2.1.4 for the checkout flow",
            "owner": "Engineering",
            "deadline": "Within 2 hours"
        })
        actions.append({
            "action": "Investigate payment gateway timeout handling and deploy hotfix",
            "owner": "Engineering",
            "deadline": "Within 6 hours"
        })
        actions.append({
            "action": "Send internal incident update to all stakeholders",
            "owner": "Product",
            "deadline": "Within 1 hour"
        })
        actions.append({
            "action": "Publish customer-facing status update on known issues",
            "owner": "Marketing",
            "deadline": "Within 3 hours"
        })
        actions.append({
            "action": "Set up enhanced monitoring for crash rate and payment metrics",
            "owner": "Engineering",
            "deadline": "Within 4 hours"
        })
    else:
        actions.append({
            "action": "Continue monitoring all metrics with hourly check-ins",
            "owner": "Engineering",
            "deadline": "Ongoing for 48 hours"
        })
        actions.append({
            "action": "Prepare rollback plan as contingency",
            "owner": "Engineering",
            "deadline": "Within 4 hours"
        })
        actions.append({
            "action": "Address top customer complaint themes in next patch",
            "owner": "Product",
            "deadline": "Within 24 hours"
        })
    
    return actions


def orchestrator(state: "WarRoomState") -> "WarRoomState":
    """Orchestrator node — final decision-maker for the war room."""
    logger.info("Orchestrator: Starting final decision process...")
    
    pm_analysis = state.get("pm_analysis", {})
    data_analysis = state.get("data_analysis", {})
    marketing_analysis = state.get("marketing_analysis", {})
    risk_analysis = state.get("risk_analysis", {})
    
    # Determine decision
    decision = _determine_decision(pm_analysis, risk_analysis)
    confidence = _calculate_confidence(pm_analysis, risk_analysis)
    
    # Generate rationale
    rationale_text = _generate_rationale(
        decision, confidence, pm_analysis, data_analysis, marketing_analysis, risk_analysis
    )
    
    # Confidence improvement suggestion
    if decision == "Roll Back":
        confidence_improvement = (
            "Confidence would improve if payment success rate returns above 95%, crash rate drops below 2.0, "
            "and API latency stabilizes under 600ms after a targeted hotfix and redeployment."
        )
    elif decision == "Pause":
        confidence_improvement = (
            "Confidence would improve with a successful hotfix for payment routing, crash rate reduction below 2.0, "
            "and a follow-up sentiment analysis showing negative feedback dropping below 25%."
        )
    else:
        confidence_improvement = (
            "Confidence would improve with 48 hours of stable metrics, positive customer feedback trend, "
            "and zero HIGH severity issues in the risk register."
        )
    
    # Build key drivers
    key_drivers = []
    
    # Metric references
    threshold_results = pm_analysis.get("threshold_results", {})
    for metric, result in threshold_results.items():
        if not result.get("passed", True):
            key_drivers.append(
                f"{metric.replace('_', ' ')} averaged {result['average']:.4f} "
                f"against threshold {result['threshold']}"
            )
    
    # Feedback reference
    sentiment = marketing_analysis.get("sentiment_summary", {})
    if sentiment:
        key_drivers.append(
            f"Customer sentiment: {sentiment.get('percentages', {}).get('negative', 0)}% negative "
            f"with {marketing_analysis.get('critical_feedback', {}).get('critical_count', 0)} critical entries"
        )
    
    # Anomaly reference
    key_drivers.append(
        f"{data_analysis.get('anomaly_count', 0)} statistical anomalies detected across 10-day analysis window"
    )
    
    # Feedback summary
    feedback_summary = sentiment.get("summary", "Sentiment data unavailable.")
    
    # Build action plan
    action_plan = _build_action_plan(decision, risk_analysis, marketing_analysis)
    
    # Assemble final output
    final_decision = {
        "decision": decision,
        "confidence_score": confidence,
        "confidence_improvement": confidence_improvement,
        "rationale": {
            "summary": rationale_text,
            "key_drivers": key_drivers,
            "feedback_summary": feedback_summary
        },
        "risk_register": risk_analysis.get("risk_register", []),
        "action_plan": action_plan,
        "communication_plan": marketing_analysis.get("communication_plan", {}),
        "agent_trace": {
            "pm_lean": pm_analysis.get("go_nogo_lean", "Unknown"),
            "risk_recommendation": risk_analysis.get("recommendation", "Unknown"),
            "metrics_failing": pm_analysis.get("metrics_failing", 0),
            "anomalies_detected": data_analysis.get("anomaly_count", 0),
            "perception_risk": marketing_analysis.get("perception_risk", "Unknown")
        }
    }
    
    # Save to output
    output_path = os.path.join(os.path.dirname(__file__), "..", "output", "final_decision.json")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(final_decision, f, indent=2)
    
    logger.info(f"Orchestrator: Done. Decision = {decision}, Confidence = {confidence}")
    logger.info(f"Orchestrator: Output saved to {output_path}")
    
    return {**state, "final_decision": final_decision}
