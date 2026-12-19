# crud для клиентов, тренеров, специализаций и залов
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
from app.db import db
from app.models import Client, Trainer, Specialization, Hall
from app.routes.main import role_required

catalog_bp = Blueprint("catalog", __name__, url_prefix="/catalog")

# ---------- клиенты ----------

@catalog_bp.route("/clients")
@role_required("admin", "manager")
def clients_list():
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", "id")
    page = request.args.get("page", 1, type=int)

    query = Client.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Client.full_name.ilike(like),
                Client.phone.ilike(like),
                Client.email.ilike(like),
            )
        )

    # допустимые поля сортировки
    sort_map = {
        "id": Client.id,
        "full_name": Client.full_name,
        "email": Client.email,
        "birth_date": Client.birth_date,
    }
    query = query.order_by(sort_map.get(sort, Client.id))

    pagination = query.paginate(page=page, per_page=10, error_out=False)
    return render_template(
        "catalog/clients_list.html",
        clients=pagination.items,
        pagination=pagination,
        q=q,
        sort=sort,
    )

@catalog_bp.route("/clients/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def client_new():
    if request.method == "POST":
        try:
            client = Client(
                full_name=request.form["full_name"].strip(),
                phone=request.form["phone"].strip(),
                email=request.form["email"].strip(),
                birth_date=request.form.get("birth_date") or None,
                password_hash=generate_password_hash(request.form["password"]),
            )
            db.session.add(client)
            db.session.commit()
            flash("Клиент создан", "success")
            return redirect(url_for("catalog.clients_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: email уже занят или нарушены ограничения", "danger")
        except Exception as e:
            db.session.rollback()
            flash(f"Ошибка сохранения: {e}", "danger")

    return render_template("catalog/client_form.html", client=None)

@catalog_bp.route("/clients/<int:client_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def client_edit(client_id):
    client = Client.query.get_or_404(client_id)
    if request.method == "POST":
        try:
            client.full_name = request.form["full_name"].strip()
            client.phone = request.form["phone"].strip()
            client.email = request.form["email"].strip()
            client.birth_date = request.form.get("birth_date") or None
            # пароль меняем только если введён
            new_password = request.form.get("password", "").strip()
            if new_password:
                client.password_hash = generate_password_hash(new_password)
            db.session.commit()
            flash("Клиент обновлён", "success")
            return redirect(url_for("catalog.clients_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: email уже занят или нарушены ограничения", "danger")
    return render_template("catalog/client_form.html", client=client)

@catalog_bp.route("/clients/<int:client_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def client_delete(client_id):
    client = Client.query.get_or_404(client_id)
    try:
        db.session.delete(client)
        db.session.commit()
        flash("Клиент удалён", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить клиента: есть связанные записи", "danger")
    return redirect(url_for("catalog.clients_list"))

# ---------- тренеры ----------

@catalog_bp.route("/trainers")
@role_required("admin", "manager")
def trainers_list():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Trainer.query
    if q:
        query = query.filter(Trainer.full_name.ilike(f"%{q}%"))

    pagination = query.order_by(Trainer.id).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/trainers_list.html", trainers=pagination.items, pagination=pagination, q=q)

@catalog_bp.route("/trainers/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def trainer_new():
    if request.method == "POST":
        try:
            trainer = Trainer(
                full_name=request.form["full_name"].strip(),
                phone=request.form["phone"].strip(),
            )
            db.session.add(trainer)
            db.session.commit()
            flash("Тренер создан", "success")
            return redirect(url_for("catalog.trainers_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения", "danger")
    return render_template("catalog/trainer_form.html", trainer=None)

@catalog_bp.route("/trainers/<int:trainer_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def trainer_edit(trainer_id):
    trainer = Trainer.query.get_or_404(trainer_id)
    if request.method == "POST":
        try:
            trainer.full_name = request.form["full_name"].strip()
            trainer.phone = request.form["phone"].strip()
            db.session.commit()
            flash("Тренер обновлён", "success")
            return redirect(url_for("catalog.trainers_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения", "danger")
    return render_template("catalog/trainer_form.html", trainer=trainer)

@catalog_bp.route("/trainers/<int:trainer_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def trainer_delete(trainer_id):
    trainer = Trainer.query.get_or_404(trainer_id)
    try:
        db.session.delete(trainer)
        db.session.commit()
        flash("Тренер удалён", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить тренера: есть связанные тренировки", "danger")
    return redirect(url_for("catalog.trainers_list"))

# ---------- специализации ----------

@catalog_bp.route("/specializations")
@role_required("admin", "manager")
def specializations_list():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    query = Specialization.query
    if q:
        query = query.filter(Specialization.name.ilike(f"%{q}%"))
    pagination = query.order_by(Specialization.id).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/specializations_list.html", specializations=pagination.items, pagination=pagination, q=q)

@catalog_bp.route("/specializations/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def specialization_new():
    if request.method == "POST":
        try:
            spec = Specialization(name=request.form["name"].strip())
            db.session.add(spec)
            db.session.commit()
            flash("Специализация создана", "success")
            return redirect(url_for("catalog.specializations_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: специализация уже существует", "danger")
    return render_template("catalog/specialization_form.html", specialization=None)

@catalog_bp.route("/specializations/<int:spec_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def specialization_edit(spec_id):
    spec = Specialization.query.get_or_404(spec_id)
    if request.method == "POST":
        try:
            spec.name = request.form["name"].strip()
            db.session.commit()
            flash("Специализация обновлена", "success")
            return redirect(url_for("catalog.specializations_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: специализация уже существует", "danger")
    return render_template("catalog/specialization_form.html", specialization=spec)

@catalog_bp.route("/specializations/<int:spec_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def specialization_delete(spec_id):
    spec = Specialization.query.get_or_404(spec_id)
    try:
        db.session.delete(spec)
        db.session.commit()
        flash("Специализация удалена", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить специализацию: есть связанные тренеры", "danger")
    return redirect(url_for("catalog.specializations_list"))

# ---------- залы ----------

@catalog_bp.route("/halls")
@role_required("admin", "manager")
def halls_list():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    query = Hall.query
    if q:
        query = query.filter(Hall.name.ilike(f"%{q}%"))
    pagination = query.order_by(Hall.id).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/halls_list.html", halls=pagination.items, pagination=pagination, q=q)

@catalog_bp.route("/halls/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def hall_new():
    if request.method == "POST":
        try:
            hall = Hall(
                name=request.form["name"].strip(),
                capacity=int(request.form["capacity"]),
            )
            db.session.add(hall)
            db.session.commit()
            flash("Зал создан", "success")
            return redirect(url_for("catalog.halls_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: зал уже существует или нарушены ограничения", "danger")
        except ValueError:
            flash("Ошибка: вместимость должна быть числом", "danger")
    return render_template("catalog/hall_form.html", hall=None)

@catalog_bp.route("/halls/<int:hall_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def hall_edit(hall_id):
    hall = Hall.query.get_or_404(hall_id)
    if request.method == "POST":
        try:
            hall.name = request.form["name"].strip()
            hall.capacity = int(request.form["capacity"])
            db.session.commit()
            flash("Зал обновлён", "success")
            return redirect(url_for("catalog.halls_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: зал уже существует или нарушены ограничения", "danger")
        except ValueError:
            flash("Ошибка: вместимость должна быть числом", "danger")
    return render_template("catalog/hall_form.html", hall=hall)

@catalog_bp.route("/halls/<int:hall_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def hall_delete(hall_id):
    hall = Hall.query.get_or_404(hall_id)
    try:
        db.session.delete(hall)
        db.session.commit()
        flash("Зал удалён", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить зал: есть связанные тренировки или посещения", "danger")
    return redirect(url_for("catalog.halls_list"))