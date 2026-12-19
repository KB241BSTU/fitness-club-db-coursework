# фабрика приложения, пока без маршрутов и моделей
from flask import Flask
from config import Config
from app.db import db

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    return app