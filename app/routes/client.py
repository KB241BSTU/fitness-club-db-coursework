# клиентская часть: только просмотр своих данных
from flask import Blueprint, render_template
from flask_login import current_user
from app.models import Training, Subscription, Visit
from app.routes.main import role_required

client_bp = Blueprint("client", __name__, url_prefix="/my")

@client_bp.route("/schedule")
@role_required("client")
def schedule():
    # все тренировки, отсортированные по дате
    trainings = Training.query.order_by(Training.datetime).all()
    return render_template("client/schedule.html", trainings=trainings)

@client_bp.route("/subscription")
@role_required("client")
def subscription():
    # абонементы текущего клиента
    subs = Subscription.query.filter_by(client_id=current_user.id).order_by(Subscription.start_date.desc()).all()
    return render_template("client/subscription.html", subscriptions=subs)

@client_bp.route("/visits")
@role_required("client")
def visits():
    # посещения текущего клиента
    visits = Visit.query.filter_by(client_id=current_user.id).order_by(Visit.datetime.desc()).all()
    return render_template("client/visits.html", visits=visits)