# War Room Multi-Agent System

A multi-agent decision support system built with LangGraph that simulates a product launch war room. Five specialized AI agents independently analyze post-launch metrics, user feedback, and risk factors, then arrive at a collective go/no-go decision with a detailed rationale, risk register, and action plan.

The system processes a 10-day post-launch dataset for "Smart Checkout Flow v2" and produces a structured decision output that captures the reasoning of each agent, making the decision process transparent and auditable.

---

## Architecture

The system follows a sequential agent pipeline orchestrated by LangGraph:

```
START → PM Agent → Data Analyst → Marketing Agent → Risk Agent → Orchestrator → END
```

The **PM Agent** evaluates whether key product metrics meet predefined success thresholds and frames an initial go/no-go lean. The **Data Analyst Agent** performs statistical anomaly detection and trend analysis across the full metric time series. The **Marketing Agent** assesses customer perception by analyzing sentiment distribution and flagging critical feedback, then drafts internal and external communications. The **Risk Agent** acts as the devil's advocate — it reviews all prior agent outputs, identifies contradictions or underplayed risks, and produces a formal risk register. Finally, the **Orchestrator** applies a conservative decision framework that weighs the PM and Risk recommendations, computes a confidence score, and assembles the complete output.

LangGraph was chosen because it provides a clean state-passing mechanism between agents, making each agent's contribution to the final decision fully traceable. The sequential graph structure ensures each downstream agent can build on prior analysis, while the TypedDict state schema enforces a contract between all nodes. The decision logic is deliberately conservative — if the Risk Agent recommends a rollback, that always overrides, because in a real war room, ignoring risk signals is more costly than being cautious.

---

## Setup

This project requires Python 3.9 or newer.

**1. Create and activate the virtual environment:**

```bash
python -m venv ml_env
source ml_env/bin/activate
```

If the `ml_env` already exists at the workspace root, activate it with:

```bash
source ../../ml_env/bin/activate
```

**2. Install dependencies:**

```bash
pip install -r requirements.txt
```

**3. Configure the API key:**

Create or edit the `.env` file in the `war_room/` directory with your Groq API key:

```
GROQ_API_KEY=your_groq_api_key_here
```

You can obtain a free API key at [console.groq.com](https://console.groq.com). The system uses the Llama 3.3 70B model via Groq's inference API. If no valid API key is present, agents will fall back to template-based narratives and the system will still run end-to-end.

---

## How to Run

```bash
cd Assignment/war_room
python main.py
```

On a successful run, the console will display timestamped logs from each agent as it executes, followed by a clean summary block:

```
============================================================
  WAR ROOM DECISION: Roll Back
  CONFIDENCE: 0.2
============================================================
  Full output saved to: output/final_decision.json
  Trace log saved to:   output/run_trace.log
============================================================
```

The decision will be one of **Proceed**, **Pause**, or **Roll Back**, with a confidence score between 0.1 and 0.95.

---

## Output Files

### `output/final_decision.json`

Contains the complete structured decision output with:

- **decision** — the final verdict (Proceed / Pause / Roll Back)
- **confidence_score** — a numeric score reflecting how confident the system is in its recommendation
- **rationale** — a multi-sentence narrative explaining the reasoning, along with key metric-backed drivers and a feedback summary
- **risk_register** — four explicitly defined risks with severity and mitigation actions
- **action_plan** — concrete next steps with ownership and deadlines
- **communication_plan** — ready-to-send internal Slack message and external customer message
- **agent_trace** — a snapshot of each agent's individual recommendation, useful for auditing how the decision was reached

### `output/run_trace.log`

A timestamped log of the entire pipeline execution. Each line records when an agent started, what it found, and when it finished. This file is useful for debugging, performance analysis, and understanding the execution flow. The log captures both agent-level events and HTTP requests to the LLM API.

---

## Project Structure

```
war_room/
├── .env                          # API keys (not committed to version control)
├── main.py                       # Entry point — run this
├── requirements.txt              # Python dependencies
├── data/
│   ├── metrics.json              # 10-day post-launch metrics
│   ├── feedback.json             # 30 user feedback entries
│   └── release_notes.md          # Smart Checkout Flow v2 release info
├── agents/
│   ├── __init__.py
│   ├── pm_agent.py               # Threshold evaluation + go/no-go lean
│   ├── data_analyst_agent.py     # Anomaly detection + trend analysis
│   ├── marketing_agent.py        # Sentiment analysis + communications
│   ├── risk_agent.py             # Cross-agent risk review + register
│   └── orchestrator.py           # Final decision + confidence scoring
├── tools/
│   ├── __init__.py
│   ├── metric_tools.py           # aggregate_metrics() + detect_anomalies()
│   └── sentiment_tools.py        # summarize_sentiment() + flag_critical_feedback()
├── graph/
│   ├── __init__.py
│   └── war_room_graph.py         # LangGraph state graph wiring
└── output/
    ├── final_decision.json       # Generated decision output
    └── run_trace.log             # Execution trace
```
