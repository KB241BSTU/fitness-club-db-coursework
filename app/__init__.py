# фабрика приложения с миграциями и login manager
from flask import Flask
from config import Config
from app.db import db
from flask_migrate import Migrate
from flask_login import LoginManager

migrate = Migrate()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # куда отправлять неавторизованных
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Требуется вход в систему"

    from app import models

    # загрузка пользователя для flask-login
    from app.models import User, Client

    @login_manager.user_loader
    def load_user(user_id):
        # id вида "u:1" или "c:2"
        if user_id.startswith("u:"):
            return User.query.get(int(user_id[2:]))
        if user_id.startswith("c:"):
            return Client.query.get(int(user_id[2:]))
        return None

    # регистрация blueprint-ов
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.catalog import catalog_bp
    from app.routes.client import client_bp
    from app.routes.reports import reports_bp
    app.register_blueprint(reports_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(client_bp)

    return app