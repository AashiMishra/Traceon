
import requests
import time
import json

from pathlib import Path
from datetime import datetime, timezone


# --------------------------------
# CONFIGURATION
# --------------------------------

BASE_URL = "http://127.0.0.1:8001"

NORMAL_DURATION = 180  # 3 minutes
FAULT_DURATION = 60    # 1 minute

ROUNDS = 63

OUTPUT_FILE = (
    Path(__file__).parent / "dataset" / "faults.json"
)

faults = []


# --------------------------------
# HELPER FUNCTIONS
# --------------------------------

def current_time():
    return datetime.now(timezone.utc).isoformat()


def save_faults():

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(faults, file, indent=4)


def send_request(endpoint, method="GET"):

    try:

        url = BASE_URL + endpoint

        if method == "POST":
            response = requests.post(url, timeout=10)
        else:
            response = requests.get(url, timeout=10)

        print(f"{endpoint} -> {response.status_code}")

        return response.status_code

    except requests.RequestException as error:

        print("Request failed:", error)
        return None


# --------------------------------
# TRAFFIC PHASE
# --------------------------------

def run_phase(phase_name, duration, fault_type=None):

    print(f"\nStarting: {phase_name}")

    start_time = current_time()
    start_clock = time.monotonic()

    request_count = 0

    while time.monotonic() - start_clock < duration:

        if fault_type == "http_500":

            send_request("/fail")

        elif fault_type == "slow_response":

            send_request("/slow")

        else:

            # Vary normal application traffic
            if request_count % 2 == 0:
                send_request("/products")

            else:
                send_request("/orders", "POST")

        request_count += 1

        time.sleep(0.5)

    end_time = current_time()

    print(f"Completed: {phase_name}")
    print("Requests attempted:", request_count)

    if fault_type:

        faults.append({
            "phase": phase_name,
            "fault_type": fault_type,
            "label": "anomaly",
            "start_time": start_time,
            "end_time": end_time
        })

        # Save after every fault so progress is not lost
        save_faults()


# --------------------------------
# MAIN
# --------------------------------

def main():

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Start a fresh experiment label file
    save_faults()

    print("\nTRACEON LARGE DATASET GENERATOR")

    print("Rounds:", ROUNDS)
    print("Normal duration:", NORMAL_DURATION)
    print("Fault duration:", FAULT_DURATION)

    print(
        "Estimated duration:",
        ROUNDS * 8,
        "minutes"
    )

    for round_number in range(1, ROUNDS + 1):

        print(f"\n========== ROUND {round_number}/{ROUNDS} ==========")

        run_phase(
            "normal_before_error",
            NORMAL_DURATION
        )

        run_phase(
            "http_500_fault",
            FAULT_DURATION,
            "http_500"
        )

        run_phase(
            "normal_after_error",
            NORMAL_DURATION
        )

        run_phase(
            "slow_response_fault",
            FAULT_DURATION,
            "slow_response"
        )

    save_faults()

    print("\nTRAFFIC GENERATION COMPLETED!")

    print("Total fault periods:", len(faults))

    print("Labels saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
