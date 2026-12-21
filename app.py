import os
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bioledger-eco-secret-key-2026")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

supabase: Client | None = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def seed_default_users():
    """Ensure default admin and user accounts exist for first-time login."""
    if supabase is None:
        return
    try:
        existing = supabase.table("app_users").select("username").execute().data
        usernames = {u["username"] for u in existing}
        if "admin" not in usernames:
            supabase.table("app_users").insert({
                "full_name": "Sustainability Admin",
                "username": "admin",
                "password_hash": generate_password_hash("admin123"),
                "role": "admin",
            }).execute()
        if "student" not in usernames:
            supabase.table("app_users").insert({
                "full_name": "Campus User",
                "username": "student",
                "password_hash": generate_password_hash("student123"),
                "role": "user",
            }).execute()
    except Exception:
        pass


seed_default_users()


def require_db():
    if supabase is None:
        return jsonify({"error": "Supabase credentials missing in Render Environment Variables."}), 500
    return None


def require_login():
    if "user" not in session:
        return jsonify({"error": "Please log in first."}), 401
    return None


def require_admin():
    if "user" not in session or session["user"].get("role") != "admin":
        return jsonify({"error": "Admin privileges required."}), 403
    return None


def close_and_insert_lifecycle(asset_id: int, status: str, notes: str, start_date: str | None = None):
    """Closes any open bitemporal valid_period and inserts the new state (fires carbon trigger)."""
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
        "notes": notes,
        "recorded_by": session["user"]["username"],
    }).execute()
    supabase.rpc("refresh_green_score", {}).execute()


@app.route("/")
def index():
    return render_template("index.html", db_connected=(supabase is not None))


# --- AUTHENTICATION ROUTES ---

@app.route("/api/me", methods=["GET"])
def me():
    return jsonify({"user": session.get("user")})


@app.route("/api/register", methods=["POST"])
def register():
    err = require_db()
    if err:
        return err
    data = request.get_json() or {}
    full_name = data.get("full_name", "").strip()
    username = data.get("username", "").strip().lower()
    password = data.get("password", "").strip()
    if not full_name or not username or len(password) < 4:
        return jsonify({"error": "Provide full name, username, and a password (min 4 chars)."}), 400
    try:
        supabase.table("app_users").insert({
            "full_name": full_name,
            "username": username,
            "password_hash": generate_password_hash(password),
            "role": "user",
        }).execute()
        return jsonify({"message": "Account created! You can now log in."}), 201
    except Exception:
        return jsonify({"error": "Username already taken."}), 400


