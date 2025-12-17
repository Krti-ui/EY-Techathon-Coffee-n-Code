import csv
import random
import time
import requests
from datetime import datetime

API_URL = "http://127.0.0.1:5001/api/sensor/update"   # Your Flask endpoint
VEHICLE_ID = "V001"
CSV_FILE = "vehicle_data.csv"


# ------------------------------------------
# 1. CREATE CSV FILE + HEADERS
# ------------------------------------------
def init_csv():
    with open(CSV_FILE, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp",
            "engine_temp",
            "intake_air_temp",
            "engine_vibration",
            "battery_voltage",
            "oil_pressure",
            "fuel_rate",
            "fault_flag",
            "fault_reason"
        ])
    print("CSV initialized.")


# ------------------------------------------
# 2. GENERATE ONE ROW OF DATA
# ------------------------------------------
def generate_data():
    # Normal ranges
    engine_temp = random.uniform(70, 95)
    intake_temp = random.uniform(20, 45)
    vibration = random.uniform(0.2, 1.0)
    battery_voltage = random.uniform(12.2, 14.8)
    oil_pressure = random.uniform(25, 65)
    fuel_rate = random.uniform(2.0, 9.0)

    fault_flag = False
    fault_reason = None

    # Optional fault injection
    if random.random() < 0.05:   # 5% chance of fault
        fault_flag = True

        fault_type = random.choice([
            "Engine Overheating",
            "Low Oil Pressure",
            "Abnormal Vibration",
            "Battery Drop",
        ])

        if fault_type == "Engine Overheating":
            engine_temp = random.uniform(100, 130)

        elif fault_type == "Low Oil Pressure":
            oil_pressure = random.uniform(5, 15)

        elif fault_type == "Abnormal Vibration":
            vibration = random.uniform(3.0, 6.0)

        elif fault_type == "Battery Drop":
            battery_voltage = random.uniform(8.0, 10.5)

        fault_reason = fault_type

    return {
        "vehicle_id": VEHICLE_ID,
        "timestamp": datetime.utcnow().isoformat(),
        "engine_temp": engine_temp,
        "intake_air_temp": intake_temp,
        "engine_vibration": vibration,
        "battery_voltage": battery_voltage,
        "oil_pressure": oil_pressure,
        "fuel_rate": fuel_rate,
        "fault_flag": fault_flag,
        "fault_reason": fault_reason
    }


# ------------------------------------------
# 3. MAIN LOOP — SEND TO API + WRITE CSV
# ------------------------------------------
def stream_data():
    init_csv()

    while True:
        row = generate_data()

        # Write to CSV
        with open(CSV_FILE, mode="a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                row["timestamp"],
                row["engine_temp"],
                row["intake_air_temp"],
                row["engine_vibration"],
                row["battery_voltage"],
                row["oil_pressure"],
                row["fuel_rate"],
                row["fault_flag"],
                row["fault_reason"],
            ])

        # Send to Flask
        try:
            res = requests.post(API_URL, json=row)
            print("POST →", res.status_code, res.text)
        except Exception as e:
            print("POST FAILED:", e)

        time.sleep(2)   # send every 2 seconds


if __name__ == "__main__":
    stream_data()
