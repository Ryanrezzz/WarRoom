"""War Room Multi-Agent System — Entry Point.

Run with: python main.py
"""

import json
import logging
import os
import sys

from dotenv import load_dotenv

# Ensure we're running from the war_room directory regardless of where the script is called from
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)


def setup_logging():
    """Configure logging to both console and file."""
    os.makedirs("output", exist_ok=True)
    
    log_format = "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root_logger.addHandler(console_handler)
    
    # File handler
    file_handler = logging.FileHandler("output/run_trace.log", mode="w")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root_logger.addHandler(file_handler)
    
    return root_logger


def load_data():
    """Load all data files."""
    with open("data/metrics.json") as f:
        metrics_data = json.load(f)
    
    with open("data/feedback.json") as f:
        feedback_data = json.load(f)
    
    with open("data/release_notes.md") as f:
        release_notes = f.read()
    
    return metrics_data, feedback_data, release_notes


def main():
    # Load environment variables
    load_dotenv()
    
    # Setup logging
    logger = setup_logging()
    logger.info("=" * 60)
    logger.info("WAR ROOM MULTI-AGENT SYSTEM — STARTING")
    logger.info("=" * 60)
    
    # Check API key
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        logger.warning("No valid GROQ_API_KEY found in .env — agents will use template narratives.")
    else:
        logger.info("GROQ_API_KEY loaded successfully.")
    
    # Load data
    logger.info("Loading data files...")
    metrics_data, feedback_data, release_notes = load_data()
    logger.info(f"Loaded: {len(metrics_data['days'])} days of metrics, "
                f"{len(feedback_data['feedback'])} feedback entries")
    
    # Initialize state
    initial_state = {
        "metrics_data": metrics_data,
        "feedback_data": feedback_data,
        "release_notes": release_notes,
        "pm_analysis": {},
        "data_analysis": {},
        "marketing_analysis": {},
        "risk_analysis": {},
        "final_decision": {}
    }
    
    # Run the graph
    logger.info("Invoking War Room graph...")
    from graph.war_room_graph import war_room_graph
    
    final_state = war_room_graph.invoke(initial_state)
    
    # Extract results
    decision = final_state["final_decision"]
    
    # Print clean summary
    print("\n")
    print("=" * 60)
    print(f"  WAR ROOM DECISION: {decision['decision']}")
    print(f"  CONFIDENCE: {decision['confidence_score']}")
    print("=" * 60)
    print(f"  Full output saved to: output/final_decision.json")
    print(f"  Trace log saved to:   output/run_trace.log")
    print("=" * 60)
    print()
    
    logger.info("War Room session complete.")


if __name__ == "__main__":
    main()
