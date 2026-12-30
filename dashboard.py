import streamlit as st
import os
import json
import subprocess
import sys
import matplotlib.pyplot as plt
from sklearn.metrics import precision_score, recall_score, f1_score

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Cluster Observability & Triage Console",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- ENTERPRISE DARK-MODE CSS ---
st.markdown("""
    <style>
        /* Base Canvas */
        .stApp {
            background-color: #0d1117;
            color: #c9d1d9;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background-color: #090d13;
            border-right: 1px solid #21262d;
        }

        /* KPI Metric Cards */
        div[data-testid="stMetric"] {
            background-color: #161b22;
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 18px 20px;
            min-height: 130px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: border-color 0.2s ease;
        }
        div[data-testid="stMetric"]:hover {
            border-color: #58a6ff;
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.78rem;
            color: #8b949e;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.6px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.9rem;
            color: #f0f6fc;
            font-weight: 700;
        }
        div[data-testid="stMetricDelta"] {
            font-size: 0.8rem;
        }

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 16px;
            border-bottom: 1px solid #21262d;
            margin-bottom: 12px;
        }
        .stTabs [data-baseweb="tab"] {
            height: 44px;
            background-color: transparent;
            border: none;
            color: #8b949e;
            font-size: 0.95rem;
            font-weight: 500;
            padding: 0 12px;
        }
        .stTabs [aria-selected="true"] {
            color: #58a6ff !important;
            border-bottom: 2px solid #58a6ff !important;
        }

        /* Accordion Cards */
        div[data-testid="stExpander"] {
            background-color: #161b22;
            border: 1px solid #30363d;
            border-radius: 8px;
            margin-bottom: 10px;
            overflow: hidden;
        }
        div[data-testid="stExpander"]:hover {
            border-color: #484f58;
        }
        .streamlit-expanderHeader {
            color: #e6edf3 !important;
            font-size: 0.93rem !important;
            font-weight: 500 !important;
        }

        /* Colored Service Badges */
        .badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.4px;
            margin-right: 8px;
        }
        .badge-db { background: rgba(56, 139, 253, 0.15); color: #58a6ff; border: 1px solid rgba(56, 139, 253, 0.4); }
        .badge-sec { background: rgba(248, 81, 73, 0.15); color: #f85149; border: 1px solid rgba(248, 81, 73, 0.4); }
        .badge-pay { background: rgba(210, 153, 34, 0.15); color: #d29922; border: 1px solid rgba(210, 153, 34, 0.4); }
        .badge-sys { background: rgba(139, 148, 158, 0.15); color: #8b949e; border: 1px solid rgba(139, 148, 158, 0.4); }

        /* Diagnosis Box */
        .rca-card {
            background-color: #0d1117;
            border-left: 3px solid #3ebd93;
            border-radius: 4px;
            padding: 14px 16px;
            margin-top: 8px;
            font-size: 0.92rem;
            line-height: 1.6;
        }
        .rca-label {
            color: #3ebd93;
            font-weight: 600;
        }

        /* Primary Button */
        .stButton > button {
            background-color: #238636;
            color: #ffffff;
            border: 1px solid rgba(240, 246, 252, 0.12);
            border-radius: 6px;
            font-weight: 600;
            padding: 10px 16px;
            transition: background-color 0.2s ease;
        }
        .stButton > button:hover {
            background-color: #2ea043;
        }
    </style>
""", unsafe_allow_html=True)

RAW_LOG_FILE = "system_output.log"
ANOMALY_REPORT_FILE = "detected_anomalies.txt"
FINAL_DIAGNOSTIC_REPORT = "ai_incident_report.json"


def classify_service(log_text: str):
    if "[DATABASE_ENGINE]" in log_text:
        return "DATABASE", "badge-db"
    if "[AUTH_SERVICE]" in log_text:
        return "SECURITY", "badge-sec"
    if "[PAYMENT_GATEWAY]" in log_text:
        return "PAYMENT", "badge-pay"
    return "SYSTEM", "badge-sys"


def parse_rca(diagnostic_text: str):
    issue, root_cause, remediation = "", "", ""
    for line in diagnostic_text.splitlines():
        clean = line.strip().replace("`", "")
        if clean.startswith("IDENTIFIED ISSUE:"):
            issue = clean.replace("IDENTIFIED ISSUE:", "").strip()
        elif clean.startswith("ROOT CAUSE:"):
            root_cause = clean.replace("ROOT CAUSE:", "").strip()
        elif clean.startswith("REMEDIATION STEP:"):
            remediation = clean.replace("REMEDIATION STEP:", "").strip()
    return issue, root_cause, remediation


