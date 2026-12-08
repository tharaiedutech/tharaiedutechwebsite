"""Website visitor counting.

Public pages call POST /api/visits once per page load with an anonymous,
browser-generated visitor id (random UUID kept in localStorage). No IP
address or personal data is stored. Admin/staff read the totals from
GET /api/admin/visits/stats.
"""
import uuid

from flask import Blueprint, jsonify, request, session

from auth import role_required
from db import get_cursor

visits_bp = Blueprint("visits", __name__)

# "Today" etc. are counted in Indian time, not the server's UTC.
TZ = "Asia/Kolkata"
MAX_PATH_LEN = 200


@visits_bp.route("/api/visits", methods=["POST"])
def record_visit():
    # Don't count admins/staff browsing their own site.
    if session.get("account_type") == "staff":
        return jsonify({"success": True, "counted": False})

    data = request.get_json(silent=True) or {}
    try:
        visitor_id = str(uuid.UUID(str(data.get("visitor_id"))))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid visitor id"}), 400

    path = str(data.get("path") or "/").split("?")[0].split("#")[0][:MAX_PATH_LEN] or "/"

    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO site_visits (visitor_id, path) VALUES (%s, %s)",
            (visitor_id, path),
        )

    return jsonify({"success": True, "counted": True})


@visits_bp.route("/api/admin/visits/stats", methods=["GET"])
@role_required("staff")
def visit_stats():
    local_day = f"(visited_at AT TIME ZONE '{TZ}')::date"
    today = f"(NOW() AT TIME ZONE '{TZ}')::date"

    with get_cursor() as cur:
        cur.execute(
            f"""
            SELECT
                COUNT(DISTINCT visitor_id) AS total_visitors,
                COUNT(*) AS total_page_views,
                COUNT(DISTINCT visitor_id) FILTER (WHERE {local_day} = {today}) AS today_visitors,
                COUNT(*) FILTER (WHERE {local_day} = {today}) AS today_page_views,
                COUNT(DISTINCT visitor_id) FILTER (WHERE {local_day} > {today} - 7) AS week_visitors,
                COUNT(DISTINCT visitor_id) FILTER (WHERE {local_day} > {today} - 30) AS month_visitors
            FROM site_visits
            """
        )
        totals = cur.fetchone()

        cur.execute(
            f"""
            SELECT d::date AS day,
                   COUNT(DISTINCT v.visitor_id) AS visitors,
                   COUNT(v.id) AS page_views
            FROM generate_series({today} - 13, {today}, interval '1 day') AS d
            LEFT JOIN site_visits v ON (v.visited_at AT TIME ZONE '{TZ}')::date = d::date
            GROUP BY d
            ORDER BY d
            """
        )
        daily = [
            {"day": r["day"].isoformat(), "visitors": r["visitors"], "page_views": r["page_views"]}
            for r in cur.fetchall()
        ]

        cur.execute(
            f"""
            SELECT path, COUNT(*) AS page_views, COUNT(DISTINCT visitor_id) AS visitors
            FROM site_visits
            WHERE {local_day} > {today} - 30
            GROUP BY path
            ORDER BY page_views DESC
            LIMIT 10
            """
        )
        top_pages = cur.fetchall()

    return jsonify({**totals, "daily": daily, "top_pages": top_pages})
