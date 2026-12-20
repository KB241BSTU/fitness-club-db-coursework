# главные страницы для трёх ролей
from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from functools import wraps
from flask import redirect, url_for
import subprocess

main_bp = Blueprint("main", __name__)

# декоратор проверки роли
def role_required(*roles):
    def wrapper(fn):
        @wraps(fn)
        @login_required
        def decorated(*args, **kwargs):
            # у клиента роль client, у сотрудника - user.role
            user_role = getattr(current_user, "role", "client")
            if user_role not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return decorated
    return wrapper

@main_bp.route("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    user_role = getattr(current_user, "role", "client")
    if user_role == "admin":
        return redirect(url_for("main.admin_home"))
    if user_role == "manager":
        return redirect(url_for("main.manager_home"))
    return redirect(url_for("main.client_home"))

@main_bp.route("/admin")
@role_required("admin")
def admin_home():
    return render_template("admin_home.html")

@main_bp.route("/manager")
@role_required("manager", "admin")
def manager_home():
    return render_template("manager_home.html")

@main_bp.route("/client")
@role_required("client")
def client_home():
    return render_template("client_home.html")


@main_bp.route("/admin/backup", methods=["POST"])
@role_required("admin")
def admin_backup():
    result = subprocess.run(
        ["/home/alex/projects/fitness_club/scripts/backup.sh"],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        flash("Резервная копия создана", "success")
    else:
        flash(f"Ошибка резервного копирования: {result.stderr}", "danger")
    return redirect(url_for("main.admin_home"))