def calculate_metrics():
    if not os.path.exists(RAW_LOG_FILE):
        return None

    with open(RAW_LOG_FILE, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    if not lines:
        return None

    ground_truth = [1 if ("[ERROR]" in line or "Unauthorized" in line) else 0 for line in lines]
    keyword_preds = [1 if "[ERROR]" in line else 0 for line in lines]

    detected_set = set()
    if os.path.exists(ANOMALY_REPORT_FILE):
        with open(ANOMALY_REPORT_FILE, "r", encoding="utf-8") as f:
            detected_set = {line.strip() for line in f if line.strip()}

    ml_preds = [1 if line in detected_set else 0 for line in lines]

    return {
        "Baseline": {
            "Precision": precision_score(ground_truth, keyword_preds, zero_division=0),
            "Recall": recall_score(ground_truth, keyword_preds, zero_division=0),
            "F1": f1_score(ground_truth, keyword_preds, zero_division=0),
        },
        "ML_Pipeline": {
            "Precision": precision_score(ground_truth, ml_preds, zero_division=0),
            "Recall": recall_score(ground_truth, ml_preds, zero_division=0),
            "F1": f1_score(ground_truth, ml_preds, zero_division=0),
        },
        "Total_Logs": len(lines),
    }


def run_stage(script_name: str):
    subprocess.run([sys.executable, script_name], check=True)


# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## Cluster Management")
    st.caption("Local AIOps orchestrator for unsupervised log anomaly detection & offline RCA.")
    st.divider()

    if st.button("Run Telemetry Analysis Pipeline", use_container_width=True):
        stages = [
            ("Generating microservice telemetry...", "log_generator.py"),
            ("Masking dynamic log templates...", "log_masker.py"),
            ("Running Isolation Forest detector...", "anomaly_detector.py"),
            ("Running offline SLM diagnostics...", "root_cause_analyzer.py"),
        ]
        try:
            with st.status("Executing pipeline stages...", expanded=True) as status:
                for label, script in stages:
                    st.write(label)
                    run_stage(script)
                status.update(label="Pipeline execution complete", state="complete", expanded=False)
            st.success("Telemetry synchronized.")
        except subprocess.CalledProcessError as e:
            st.error(f"Pipeline stage failed: `{e.cmd[-1]}` (exit code {e.returncode})")
        except FileNotFoundError as e:
            st.error(f"Missing script or Python runtime: {e}")

    st.divider()
    st.markdown("##### Environment")
    st.caption("• **Host:** `localhost` (air-gapped)")
    st.caption("• **ML Model:** `IsolationForest (TF-IDF)`")
    st.caption("• **SLM Engine:** `phi3:mini (Ollama)`")


# --- HEADER ---
st.markdown("## System Telemetry & Incident Response Console")
st.caption("Autonomous microservice log anomaly isolation and offline root-cause diagnosis.")
st.write("")

performance_data = calculate_metrics()

# --- KPI ROW ---
if performance_data:
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            label="Ingested Telemetry Events",
            value=f"{performance_data['Total_Logs']:,}",
            delta="Processed log buffer",
            delta_color="off"
        )

    with c2:
        inc_count = 0
        if os.path.exists(FINAL_DIAGNOSTIC_REPORT):
            with open(FINAL_DIAGNOSTIC_REPORT, "r", encoding="utf-8") as f:
                inc_count = len(json.load(f))
        st.metric(
            label="Detected Anomalies",
            value=inc_count,
            delta="Isolated faults",
            delta_color="inverse" if inc_count > 0 else "off"
        )

    with c3:
        ml_rec = performance_data["ML_Pipeline"]["Recall"] * 100
        base_rec = performance_data["Baseline"]["Recall"] * 100
        st.metric(
            label="Model Anomaly Recall",
            value=f"{ml_rec:.1f}%",
            delta=f"vs. {base_rec:.1f}% baseline",
            delta_color="normal"
        )

    with c4:
        st.metric(
            label="Cloud Exfiltration",
            value="0.0%",
            delta="100% local inference",
            delta_color="off"
        )

st.write("")

# --- TABS ---
tab1, tab2 = st.tabs(["Active Incidents", "Pipeline Evaluation"])

