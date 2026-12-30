import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import IsolationForest

MASKED_LOG_FILE = "masked_templates.log"
RAW_LOG_FILE = "system_output.log"
ANOMALY_REPORT_FILE = "detected_anomalies.txt"

def load_logs():
    if not os.path.exists(MASKED_LOG_FILE) or not os.path.exists(RAW_LOG_FILE):
        raise FileNotFoundError("Missing log source files. Please execute Week 1 scripts first.")
        
    with open(MASKED_LOG_FILE, "r") as f:
        masked_lines = [line.strip() for line in f.readlines()]
    with open(RAW_LOG_FILE, "r") as f:
        raw_lines = [line.strip() for line in f.readlines()]
        
    return masked_lines, raw_lines

def run_ml_pipeline():
    print("[*] Loading processed log pipelines into memory...")
    masked_lines, raw_lines = load_logs()
    
    # 1. Feature Engineering: Mathematical Vectorization via TF-IDF
    print("[*] Transforming structural text templates into numerical matrices...")
    vectorizer = TfidfVectorizer()
    X = vectorizer.fit_transform(masked_lines)
    
    # 2. Unsupervised Machine Learning Model Initialization
    # contamination=0.10 specifies we expect roughly 10% anomalies (matching our log generator)
    print("[*] Initializing Isolation Forest Unsupervised Classifier...")
    model = IsolationForest(contamination=0.10, random_state=42)
    
    # Fit the model and predict
    # Predictions return: 1 for normal data points, -1 for anomalies
    predictions = model.fit_predict(X)
    
    # 3. Structural Isolation & Extraction
    anomalies_detected = []
    print("\n--- DETECTED OPERATIONAL ANOMALIES ---")
    
    for idx, pred in enumerate(predictions):
        if pred == -1:
            raw_log = raw_lines[idx]
            masked_template = masked_lines[idx]
            
            # Prevent duplicate printing of identical systemic structural issues
            if raw_log not in anomalies_detected:
                anomalies_detected.append(raw_log)
                print(f"[ANOMALY ALERT] {raw_log}")

    # Write anomalies to a file for Week 3 Local AI (Ollama) processing
    with open(ANOMALY_REPORT_FILE, "w") as f:
        for anomaly in anomalies_detected:
            f.write(anomaly + "\n")
            
    print(f"\n[+] Statistical Analysis complete. Saved {len(anomalies_detected)} unique anomalies to '{ANOMALY_REPORT_FILE}'.")

if __name__ == "__main__":
    try:
        run_ml_pipeline()
    except Exception as e:
        print(f"[-] Execution Pipeline Failure: {e}")