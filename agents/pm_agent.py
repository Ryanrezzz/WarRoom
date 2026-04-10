"""PM Agent — Evaluates launch against success thresholds and makes go/no-go recommendation."""

import logging
import os
from typing import TYPE_CHECKING
from groq import Groq
from dotenv import load_dotenv
from tools.metric_tools import aggregate_metrics

if TYPE_CHECKING:
    from graph.war_room_graph import WarRoomState

logger = logging.getLogger(__name__)

THRESHOLDS = {
    "activation_conversion": 0.40,
    "d1_retention": 0.35,
    "payment_success_rate": 0.95,
    "crash_rate": 2.0,
    "api_latency_p95": 600,
    "support_ticket_volume": 150,
}

# Metrics where LOWER is better (above threshold = failing)
INVERSE_METRICS = {"crash_rate", "api_latency_p95", "support_ticket_volume"}


def _evaluate_threshold(metric, avg_value, threshold):
    """Check if a metric passes its threshold."""
    if metric in INVERSE_METRICS:
        return avg_value <= threshold
    return avg_value >= threshold


def _generate_narrative(threshold_results, go_nogo_lean, failing_count):
    """Generate a 3-sentence PM narrative using Groq LLM."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        logger.warning("No valid GROQ_API_KEY found. Using template narrative.")
        passing = [m for m, r in threshold_results.items() if r["passed"]]
        failing = [m for m, r in threshold_results.items() if not r["passed"]]
        return (
            f"The PM assessment indicates a '{go_nogo_lean}' stance based on {failing_count} metrics failing thresholds. "
            f"Key concerns include {', '.join(failing)} which are outside acceptable ranges. "
            f"Metrics performing within bounds include {', '.join(passing[:3])}, providing some confidence in core functionality."
        )
    
    client = Groq(api_key=api_key)
    
    results_text = "\n".join(
        f"- {m}: avg={r['average']:.4f}, threshold={r['threshold']}, {'PASS' if r['passed'] else 'FAIL'}"
        for m, r in threshold_results.items()
    )
    
    prompt = (
        f"You are a Product Manager evaluating a product launch. Based on the following threshold comparison results, "
        f"write exactly 3 sentences summarizing your position. Your lean is: {go_nogo_lean}.\n\n"
        f"Threshold Results:\n{results_text}\n\n"
        f"Failing metrics: {failing_count}. Write a concise, professional PM narrative."
    )
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=300
    )
    return response.choices[0].message.content.strip()


def pm_agent(state: "WarRoomState") -> "WarRoomState":
    """PM Agent node — evaluates metrics against thresholds and recommends go/no-go."""
    logger.info("PM Agent: Starting analysis...")
    
    metrics_data = state["metrics_data"]
    summary = aggregate_metrics(metrics_data)
    
    threshold_results = {}
    failing_count = 0
    
    for metric, threshold in THRESHOLDS.items():
        avg_value = summary[metric]["average"]
        passed = _evaluate_threshold(metric, avg_value, threshold)
        if not passed:
            failing_count += 1
        threshold_results[metric] = {
            "average": avg_value,
            "threshold": threshold,
            "passed": passed,
            "trend": summary[metric]["trend"]
        }
    
    # Go/No-Go lean
    if failing_count <= 2:
        go_nogo_lean = "Proceed"
    elif failing_count <= 4:
        go_nogo_lean = "Pause"
    else:
        go_nogo_lean = "Roll Back"
    
    narrative = _generate_narrative(threshold_results, go_nogo_lean, failing_count)
    
    pm_analysis = {
        "thresholds": THRESHOLDS,
        "threshold_results": threshold_results,
        "metrics_failing": failing_count,
        "go_nogo_lean": go_nogo_lean,
        "narrative": narrative
    }
    
    logger.info(f"PM Agent: Done. Lean = {go_nogo_lean}, Failing = {failing_count}")
    
    return {**state, "pm_analysis": pm_analysis}