# --- TAB 1: INCIDENT TRIAGE ---
with tab1:
    st.markdown("#### System Incidents & Automated RCA")
    st.caption("Filter isolated anomalies by service or keyword to inspect raw logs and AI-generated diagnostics.")

    if os.path.exists(FINAL_DIAGNOSTIC_REPORT):
        with open(FINAL_DIAGNOSTIC_REPORT, "r", encoding="utf-8") as f:
            incidents = json.load(f)

        # Clean Filter Bar
        f_col1, f_col2 = st.columns([1, 2])
        with f_col1:
            selected_service = st.selectbox(
                "Filter by Service",
                options=["ALL", "DATABASE", "SECURITY", "PAYMENT", "SYSTEM"],
                index=0
            )
        with f_col2:
            search_query = st.text_input(
                "Search Logs / Diagnostics",
                placeholder="e.g., Deadlock, timeout, Unauthorized..."
            ).strip().lower()

        filtered_incidents = []
        for inc in incidents:
            log_text = inc.get("raw_telemetry", "")
            diag_text = inc.get("ai_diagnostic", "")
            tag, _ = classify_service(log_text)
            if selected_service != "ALL" and tag != selected_service:
                continue
            if search_query and search_query not in (log_text + " " + diag_text).lower():
                continue
            filtered_incidents.append(inc)

        st.caption(f"Showing **{len(filtered_incidents)}** of **{len(incidents)}** incidents.")

        if not filtered_incidents:
            st.info("No incidents match the current filters.")
        else:
            for inc in filtered_incidents:
                log_text = inc.get("raw_telemetry", "")
                incident_id = inc.get("incident_id", "INCIDENT")
                diagnostic_text = inc.get("ai_diagnostic", "").strip()
                tag, badge_class = classify_service(log_text)
                short_msg = log_text.split(" - ")[-1] if " - " in log_text else log_text

                with st.expander(f"[{tag}] {incident_id} — {short_msg}"):
                    st.markdown(
                        f'<span class="badge {badge_class}">{tag}</span>'
                        f'<span style="color:#8b949e;font-size:0.82rem;">ID: {incident_id}</span>',
                        unsafe_allow_html=True
                    )
                    st.markdown("**Raw Log Entry**")
                    st.code(log_text, language="log")

                    st.markdown("**Automated Root Cause Diagnosis**")
                    issue, root_cause, remediation = parse_rca(diagnostic_text)
                    if issue or root_cause or remediation:
                        st.markdown(
                            f"""
                            <div class="rca-card">
                                <div><span class="rca-label">Issue:</span> {issue or "N/A"}</div><br>
                                <div><span class="rca-label">Root Cause:</span> {root_cause or "N/A"}</div><br>
                                <div><span class="rca-label">Remediation:</span> {remediation or "N/A"}</div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(f'<div class="rca-card">{diagnostic_text}</div>', unsafe_allow_html=True)
    else:
        st.info("Pipeline report not found. Execute the analysis pipeline from the sidebar to inspect incidents.")

# --- TAB 2: EVALUATION ---
with tab2:
    st.markdown("#### Model vs. Keyword Baseline Benchmarking")
    st.caption("Live metrics computed from `system_output.log` and `detected_anomalies.txt`.")

    if performance_data:
        col_t1, col_t2 = st.columns([1, 1.15], gap="large")

        with col_t1:
            st.markdown("##### Detection Performance Index")
            st.markdown(f"""
            | Evaluation Metric | Keyword Baseline | ML Pipeline (Isolation Forest) |
            | :--- | :---: | :---: |
            | **Precision** | `{performance_data['Baseline']['Precision']:.2f}` | **`{performance_data['ML_Pipeline']['Precision']:.2f}`** |
            | **Recall** | `{performance_data['Baseline']['Recall']:.2f}` | **`{performance_data['ML_Pipeline']['Recall']:.2f}`** |
            | **F1-Score** | `{performance_data['Baseline']['F1']:.2f}` | **`{performance_data['ML_Pipeline']['F1']:.2f}`** |
            """)

            st.markdown("##### Engineering Notes")
            st.markdown(
                f"- **Dynamic Evaluation:** All scores are calculated at runtime against ground-truth telemetry flags (`[ERROR]` and `Unauthorized`).\n"
                f"- **Baseline Recall (`{performance_data['Baseline']['Recall']:.2f}`):** Keyword grep only catches explicit severity tags, missing contextual anomalies.\n"
                "- **Dimensional Control:** Pre-compiled regex masking collapses dynamic IDs and timestamps before TF-IDF vectorization."
            )

        with col_t2:
            st.markdown("##### Metric Breakdown Comparison")
            plt.style.use("dark_background")
            fig, ax = plt.subplots(figsize=(6.2, 3.6), facecolor="#0d1117")
            ax.set_facecolor("#0d1117")

            labels = ["Precision", "Recall", "F1-Score"]
            baseline_scores = [
                performance_data["Baseline"]["Precision"],
                performance_data["Baseline"]["Recall"],
                performance_data["Baseline"]["F1"],
            ]
            ml_scores = [
                performance_data["ML_Pipeline"]["Precision"],
                performance_data["ML_Pipeline"]["Recall"],
                performance_data["ML_Pipeline"]["F1"],
            ]

            x = list(range(len(labels)))
            width = 0.30

            b1 = ax.bar([p - width / 2 for p in x], baseline_scores, width, label="Keyword Baseline", color="#486581", alpha=0.95)
            b2 = ax.bar([p + width / 2 for p in x], ml_scores, width, label="Isolation Forest", color="#3ebd93", alpha=0.95)

            for bars in (b1, b2):
                for bar in bars:
                    h = bar.get_height()
                    ax.text(
                        bar.get_x() + bar.get_width() / 2,
                        h + 0.025,
                        f"{h:.2f}",
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        color="#c9d1d9",
                    )

            ax.set_ylabel("Score (0.0 - 1.0)", fontsize=9, color="#8b949e")
            ax.set_xticks(x)
            ax.set_xticklabels(labels, fontsize=9.5, color="#e6edf3")
            ax.set_ylim(0, 1.18)

            ax.legend(facecolor="#161b22", edgecolor="#30363d", labelcolor="#c9d1d9", fontsize=8.5, loc="upper right")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color("#30363d")
            ax.spines["bottom"].set_color("#30363d")
            ax.yaxis.grid(True, linestyle="--", alpha=0.2, color="#8b949e")

            st.pyplot(fig, use_container_width=True)
    else:
        st.info("No log file found. Run the pipeline from the sidebar to generate evaluation benchmarks.")