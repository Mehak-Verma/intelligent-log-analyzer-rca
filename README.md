# Autonomous Intelligent Log Analyzer & RCA Engine

An end-to-end, offline AIOps pipeline that simulates distributed microservice telemetry, masks dynamic variables into structural templates, isolates anomalies using unsupervised machine learning (**TF-IDF + Isolation Forest**), and generates structured root-cause analysis (**RCA**) and remediation steps using a local Small Language Model (**Ollama `phi3:mini`**).

Designed with **0% cloud exfiltration**—sensitive system logs never leave the local machine.

---

## Key Features

- **Multi-Threaded Telemetry Simulator (`log_generator.py`):** Concurrently generates `INFO` and `ERROR` logs across `AUTH_SERVICE`, `PAYMENT_GATEWAY`, and `DATABASE_ENGINE`.
- **Pre-Compiled Regex Masking (`log_masker.py`):** Strips timestamps, IP addresses, transaction/token/user/session IDs, millisecond durations, and numeric noise into invariant structural templates.
- **Unsupervised Anomaly Detection (`anomaly_detector.py`):** Vectorizes masked templates with **TF-IDF** and runs **Isolation Forest** (`contamination=0.10`) to isolate rare systemic faults without labeled training data.
- **Offline SLM Root-Cause Analysis (`root_cause_analyzer.py`):** Deduplicates anomalies by masked template so each unique error class only calls **Ollama (`phi3:mini`)** once, dramatically cutting CPU inference time while producing structured `IDENTIFIED ISSUE`, `ROOT CAUSE`, and `REMEDIATION STEP` JSON reports.
- **Interactive Observability Console (`dashboard.py`):** Dark-mode **Streamlit** dashboard with color-coded service badges (`[DATABASE]`, `[SECURITY]`, `[PAYMENT]`), live search/filtering, `subprocess`-based pipeline orchestration, and runtime-computed evaluation metrics.

---

## Pipeline Architecture

```text
log_generator.py        -> Generates raw concurrent logs (system_output.log)
        |
        v
log_masker.py           -> Masks dynamic fields into templates (masked_templates.log)
        |
        v
anomaly_detector.py     -> TF-IDF + Isolation Forest isolation (detected_anomalies.txt)
        |
        v
root_cause_analyzer.py  -> Template-cached Ollama (phi3:mini) RCA (ai_incident_report.json)
        |
        v
dashboard.py            -> Streamlit triage UI & dynamic benchmarking
```

---

## Tech Stack

- **Language:** Python
- **Machine Learning:** `scikit-learn` (TF-IDF Vectorizer, Isolation Forest)
- **Local AI / SLM:** Ollama (`phi3:mini`)
- **Frontend & Visualization:** Streamlit, Matplotlib
- **Concurrency & Parsing:** `threading`, `subprocess`, pre-compiled `re`

---

## Project Structure

```text
intelligent-log-analyzer-rca/
├── assets/                     # (Optional) Dashboard screenshots
├── log_generator.py            # Multi-threaded microservice log simulator
├── log_masker.py               # Regex structural template masker
├── anomaly_detector.py         # TF-IDF + Isolation Forest anomaly detector
├── root_cause_analyzer.py      # Template-cached offline Ollama RCA engine
├── dashboard.py                # Dark-mode Streamlit observability console
├── system_output.log           # Sample raw telemetry
├── masked_templates.log        # Sample masked output
├── detected_anomalies.txt      # Sample isolated anomalies
├── ai_incident_report.json     # Sample AI-generated RCA output
├── requirements.txt            # Python dependencies
├── .gitignore                  # Excludes __pycache__, *.pyc, venv, etc.
└── README.md
```

---

## How to Run Locally

### 1. Prerequisites
- Python 3.9+
- [Ollama](https://ollama.com/) installed locally with the `phi3:mini` model pulled:

```bash
ollama pull phi3:mini
ollama serve
```

### 2. Installation

```bash
git clone https://github.com/Mehak-Verma/intelligent-log-analyzer-rca.git

cd intelligent-log-analyzer-rca
pip install -r requirements.txt
```

### 3. Launch the Dashboard

```bash
streamlit run dashboard.py
```

> *Sample output files (`system_output.log`, `detected_anomalies.txt`, `ai_incident_report.json`) are included so you can explore the full dashboard UI immediately without running Ollama.*