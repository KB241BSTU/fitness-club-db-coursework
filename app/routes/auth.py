# маршруты входа и выхода
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from app.models import User, Client

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "staff")

        if role == "client":
            # вход клиента по email
            client = Client.query.filter_by(email=username).first()
            if client and check_password_hash(client.password_hash, password):
                login_user(client)
                flash("Вы вошли как клиент", "success")
                return redirect(url_for("main.client_home"))
            flash("Неверный email или пароль", "danger")
        else:
            # вход сотрудника по логину
            user = User.query.filter_by(username=username).first()
            if user and check_password_hash(user.password_hash, password):
                login_user(user)
                flash(f"Вы вошли как {user.role}", "success")
                if user.role == "admin":
                    return redirect(url_for("main.admin_home"))
                return redirect(url_for("main.manager_home"))
            flash("Неверный логин или пароль", "danger")

    return render_template("login.html")

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("auth.login"))