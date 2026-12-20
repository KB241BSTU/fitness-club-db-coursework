# импорт клиентов из csv с проверкой и протоколом
import csv
import io
from flask import Blueprint, render_template, request, flash, redirect, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
from app.db import db
from app.models import Client
from app.routes.main import role_required

import_bp = Blueprint("import_data", __name__, url_prefix="/import")

@import_bp.route("/clients", methods=["GET", "POST"])
@role_required("admin")
def import_clients():
    protocol = None
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename.endswith(".csv"):
            flash("Нужен файл csv", "danger")
            return redirect(url_for("import_data.import_clients"))

        # читаем csv в utf-8
        content = file.read().decode("utf-8")
        reader = csv.DictReader(io.StringIO(content))

        accepted = 0
        rejected = []

        for i, row in enumerate(reader, start=2):
            try:
                full_name = row.get("full_name", "").strip()
                phone = row.get("phone", "").strip()
                email = row.get("email", "").strip()
                password = row.get("password", "").strip()

                if not full_name or not email or not password:
                    rejected.append({"line": i, "reason": "пустые обязательные поля", "row": row})
                    continue

                # проверка дубликата email
                if Client.query.filter_by(email=email).first():
                    rejected.append({"line": i, "reason": "email уже существует", "row": row})
                    continue

                client = Client(
                    full_name=full_name,
                    phone=phone,
                    email=email,
                    password_hash=generate_password_hash(password),
                )
                db.session.add(client)
                db.session.flush()
                accepted += 1
            except Exception as e:
                rejected.append({"line": i, "reason": str(e), "row": row})

        try:
            db.session.commit()
            flash(f"Импорт завершён: принято {accepted}, отклонено {len(rejected)}", "success")
        except IntegrityError as e:
            db.session.rollback()
            flash(f"Ошибка транзакции: {e}", "danger")

        protocol = {"accepted": accepted, "rejected": rejected}

    return render_template("import/clients.html", protocol=protocol)