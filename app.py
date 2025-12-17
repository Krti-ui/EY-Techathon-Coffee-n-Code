from flask import Flask, request, jsonify
from supabase import create_client, Client
from dotenv import load_dotenv
import os
from datetime import datetime
import requests

load_dotenv()

app = Flask(__name__)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

TABLE_NAME = "vehicle_telematics"

# 👉 Real n8n cloud webhook URL
N8N_WEBHOOK_URL = "https://krti-uix.app.n8n.cloud/webhook-test/sensor-update"


# ---------------------------------------------------
# 1. SENSOR UPDATE (POST)
# ---------------------------------------------------
@app.route("/api/sensor/update", methods=["POST"])
def update_sensor():
    data = request.json

    required = [
        "vehicle_id",
        "timestamp",
        "engine_temp",
        "intake_air_temp",
        "engine_vibration",
        "battery_voltage",
        "oil_pressure",
        "fuel_rate"
    ]

    # VALIDATION
    for r in required:
        if r not in data:
            return jsonify({"error": f"Missing field: {r}"}), 400

    # ---------------------------------------------------
    #  A. Insert raw data into Supabase
    # ---------------------------------------------------
    try:
        db_response = supabase.table(TABLE_NAME).insert(data).execute()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # ---------------------------------------------------
    #  B. Fault Detection Logic
    # ---------------------------------------------------
    fault_flag = False
    fault_reason = None

    if data["engine_temp"] > 95:
        fault_flag = True
        fault_reason = "Engine overheating"

    elif data["engine_vibration"] > 1.4:
        fault_flag = True
        fault_reason = "Abnormal engine vibration"

    elif data["battery_voltage"] < 11.5:
        fault_flag = True
        fault_reason = "Weak battery voltage"

    elif data["oil_pressure"] < 15:
        fault_flag = True
        fault_reason = "Oil pressure too low"

    elif data["fuel_rate"] > 9:
        fault_flag = True
        fault_reason = "High fuel consumption"

    # ---------------------------------------------------
    #  C. If fault detected → Trigger n8n webhook
    # ---------------------------------------------------
    if fault_flag:
        alert_payload = {
            "vehicle_id": data["vehicle_id"],
            "fault_reason": fault_reason,
            "latest_values": data
        }

        try:
            requests.post(N8N_WEBHOOK_URL, json=alert_payload, timeout=5)
            print("⚠️ Fault forwarded to n8n:", alert_payload)
        except Exception as e:
            print("❌ Failed to send fault to n8n:", e)

    return jsonify({
        "status": "ok",
        "inserted": db_response.data,
        "fault": fault_flag,
        "reason": fault_reason
    }), 200


# ---------------------------------------------------
# 2. GET LATEST DATA FOR DASHBOARD
# ---------------------------------------------------
@app.route("/api/sensor/latest", methods=["GET"])
def get_latest():
    vehicle_id = request.args.get("vehicle_id")

    if not vehicle_id:
        return jsonify({"error": "vehicle_id parameter required"}), 400

    try:
        resp = (
            supabase.table(TABLE_NAME)
            .select("*")
            .eq("vehicle_id", vehicle_id)
            .order("timestamp", desc=True)
            .limit(1)
            .execute()
        )

        if resp.data:
            return jsonify(resp.data[0]), 200
        else:
            return jsonify({"error": "No data found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ---------------------------------------------------
# 3. LOCAL WEBHOOK (Not used now — but kept)
# ---------------------------------------------------
@app.route("/api/alert/webhook", methods=["POST"])
def alert_webhook():
    data = request.json
    print("🚨 Local webhook triggered:", data)
    return jsonify({"status": "received"}), 200


# ---------------------------------------------------
# RUN SERVER
# ---------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