@app.route("/api/login", methods=["POST"])
def login():
    err = require_db()
    if err:
        return err
    seed_default_users()
    data = request.get_json() or {}
    username = data.get("username", "").strip().lower()
    password = data.get("password", "").strip()
    try:
        res = supabase.table("app_users").select("*").eq("username", username).execute()
        if not res.data or not check_password_hash(res.data[0]["password_hash"], password):
            return jsonify({"error": "Invalid username or password."}), 401
        user = res.data[0]
        session["user"] = {
            "username": user["username"],
            "full_name": user["full_name"],
            "role": user["role"],
        }
        return jsonify({"message": f"Welcome, {user['full_name']}!", "user": session["user"]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("user", None)
    return jsonify({"message": "Logged out."})


# --- SHARED ROUTES (LOGGED-IN USERS & ADMINS) ---

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    err = require_db() or require_login()
    if err:
        return err
    try:
        supabase.rpc("refresh_green_score", {}).execute()
        leaderboard = supabase.table("mv_department_green_score").select("*").execute().data
        assets = supabase.table("assets").select("asset_id").execute().data
        pending = supabase.table("eco_requests").select("request_id").eq("approval_status", "PENDING").execute().data

        total_co2 = round(sum(float(r.get("total_co2_saved_kg") or 0) for r in leaderboard), 2)
        total_ewaste = round(sum(float(r.get("total_ewaste_diverted_kg") or 0) for r in leaderboard), 2)

        return jsonify({
            "total_assets": len(assets),
            "total_co2_saved_kg": total_co2,
            "total_ewaste_diverted_kg": total_ewaste,
            "trees_equivalent": round(total_co2 / 21.77, 1),
            "pending_requests": len(pending),
            "leaderboard": leaderboard,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/departments", methods=["GET"])
def get_departments():
    err = require_db() or require_login()
    if err:
        return err
    res = supabase.table("departments").select("*").order("dept_name").execute()
    return jsonify(res.data)


@app.route("/api/assets", methods=["GET"])
def list_assets():
    err = require_db() or require_login()
    if err:
        return err
    res = supabase.table("assets").select("*, departments(dept_name)").order("asset_id", desc=True).execute()
    return jsonify(res.data)


@app.route("/api/requests", methods=["GET"])
def list_requests():
    err = require_db() or require_login()
    if err:
        return err
    q = supabase.table("eco_requests").select("*, assets(asset_tag, asset_name)").order("request_id", desc=True)
    if session["user"]["role"] != "admin":
        q = q.eq("submitted_by", session["user"]["username"])
    return jsonify(q.execute().data)


@app.route("/api/requests", methods=["POST"])
def submit_request():
    err = require_db() or require_login()
    if err:
        return err
    data = request.get_json() or {}
    try:
        supabase.table("eco_requests").insert({
            "asset_id": int(data["asset_id"]),
            "submitted_by": session["user"]["username"],
            "requested_action": data["requested_action"],
            "reason": data["reason"].strip(),
            "approval_status": "PENDING",
        }).execute()
        return jsonify({"message": "Report submitted! Waiting for Admin approval."}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


# --- ADMIN-ONLY CONTROL ROUTES ---

@app.route("/api/admin/requests/<int:req_id>/<decision>", methods=["POST"])
def decide_request(req_id, decision):
    err = require_db() or require_admin()
    if err:
        return err
    if decision not in ("APPROVED", "REJECTED"):
        return jsonify({"error": "Invalid decision."}), 400
    try:
        req_row = supabase.table("eco_requests").select("*").eq("request_id", req_id).execute().data[0]
        supabase.table("eco_requests").update({"approval_status": decision}).eq("request_id", req_id).execute()

        if decision == "APPROVED":
            close_and_insert_lifecycle(
                asset_id=req_row["asset_id"],
                status=req_row["requested_action"],
                notes=f"Approved user report by {req_row['submitted_by']}: {req_row['reason']}",
            )
            return jsonify({"message": "Request APPROVED & Carbon Trigger fired!"})
        return jsonify({"message": "Request REJECTED."})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/assets", methods=["POST"])
def create_asset():
    err = require_db() or require_admin()
    if err:
        return err
    data = request.get_json() or {}
    try:
        res = supabase.table("assets").insert({
            "asset_tag": data["asset_tag"].strip().upper(),
            "asset_name": data["asset_name"].strip(),
            "category": data["category"].strip(),
            "weight_kg": float(data["weight_kg"]),
            "embodied_carbon_kg": float(data["embodied_carbon_kg"]),
            "dept_id": int(data["dept_id"]),
        }).execute()
        new_asset = res.data[0]
        close_and_insert_lifecycle(new_asset["asset_id"], "IN_USE", "Registered by Admin")
        return jsonify({"message": "Asset registered successfully."}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/lifecycle", methods=["POST"])
def log_lifecycle_event():
    err = require_db() or require_admin()
    if err:
        return err
    data = request.get_json() or {}
    try:
        close_and_insert_lifecycle(
            asset_id=int(data["asset_id"]),
            status=data["status"],
            notes=data.get("notes", "").strip() or f"Admin updated to {data['status']}",
            start_date=data.get("valid_from"),
        )
        return jsonify({"message": f"Lifecycle updated to {data['status']}. Carbon trigger fired!"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/time-travel", methods=["GET"])
def time_travel():
    err = require_db() or require_admin()
    if err:
        return err
    date_str = request.args.get("date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    try:
        res = supabase.rpc("get_assets_as_of", {"target_ts": f"{date_str}T12:00:00+05:30"}).execute()
        return jsonify({"date": date_str, "records": res.data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
