import os
import sys
import json
import ollama
from log_masker import robust_mask_log_line

ANOMALY_REPORT_FILE = "detected_anomalies.txt"
FINAL_DIAGNOSTIC_REPORT = "ai_incident_report.json"

def load_isolated_anomalies() -> list:
    """Reads anomalies isolated by the machine learning module."""
    if not os.path.exists(ANOMALY_REPORT_FILE):
        print(f"[-] Error: '{ANOMALY_REPORT_FILE}' not found. Run previous modules first.")
        sys.exit(1)
        
    with open(ANOMALY_REPORT_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f.readlines() if line.strip()]

def sanitize_ai_output(text: str) -> str:
    """Strips leaked instructions or trailing runaway text from small-model output."""
    if "---" in text:
        text = text.split("---")[0]
    return text.strip()

def analyze_anomalies_with_edge_ai():
    anomalies = load_isolated_anomalies()
    
    if not anomalies:
        print("[*] Diagnostic pipeline idle: Zero systemic anomalies present.")
        return

    # Deduplicate by masked template so identical error types only call Ollama once
    template_cache = {}
    unique_templates = []
    for log in anomalies:
        tpl = robust_mask_log_line(log)
        if tpl not in template_cache:
            template_cache[tpl] = None
            unique_templates.append((tpl, log))

    print(f"[*] Initializing Local Edge AI Engine.")
    print(f"[*] Found {len(anomalies)} total anomalies across {len(unique_templates)} unique template(s).")

    system_prompt = (
        "You are an elite Site Reliability Engineer (SRE) analyzing system anomalies. "
        "Return a concise, technical analysis using strictly one sentence per field, "
        "with no markdown, no filler, and no hypothetical scenarios:\n"
        "IDENTIFIED ISSUE: <1 short sentence>\n"
        "ROOT CAUSE: <1 short sentence>\n"
        "REMEDIATION STEP: <1 actionable command or step>"
    )

    for idx, (tpl, sample_log) in enumerate(unique_templates, 1):
        print(f"[*] Dispatching Unique Template #{idx}/{len(unique_templates)} to Phi-3...")
        user_prompt = f"Analyze this raw anomalous log line extracted from our system telemetry: {sample_log}"
        
        try:
            response = ollama.chat(
                model='phi3:mini',
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt}
                ],
                options={
                    'temperature': 0.1,
                    'num_predict': 250,
                    'repeat_penalty': 1.15,
                    'num_ctx': 1024
                }
            )
            
            ai_analysis = sanitize_ai_output(response['message']['content'])
            template_cache[tpl] = ai_analysis
            
        except Exception as ollama_error:
            print(f"[-] Communication crash with local Ollama runtime: {ollama_error}")
            print("[!] Ensure 'ollama serve' or the Ollama desktop application is active.")
            sys.exit(1)

    # Map cached diagnoses back to every raw anomaly
    diagnostic_results = []
    for idx, log in enumerate(anomalies, 1):
        tpl = robust_mask_log_line(log)
        diagnostic_results.append({
            "incident_id": f"INC-2026-{idx:03d}",
            "raw_telemetry": log,
            "ai_diagnostic": template_cache[tpl]
        })

    with open(FINAL_DIAGNOSTIC_REPORT, "w", encoding="utf-8") as f:
        json.dump(diagnostic_results, f, indent=4)
        
    print(f"\n[+] Local AI Analysis complete. Comprehensive incident report saved to '{FINAL_DIAGNOSTIC_REPORT}'.")

if __name__ == "__main__":
    analyze_anomalies_with_edge_ai()