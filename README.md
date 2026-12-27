# FlytBase Drone Security Analyst Agent

AI-powered Drone Security Analyst Agent for docked drone monitoring of a fixed property.
Processes simulated drone telemetry and video frames, identifies objects and security events,
generates alerts, and supports historical search and question answering.

For a comprehensive system overview, architecture, schema, testing details, and design decisions, please refer to the **[Technical Report](docs/technical_report.md)**.

## Project Status

**Stage 9 complete:** All 9 stages implemented, fully tested (`23 passed in 0.89s`), and documented.

## Setup & Running the Dashboard

1. Clone or open this folder.

2. Create a Python virtual environment (recommended):

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Configure environment:

   ```powershell
   copy .env.example .env
   ```

5. **Launch the Streamlit Dashboard:**

   ```powershell
   streamlit run src/app.py
   ```

6. Run pytest tests:

   ```powershell
   pytest -v
   ```

## Folder Structure

```
flytbase-drone-security-agent/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── docs/
│   └── technical_report.md  # Detailed technical report (Stage 9)
├── src/
│   ├── __init__.py
│   ├── config.py            # Basic configuration (paths, env vars)
│   ├── storage.py           # SQLite database & CRUD
│   ├── simulator.py         # Telemetry & frame simulation
│   ├── frame_processor.py   # Object extraction
│   ├── security_rules.py    # Rule evaluation
│   ├── alert_engine.py      # Alert generation & deduplication
│   ├── search.py            # Frame search by object & time
│   └── app.py               # Streamlit dashboard
├── tests/                   # pytest test suites
└── data/                    # SQLite DB
```

## Technology Stack

- Python 3.11+
- Streamlit (dashboard)
- SQLite (persistent storage)
- Pytest (testing)

## License

Prototype — FlytBase hiring assignment.