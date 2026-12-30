import os
import time
import random
import threading
from datetime import datetime

# Configuration
LOG_FILE = "system_output.log"
RUN_DURATION_SECONDS = 30  # Simulates for 30 seconds

# Thread-safe lock for writing to a single file from multiple threads
log_lock = threading.Lock()

# Log templates for simulation
SERVICES = {
    "AUTH_SERVICE": {
        "info": [
            "User login successful for session user_{} from IP {}",
            "Token token_{} refreshed successfully.",
            "User profile requested for user_{}."
        ],
        "error": [
            "Unauthorized access attempt detected from IP {} for token_{}",
            "Password validation failed for user_{} due to timeout."
        ]
    },
    "PAYMENT_GATEWAY": {
        "info": [
            "Transaction txn_{} initiated for amount ${}",
            "Payment gateway handshake successful with provider IP {}",
            "Invoice compiled for txn_{}."
        ],
        "error": [
            "Transaction txn_{} declined: Insufficient funds.",
            "Gateway timeout connecting to external provider IP {}."
        ]
    },
    "DATABASE_ENGINE": {
        "info": [
            "Connection pool expanded. Active connections: {}",
            "Query optimization executed in {}ms for session_{}."
        ],
        "error": [
            "Deadlock detected on transaction txn_{}. Rolling back.",
            "Connection lost to replica node IP {}. Retrying."
        ]
    }
}

def generate_logs_for_service(service_name):
    """Simulates a single microservice generating continuous logs."""
    start_time = time.time()
    
    while time.time() - start_time < RUN_DURATION_SECONDS:
        # 90% chance of an INFO log, 10% chance of an ERROR log (the anomalies)
        log_type = "INFO" if random.random() > 0.10 else "ERROR"
        
        timestamp = datetime.now().isoformat()
        thread_id = threading.get_ident()
        
        # Select dynamic template variables
        ip = f"192.168.1.{random.randint(10, 254)}"
        rand_id = random.randint(1000, 9999)
        metric = random.randint(10, 500)
        
        if log_type == "INFO":
            raw_msg = random.choice(SERVICES[service_name]["info"])
        else:
            raw_msg = random.choice(SERVICES[service_name]["error"])
            
        # Format strings safely based on placeholders needed
        try:
            if raw_msg.count("{}") == 1:
                message = raw_msg.format(rand_id)
            elif raw_msg.count("{}") == 2:
                message = raw_msg.format(rand_id, ip) if "IP" in raw_msg else raw_msg.format(rand_id, metric)
        except Exception:
            message = "Fallback log context initialization failure event."

        # Construct structural syslog standard line
        log_line = f"[{timestamp}] [{service_name}] [{thread_id}] [{log_type}] - {message}\n"
        
        # Thread-safe file writing
        with log_lock:
            with open(LOG_FILE, "a") as f:
                f.write(log_line)
                
        # Simulate variable network/processing delay
        time.sleep(random.uniform(0.1, 0.5))

if __name__ == "__main__":
    # Ensure log file starts fresh
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
        
    print(f"[*] Starting Concurrency Engine. Compiling real-time logs to '{LOG_FILE}'...")
    
    threads = []
    for service in SERVICES.keys():
        t = threading.Thread(target=generate_logs_for_service, args=(service,))
        threads.append(t)
        t.start()
        
    for t in threads:
        t.join()
        
    print("[+] Structural Log Generation phase complete.")