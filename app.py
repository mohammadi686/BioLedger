import os
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, jsonify
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

supabase: Client | None = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def require_db():
    if supabase is None:
        return jsonify({
            "error": "Supabase credentials missing. Set SUPABASE_URL and SUPABASE_KEY in Environment Variables."
        }), 500
    return None


@app.route("/")
def index():
    return render_template("index.html", db_connected=(supabase is not None))


@app.route("/api/departments", methods=["GET"])
def get_departments():
    err = require_db()
    if err:
        return err
    try:
        res = supabase.table("departments").select("*").order("dept_name").execute()
        return jsonify(res.data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    err = require_db()
    if err:
        return err
    try:
        supabase.rpc("refresh_green_score", {}).execute()

        leaderboard = supabase.table("mv_department_green_score").select("*").execute().data
        ledger = (
            supabase.table("carbon_savings_ledger")
            .select("*")
            .order("logged_at", desc=True)
            .limit(10)
            .execute()
            .data
        )
        assets = supabase.table("assets").select("asset_id, category").execute().data

        total_co2 = round(sum(float(row.get("total_co2_saved_kg") or 0) for row in leaderboard), 2)
        total_ewaste = round(sum(float(row.get("total_ewaste_diverted_kg") or 0) for row in leaderboard), 2)

        return jsonify({
            "total_assets": len(assets),
            "total_co2_saved_kg": total_co2,
            "total_ewaste_diverted_kg": total_ewaste,
            "trees_equivalent": round(total_co2 / 21.77, 1),
            "leaderboard": leaderboard,
            "recent_ledger": ledger,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/assets", methods=["GET"])
def list_assets():
    err = require_db()
    if err:
        return err
    try:
        res = (
            supabase.table("assets")
            .select("*, departments(dept_name)")
            .order("asset_id", desc=True)
            .execute()
        )
        return jsonify(res.data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/assets", methods=["POST"])
def create_asset():
    err = require_db()
    if err:
        return err
    data = request.get_json() or {}
    try:
        payload = {
            "asset_tag": data["asset_tag"].strip().upper(),
            "asset_name": data["asset_name"].strip(),
            "category": data["category"].strip(),
            "weight_kg": float(data["weight_kg"]),
            "embodied_carbon_kg": float(data["embodied_carbon_kg"]),
            "dept_id": int(data["dept_id"]),
        }
        res = supabase.table("assets").insert(payload).execute()
        new_asset = res.data[0]

        now_iso = datetime.now(timezone.utc).isoformat()
        supabase.table("asset_lifecycle_temporal").insert({
            "asset_id": new_asset["asset_id"],
            "status": "IN_USE",
            "valid_period": f"[{now_iso},infinity)",
            "notes": "Registered via BioLedger Portal",
        }).execute()

        supabase.rpc("refresh_green_score", {}).execute()
        return jsonify({"message": "Asset registered successfully.", "asset": new_asset}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/lifecycle", methods=["POST"])
def log_lifecycle_event():
    err = require_db()
    if err:
        return err
    data = request.get_json() or {}
    try:
        asset_id = int(data["asset_id"])
        status = data["status"]
        notes = data.get("notes", "").strip()
        start_date = data.get("valid_from")

        now_utc = datetime.now(timezone.utc)
        today_str = now_utc.strftime("%Y-%m-%d")

        if not start_date or start_date == today_str:
            new_start_dt = now_utc
        else:
            new_start_dt = datetime.fromisoformat(f"{start_date}T00:00:00+05:30").astimezone(timezone.utc)

        existing = (
            supabase.table("asset_lifecycle_temporal")
            .select("event_id, valid_period")
            .eq("asset_id", asset_id)
            .execute()
            .data
        )
        for row in existing:
            vp = row.get("valid_period", "")
            if vp.endswith(",)") or vp.endswith(",infinity)"):
                lower_str = vp.split(",")[0].lstrip("[").strip('"')
                lower_dt = datetime.fromisoformat(lower_str.replace(" ", "T"))
                if new_start_dt <= lower_dt:
                    new_start_dt = lower_dt + timedelta(seconds=1)
                supabase.table("asset_lifecycle_temporal").update({
                    "valid_period": f"[{lower_dt.isoformat()},{new_start_dt.isoformat()})"
                }).eq("event_id", row["event_id"]).execute()

        supabase.table("asset_lifecycle_temporal").insert({
            "asset_id": asset_id,
            "status": status,
            "valid_period": f"[{new_start_dt.isoformat()},infinity)",
            "notes": notes or f"Transitioned to {status}",
        }).execute()

        supabase.rpc("refresh_green_score", {}).execute()
        return jsonify({"message": f"Lifecycle updated to {status}. Carbon trigger fired!"}), 201
    except Exception as e:
        return jsonify({"error": f"Failed to log transition: {str(e)}"}), 400


@app.route("/api/time-travel", methods=["GET"])
def time_travel():
    err = require_db()
    if err:
        return err
    date_str = request.args.get("date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    target_ts = f"{date_str}T12:00:00+05:30"
    try:
        res = supabase.rpc("get_assets_as_of", {"target_ts": target_ts}).execute()
        return jsonify({"date": date_str, "records": res.data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
