# crud для клиентов, тренеров, специализаций и залов
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
from app.db import db
from app.models import (
    Client, Trainer, Specialization, Hall,
    Training, Visit, Subscription, SubscriptionType, Pass, TrainerSpecialization,
)
from app.routes.main import role_required
from datetime import datetime, date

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

    # ---------- тренировки ----------

@catalog_bp.route("/trainings")
@role_required("admin", "manager")
def trainings_list():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    query = Training.query
    if q:
        query = query.filter(Training.type.ilike(f"%{q}%"))
    pagination = query.order_by(Training.datetime.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/trainings_list.html", trainings=pagination.items, pagination=pagination, q=q)

@catalog_bp.route("/trainings/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def training_new():
    trainers = Trainer.query.order_by(Trainer.full_name).all()
    halls = Hall.query.order_by(Hall.name).all()
    clients = Client.query.order_by(Client.full_name).all()
    if request.method == "POST":
        try:
            training = Training(
                trainer_id=int(request.form["trainer_id"]),
                hall_id=int(request.form["hall_id"]),
                client_id=int(request.form["client_id"]),
                datetime=datetime.fromisoformat(request.form["datetime"]),
                duration=int(request.form["duration"]),
                type=request.form["type"].strip(),
                price=float(request.form["price"]),
            )
            db.session.add(training)
            db.session.commit()
            flash("Тренировка создана", "success")
            return redirect(url_for("catalog.trainings_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения целостности", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте введённые данные", "danger")
    return render_template("catalog/training_form.html", training=None, trainers=trainers, halls=halls, clients=clients)

@catalog_bp.route("/trainings/<int:training_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def training_edit(training_id):
    training = Training.query.get_or_404(training_id)
    trainers = Trainer.query.order_by(Trainer.full_name).all()
    halls = Hall.query.order_by(Hall.name).all()
    clients = Client.query.order_by(Client.full_name).all()
    if request.method == "POST":
        try:
            training.trainer_id = int(request.form["trainer_id"])
            training.hall_id = int(request.form["hall_id"])
            training.client_id = int(request.form["client_id"])
            training.datetime = datetime.fromisoformat(request.form["datetime"])
            training.duration = int(request.form["duration"])
            training.type = request.form["type"].strip()
            training.price = float(request.form["price"])
            db.session.commit()
            flash("Тренировка обновлена", "success")
            return redirect(url_for("catalog.trainings_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения целостности", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте введённые данные", "danger")
    return render_template("catalog/training_form.html", training=training, trainers=trainers, halls=halls, clients=clients)

@catalog_bp.route("/trainings/<int:training_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def training_delete(training_id):
    training = Training.query.get_or_404(training_id)
    try:
        db.session.delete(training)
        db.session.commit()
        flash("Тренировка удалена", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить тренировку", "danger")
    return redirect(url_for("catalog.trainings_list"))

# ---------- посещения ----------

@catalog_bp.route("/visits")
@role_required("admin", "manager")
def visits_list():
    page = request.args.get("page", 1, type=int)
    pagination = Visit.query.order_by(Visit.datetime.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/visits_list.html", visits=pagination.items, pagination=pagination)

@catalog_bp.route("/visits/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def visit_new():
    clients = Client.query.order_by(Client.full_name).all()
    halls = Hall.query.order_by(Hall.name).all()
    if request.method == "POST":
        try:
            visit = Visit(
                client_id=int(request.form["client_id"]),
                hall_id=int(request.form["hall_id"]),
                datetime=datetime.fromisoformat(request.form["datetime"]),
            )
            db.session.add(visit)
            db.session.commit()
            flash("Посещение зарегистрировано", "success")
            return redirect(url_for("catalog.visits_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте данные", "danger")
    return render_template("catalog/visit_form.html", visit=None, clients=clients, halls=halls)

@catalog_bp.route("/visits/<int:visit_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def visit_edit(visit_id):
    visit = Visit.query.get_or_404(visit_id)
    clients = Client.query.order_by(Client.full_name).all()
    halls = Hall.query.order_by(Hall.name).all()
    if request.method == "POST":
        try:
            visit.client_id = int(request.form["client_id"])
            visit.hall_id = int(request.form["hall_id"])
            visit.datetime = datetime.fromisoformat(request.form["datetime"])
            db.session.commit()
            flash("Посещение обновлено", "success")
            return redirect(url_for("catalog.visits_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте данные", "danger")
    return render_template("catalog/visit_form.html", visit=visit, clients=clients, halls=halls)

@catalog_bp.route("/visits/<int:visit_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def visit_delete(visit_id):
    visit = Visit.query.get_or_404(visit_id)
    try:
        db.session.delete(visit)
        db.session.commit()
        flash("Посещение удалено", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить посещение", "danger")
    return redirect(url_for("catalog.visits_list"))

# ---------- типы абонементов ----------

@catalog_bp.route("/subscription-types")
@role_required("admin", "manager")
def subscription_types_list():
    page = request.args.get("page", 1, type=int)
    pagination = SubscriptionType.query.order_by(SubscriptionType.id).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/subscription_types_list.html", types=pagination.items, pagination=pagination)

@catalog_bp.route("/subscription-types/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def subscription_type_new():
    if request.method == "POST":
        try:
            st = SubscriptionType(
                name=request.form["name"].strip(),
                price=float(request.form["price"]),
                duration_days=int(request.form["duration_days"]),
                visit_limit=int(request.form["visit_limit"]) if request.form.get("visit_limit") else None,
            )
            db.session.add(st)
            db.session.commit()
            flash("Тип абонемента создан", "success")
            return redirect(url_for("catalog.subscription_types_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: тип уже существует или нарушены ограничения", "danger")
        except ValueError:
            flash("Ошибка: проверьте числовые поля", "danger")
    return render_template("catalog/subscription_type_form.html", st=None)

@catalog_bp.route("/subscription-types/<int:st_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def subscription_type_edit(st_id):
    st = SubscriptionType.query.get_or_404(st_id)
    if request.method == "POST":
        try:
            st.name = request.form["name"].strip()
            st.price = float(request.form["price"])
            st.duration_days = int(request.form["duration_days"])
            st.visit_limit = int(request.form["visit_limit"]) if request.form.get("visit_limit") else None
            db.session.commit()
            flash("Тип абонемента обновлён", "success")
            return redirect(url_for("catalog.subscription_types_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: тип уже существует или нарушены ограничения", "danger")
        except ValueError:
            flash("Ошибка: проверьте числовые поля", "danger")
    return render_template("catalog/subscription_type_form.html", st=st)

@catalog_bp.route("/subscription-types/<int:st_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def subscription_type_delete(st_id):
    st = SubscriptionType.query.get_or_404(st_id)
    try:
        db.session.delete(st)
        db.session.commit()
        flash("Тип абонемента удалён", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить тип: есть связанные абонементы", "danger")
    return redirect(url_for("catalog.subscription_types_list"))

# ---------- абонементы ----------

@catalog_bp.route("/subscriptions")
@role_required("admin", "manager")
def subscriptions_list():
    page = request.args.get("page", 1, type=int)
    pagination = Subscription.query.order_by(Subscription.start_date.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/subscriptions_list.html", subscriptions=pagination.items, pagination=pagination)

@catalog_bp.route("/subscriptions/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def subscription_new():
    clients = Client.query.order_by(Client.full_name).all()
    types = SubscriptionType.query.order_by(SubscriptionType.name).all()
    if request.method == "POST":
        try:
            sub = Subscription(
                client_id=int(request.form["client_id"]),
                subscription_type_id=int(request.form["subscription_type_id"]),
                start_date=date.fromisoformat(request.form["start_date"]),
                end_date=date.fromisoformat(request.form["end_date"]),
                status=request.form["status"],
                sale_price=float(request.form["sale_price"]),
            )
            db.session.add(sub)
            db.session.commit()
            flash("Абонемент оформлен", "success")
            return redirect(url_for("catalog.subscriptions_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения (проверьте статус и даты)", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте данные", "danger")
    return render_template("catalog/subscription_form.html", sub=None, clients=clients, types=types)

@catalog_bp.route("/subscriptions/<int:sub_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def subscription_edit(sub_id):
    sub = Subscription.query.get_or_404(sub_id)
    clients = Client.query.order_by(Client.full_name).all()
    types = SubscriptionType.query.order_by(SubscriptionType.name).all()
    if request.method == "POST":
        try:
            sub.client_id = int(request.form["client_id"])
            sub.subscription_type_id = int(request.form["subscription_type_id"])
            sub.start_date = date.fromisoformat(request.form["start_date"])
            sub.end_date = date.fromisoformat(request.form["end_date"])
            sub.status = request.form["status"]
            sub.sale_price = float(request.form["sale_price"])
            db.session.commit()
            flash("Абонемент обновлён", "success")
            return redirect(url_for("catalog.subscriptions_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: нарушены ограничения", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте данные", "danger")
    return render_template("catalog/subscription_form.html", sub=sub, clients=clients, types=types)

@catalog_bp.route("/subscriptions/<int:sub_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def subscription_delete(sub_id):
    sub = Subscription.query.get_or_404(sub_id)
    try:
        db.session.delete(sub)
        db.session.commit()
        flash("Абонемент удалён", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить абонемент", "danger")
    return redirect(url_for("catalog.subscriptions_list"))

# ---------- пропуска ----------

@catalog_bp.route("/passes")
@role_required("admin", "manager")
def passes_list():
    page = request.args.get("page", 1, type=int)
    pagination = Pass.query.order_by(Pass.id).paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/passes_list.html", passes=pagination.items, pagination=pagination)

@catalog_bp.route("/passes/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def pass_new():
    # только абонементы без пропуска
    subs = Subscription.query.outerjoin(Pass).filter(Pass.id.is_(None)).all()
    if request.method == "POST":
        try:
            p = Pass(
                subscription_id=int(request.form["subscription_id"]),
                pass_number=request.form["pass_number"].strip(),
                issue_date=date.fromisoformat(request.form["issue_date"]),
                is_active=bool(request.form.get("is_active")),
            )
            db.session.add(p)
            db.session.commit()
            flash("Пропуск создан", "success")
            return redirect(url_for("catalog.passes_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: номер пропуска уже существует или абонемент уже имеет пропуск", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте данные", "danger")
    return render_template("catalog/pass_form.html", p=None, subs=subs)

@catalog_bp.route("/passes/<int:pass_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def pass_edit(pass_id):
    p = Pass.query.get_or_404(pass_id)
    subs = Subscription.query.all()
    if request.method == "POST":
        try:
            p.subscription_id = int(request.form["subscription_id"])
            p.pass_number = request.form["pass_number"].strip()
            p.issue_date = date.fromisoformat(request.form["issue_date"])
            p.is_active = bool(request.form.get("is_active"))
            db.session.commit()
            flash("Пропуск обновлён", "success")
            return redirect(url_for("catalog.passes_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: номер пропуска уже существует", "danger")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Ошибка: проверьте данные", "danger")
    return render_template("catalog/pass_form.html", p=p, subs=subs)

@catalog_bp.route("/passes/<int:pass_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def pass_delete(pass_id):
    p = Pass.query.get_or_404(pass_id)
    try:
        db.session.delete(p)
        db.session.commit()
        flash("Пропуск удалён", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить пропуск", "danger")
    return redirect(url_for("catalog.passes_list"))

# ---------- специализации тренеров (m:m) ----------

@catalog_bp.route("/trainer-specializations")
@role_required("admin", "manager")
def trainer_specializations_list():
    page = request.args.get("page", 1, type=int)
    pagination = TrainerSpecialization.query.paginate(page=page, per_page=10, error_out=False)
    return render_template("catalog/trainer_specializations_list.html", items=pagination.items, pagination=pagination)

@catalog_bp.route("/trainer-specializations/new", methods=["GET", "POST"])
@role_required("admin", "manager")
def trainer_specialization_new():
    trainers = Trainer.query.order_by(Trainer.full_name).all()
    specs = Specialization.query.order_by(Specialization.name).all()
    if request.method == "POST":
        try:
            ts = TrainerSpecialization(
                trainer_id=int(request.form["trainer_id"]),
                specialization_id=int(request.form["specialization_id"]),
                level=request.form.get("level") or None,
                experience_years=int(request.form["experience_years"]) if request.form.get("experience_years") else None,
            )
            db.session.add(ts)
            db.session.commit()
            flash("Связь добавлена", "success")
            return redirect(url_for("catalog.trainer_specializations_list"))
        except IntegrityError:
            db.session.rollback()
            flash("Ошибка: такая связь уже существует", "danger")
        except ValueError:
            flash("Ошибка: стаж должен быть числом", "danger")
    return render_template("catalog/trainer_specialization_form.html", ts=None, trainers=trainers, specs=specs)

@catalog_bp.route("/trainer-specializations/<int:trainer_id>/<int:spec_id>/edit", methods=["GET", "POST"])
@role_required("admin", "manager")
def trainer_specialization_edit(trainer_id, spec_id):
    ts = TrainerSpecialization.query.get_or_404((trainer_id, spec_id))
    trainers = Trainer.query.order_by(Trainer.full_name).all()
    specs = Specialization.query.order_by(Specialization.name).all()
    if request.method == "POST":
        try:
            ts.level = request.form.get("level") or None
            ts.experience_years = int(request.form["experience_years"]) if request.form.get("experience_years") else None
            db.session.commit()
            flash("Связь обновлена", "success")
            return redirect(url_for("catalog.trainer_specializations_list"))
        except ValueError:
            flash("Ошибка: стаж должен быть числом", "danger")
    return render_template("catalog/trainer_specialization_form.html", ts=ts, trainers=trainers, specs=specs)

@catalog_bp.route("/trainer-specializations/<int:trainer_id>/<int:spec_id>/delete", methods=["POST"])
@role_required("admin", "manager")
def trainer_specialization_delete(trainer_id, spec_id):
    ts = TrainerSpecialization.query.get_or_404((trainer_id, spec_id))
    try:
        db.session.delete(ts)
        db.session.commit()
        flash("Связь удалена", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Нельзя удалить связь", "danger")
    return redirect(url_for("catalog.trainer_specializations_list"))

@catalog_bp.route("/subscriptions/<int:sub_id>/renew", methods=["POST"])
@role_required("admin", "manager")
def subscription_renew(sub_id):
    from sqlalchemy import text
    days = int(request.form.get("days", 30))
    try:
        db.session.execute(text("CALL renew_subscription(:id, :days)"), {"id": sub_id, "days": days})
        db.session.commit()
        flash(f"Абонемент продлён на {days} дней", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Ошибка продления: {e}", "danger")
    return redirect(url_for("catalog.subscriptions_list"))


@catalog_bp.route("/users")
@role_required("admin")
def users_list():
    from app.models import User
    users = User.query.order_by(User.id).all()
    return render_template("catalog/users_list.html", users=users)

@catalog_bp.route("/users/<int:user_id>/block", methods=["POST"])
@role_required("admin")
def user_block(user_id):
    from app.models import User
    user = User.query.get_or_404(user_id)
    user.is_blocked = not user.is_blocked
    db.session.commit()
    flash(f"Пользователь {'заблокирован' if user.is_blocked else 'разблокирован'}", "success")
    return redirect(url_for("catalog.users_list"))