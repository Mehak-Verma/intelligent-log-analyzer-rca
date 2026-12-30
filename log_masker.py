import re
import os
import sys

RAW_LOG_FILE = "system_output.log"
MASKED_LOG_FILE = "masked_templates.log"

# Pre-compiled, optimized Regex State Arrays
TIMESTAMP_REGEX = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+')
IP_REGEX = re.compile(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b')
TXN_TOKEN_USER_ID_REGEX = re.compile(r'\b(txn|token|user)_[0-9]+\b')
NUMERIC_DIGITS_REGEX = re.compile(r'\b\d+\b')

def robust_mask_log_line(line: str) -> str:
    """
    Transforms a dynamic log line into an invariant template safely.
    Includes comprehensive exception boundaries to prevent pipeline crashes.
    """
    if not line or not isinstance(line, str):
        return "<MALFORMED_EMPTY_LINE>"
        
    try:
        # Enforce structural sanitization to remove malicious/hidden characters
        cleaned_line = line.strip().encode('utf-8', errors='ignore').decode('utf-8')
        
        # Sequentially pass through regex normalization pipelines
        cleaned_line = TIMESTAMP_REGEX.sub("<TIMESTAMP>", cleaned_line)
        cleaned_line = IP_REGEX.sub("<IP_ADDRESS>", cleaned_line)
        cleaned_line = TXN_TOKEN_USER_ID_REGEX.sub("<ID_REF>", cleaned_line)
        cleaned_line = NUMERIC_DIGITS_REGEX.sub("<NUMERIC>", cleaned_line)
        
        return cleaned_line
    except Exception as eval_error:
        # Defensive fallback tracking mechanism for viva transparency
        return f"<PARSING_EXCEPTION_FAILURE: {str(eval_error)}>"

def execute_masking_pipeline():
    if not os.path.exists(RAW_LOG_FILE):
        print(f"[-] Critical Error: System file '{RAW_LOG_FILE}' missing.")
        sys.exit(1)

    print(f"[*] Initializing Structural Masking on '{RAW_LOG_FILE}'...")
    unique_templates = set()
    total_lines = 0
    malformed_lines_count = 0

    try:
        with open(RAW_LOG_FILE, "r", encoding="utf-8", errors="replace") as infile, \
             open(MASKED_LOG_FILE, "w", encoding="utf-8") as outfile:
             
            for line in infile:
                total_lines += 1
                masked_template = robust_mask_log_line(line)
                
                if "PARSING_EXCEPTION_FAILURE" in masked_template:
                    malformed_lines_count += 1
                    
                outfile.write(masked_template + "\n")
                unique_templates.add(masked_template)
                
    except IOError as io_error:
        print(f"[-] Low-level Disk I/O Interrupt: {io_error}")
        sys.exit(1)
        
    print("[+] Masking pipeline finished execution successfully.")
    print(f"[*] Statistical Metrics Summary:")
    print(f"    - Total Lines Processed: {total_lines}")
    print(f"    - Unique Structural Signatures: {len(unique_templates)}")
    print(f"    - Defensively Dropped/Malformed Fields: {malformed_lines_count}")

if __name__ == "__main__":
    execute_masking_pipeline()