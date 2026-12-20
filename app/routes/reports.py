# отчёты: запросы с join, group by, having, выгрузка в json/csv/pdf
import json
import csv
import io
from datetime import datetime
from flask import Blueprint, render_template, request, Response
from flask_login import current_user
from sqlalchemy import text
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from app.db import db
from app.routes.main import role_required
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

# метаданные отчёта для выгрузки
def report_meta(title, params):
    return {
        "title": title,
        "params": params,
        "generated_at": datetime.now().isoformat(),
        "generated_by": current_user.username if hasattr(current_user, "username") else current_user.full_name,
    }

# отчёт 1: клиенты с количеством посещений за период
@reports_bp.route("/visits-by-client")
@role_required("admin", "manager")
def visits_by_client():
    date_from = request.args.get("date_from", "2026-01-01")
    date_to = request.args.get("date_to", "2026-12-31")
    fmt = request.args.get("format", "html")

    sql = text("""
        SELECT c.full_name, c.email, COUNT(v.id) AS visit_count
        FROM client c
        LEFT JOIN visit v ON v.client_id = c.id
            AND v.datetime BETWEEN :date_from AND :date_to
        GROUP BY c.id, c.full_name, c.email
        HAVING COUNT(v.id) > 0
        ORDER BY visit_count DESC
    """)
    rows = db.session.execute(sql, {"date_from": date_from, "date_to": date_to}).fetchall()
    meta = report_meta("Посещения по клиентам", {"date_from": date_from, "date_to": date_to})

    if fmt == "json":
        data = {"meta": meta, "rows": [{"full_name": r[0], "email": r[1], "visit_count": r[2]} for r in rows]}
        return Response(json.dumps(data, ensure_ascii=False, indent=2), mimetype="application/json")
    if fmt == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Отчёт", meta["title"]])
        writer.writerow(["Параметры", str(meta["params"])])
        writer.writerow(["Сформирован", meta["generated_at"]])
        writer.writerow(["Пользователь", meta["generated_by"]])
        writer.writerow([])
        writer.writerow(["ФИО", "Email", "Посещений"])
        for r in rows:
            writer.writerow([r[0], r[1], r[2]])
        return Response(output.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=visits_by_client.csv"})
    if fmt == "pdf":
        # регистрируем шрифт с кириллицей
        pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.setFont("DejaVu", 10)
        y = 800
        c.drawString(40, y, meta["title"]); y -= 20
        c.drawString(40, y, f"Параметры: {meta['params']}"); y -= 15
        c.drawString(40, y, f"Сформирован: {meta['generated_at']}"); y -= 15
        c.drawString(40, y, f"Пользователь: {meta['generated_by']}"); y -= 25
        c.drawString(40, y, "ФИО | Email | Посещений"); y -= 15
        for r in rows:
            c.drawString(40, y, f"{r[0]} | {r[1]} | {r[2]}")
            y -= 15
            if y < 50:
                c.showPage()
                c.setFont("DejaVu", 10)
                y = 800
        c.save()
        buf.seek(0)
        return Response(buf.getvalue(), mimetype="application/pdf",
                        headers={"Content-Disposition": "attachment; filename=visits_by_client.pdf"})

    return render_template("reports/visits_by_client.html", rows=rows,
                           date_from=date_from, date_to=date_to)

# отчёт 2: выручка по типам абонементов
@reports_bp.route("/revenue-by-type")
@role_required("admin", "manager")
def revenue_by_type():
    sql = text("""
        SELECT st.name, COUNT(s.id) AS sold_count, SUM(s.sale_price) AS total_revenue
        FROM subscription s
        JOIN subscription_type st ON st.id = s.subscription_type_id
        WHERE s.status = 'active'
        GROUP BY st.id, st.name
        HAVING SUM(s.sale_price) > 0
        ORDER BY total_revenue DESC
    """)
    rows = db.session.execute(sql).fetchall()
    return render_template("reports/revenue_by_type.html", rows=rows)

# отчёт 3: загрузка тренеров
@reports_bp.route("/trainer-workload")
@role_required("admin", "manager")
def trainer_workload():
    sql = text("""
        SELECT t.full_name, COUNT(tr.id) AS training_count,
               COALESCE(SUM(tr.price), 0) AS total_price
        FROM trainer t
        LEFT JOIN training tr ON tr.trainer_id = t.id
        GROUP BY t.id, t.full_name
        ORDER BY training_count DESC
    """)
    rows = db.session.execute(sql).fetchall()
    return render_template("reports/trainer_workload.html", rows=rows)

# отчёт 4: посещения по залам
@reports_bp.route("/hall-usage")
@role_required("admin", "manager")
def hall_usage():
    sql = text("""
        SELECT h.name, h.capacity, COUNT(v.id) AS visit_count
        FROM hall h
        LEFT JOIN visit v ON v.hall_id = h.id
        GROUP BY h.id, h.name, h.capacity
        ORDER BY visit_count DESC
    """)
    rows = db.session.execute(sql).fetchall()
    return render_template("reports/hall_usage.html", rows=rows)

# отчёт 5: истекающие абонементы
@reports_bp.route("/expiring-subscriptions")
@role_required("admin", "manager")
def expiring_subscriptions():
    sql = text("""
        SELECT c.full_name, st.name, s.end_date, s.status
        FROM subscription s
        JOIN client c ON c.id = s.client_id
        JOIN subscription_type st ON st.id = s.subscription_type_id
        WHERE s.status = 'active'
          AND s.end_date <= CURRENT_DATE + INTERVAL '30 days'
        ORDER BY s.end_date
    """)
    rows = db.session.execute(sql).fetchall()
    return render_template("reports/expiring_subscriptions.html", rows=rows)


@reports_bp.route("/audit")
@role_required("admin")
def audit_log():
    from app.models import AuditLog
    page = request.args.get("page", 1, type=int)
    pagination = AuditLog.query.order_by(AuditLog.changed_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template("reports/audit_log.html", logs=pagination.items, pagination=pagination)