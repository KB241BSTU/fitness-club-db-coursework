# модели базы данных фитнес-клуба
from datetime import datetime
from app.db import db
from sqlalchemy import CheckConstraint, UniqueConstraint

# клиент фитнес-клуба
class Client(db.Model):
    __tablename__ = "client"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    birth_date = db.Column(db.Date, nullable=True)
    # хеш пароля, не открытый текст
    password_hash = db.Column(db.String(255), nullable=False)

    # связи
    trainings = db.relationship("Training", back_populates="client", passive_deletes=True)
    visits = db.relationship("Visit", back_populates="client", passive_deletes=True)
    subscriptions = db.relationship("Subscription", back_populates="client", passive_deletes=True)

    def __repr__(self):
        return f"<Client {self.full_name}>"
        # методы для flask-login
    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return f"c:{self.id}"


# тренер
class Trainer(db.Model):
    __tablename__ = "trainer"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(30), nullable=False)

    # связи
    trainings = db.relationship("Training", back_populates="trainer", passive_deletes=True)
    specializations = db.relationship(
        "TrainerSpecialization",
        back_populates="trainer",
        passive_deletes=True
    )

    def __repr__(self):
        return f"<Trainer {self.full_name}>"


# специализация тренера
class Specialization(db.Model):
    __tablename__ = "specialization"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)

    # связи
    trainers = db.relationship(
        "TrainerSpecialization",
        back_populates="specialization",
        passive_deletes=True
    )

    def __repr__(self):
        return f"<Specialization {self.name}>"


# промежуточная таблица тренер-специализация
class TrainerSpecialization(db.Model):
    __tablename__ = "trainer_specialization"

    trainer_id = db.Column(
        db.Integer,
        db.ForeignKey("trainer.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )
    specialization_id = db.Column(
        db.Integer,
        db.ForeignKey("specialization.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )
    level = db.Column(db.String(50), nullable=True)
    experience_years = db.Column(db.Integer, nullable=True)

    # связи
    trainer = db.relationship("Trainer", back_populates="specializations")
    specialization = db.relationship("Specialization", back_populates="trainers")

    # проверка стажа
    __table_args__ = (
        CheckConstraint("experience_years IS NULL OR experience_years >= 0", name="ck_trainer_spec_exp"),
    )


# зал
class Hall(db.Model):
    __tablename__ = "hall"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    capacity = db.Column(db.Integer, nullable=False)

    # связи
    trainings = db.relationship("Training", back_populates="hall", passive_deletes=True)
    visits = db.relationship("Visit", back_populates="hall", passive_deletes=True)

    # вместимость должна быть положительной
    __table_args__ = (
        CheckConstraint("capacity > 0", name="ck_hall_capacity"),
    )

    def __repr__(self):
        return f"<Hall {self.name}>"


# тренировка
class Training(db.Model):
    __tablename__ = "training"

    id = db.Column(db.Integer, primary_key=True)
    trainer_id = db.Column(
        db.Integer,
        db.ForeignKey("trainer.id", ondelete="RESTRICT"),
        nullable=False
    )
    hall_id = db.Column(
        db.Integer,
        db.ForeignKey("hall.id", ondelete="RESTRICT"),
        nullable=False
    )
    client_id = db.Column(
        db.Integer,
        db.ForeignKey("client.id", ondelete="CASCADE"),
        nullable=False
    )
    datetime = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # минуты
    type = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)

    # связи
    trainer = db.relationship("Trainer", back_populates="trainings")
    hall = db.relationship("Hall", back_populates="trainings")
    client = db.relationship("Client", back_populates="trainings")

    # длительность и цена положительные
    __table_args__ = (
        CheckConstraint("duration > 0", name="ck_training_duration"),
        CheckConstraint("price >= 0", name="ck_training_price"),
    )


# посещение
class Visit(db.Model):
    __tablename__ = "visit"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(
        db.Integer,
        db.ForeignKey("client.id", ondelete="CASCADE"),
        nullable=False
    )
    hall_id = db.Column(
        db.Integer,
        db.ForeignKey("hall.id", ondelete="RESTRICT"),
        nullable=False
    )
    datetime = db.Column(db.DateTime, nullable=False)

    # связи
    client = db.relationship("Client", back_populates="visits")
    hall = db.relationship("Hall", back_populates="visits")


# тип абонемента
class SubscriptionType(db.Model):
    __tablename__ = "subscription_type"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    visit_limit = db.Column(db.Integer, nullable=True)  # null = безлимит

    # связи
    subscriptions = db.relationship("Subscription", back_populates="subscription_type", passive_deletes=True)

    # цена и срок положительные, лимит либо null либо положительный
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_subtype_price"),
        CheckConstraint("duration_days > 0", name="ck_subtype_duration"),
        CheckConstraint("visit_limit IS NULL OR visit_limit > 0", name="ck_subtype_limit"),
    )

    def __repr__(self):
        return f"<SubscriptionType {self.name}>"


# абонемент
class Subscription(db.Model):
    __tablename__ = "subscription"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(
        db.Integer,
        db.ForeignKey("client.id", ondelete="CASCADE"),
        nullable=False
    )
    subscription_type_id = db.Column(
        db.Integer,
        db.ForeignKey("subscription_type.id", ondelete="RESTRICT"),
        nullable=False
    )
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="active")
    sale_price = db.Column(db.Numeric(10, 2), nullable=False)

    # связи
    client = db.relationship("Client", back_populates="subscriptions")
    subscription_type = db.relationship("SubscriptionType", back_populates="subscriptions")
    pass_rel = db.relationship("Pass", back_populates="subscription", uselist=False, passive_deletes=True)

    # статус из допустимых, цена не отрицательная, даты корректные
    __table_args__ = (
        CheckConstraint("status IN ('active', 'expired', 'cancelled')", name="ck_subscription_status"),
        CheckConstraint("sale_price >= 0", name="ck_subscription_price"),
        CheckConstraint("end_date >= start_date", name="ck_subscription_dates"),
    )


# пропуск
class Pass(db.Model):
    __tablename__ = "pass"

    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey("subscription.id", ondelete="CASCADE"),
        nullable=False,
        unique=True  # связь 1:1
    )
    pass_number = db.Column(db.String(50), nullable=False, unique=True)
    issue_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    # связи
    subscription = db.relationship("Subscription", back_populates="pass_rel")

    def __repr__(self):
        return f"<Pass {self.pass_number}>"


# пользователь-сотрудник (администратор или менеджер)
class User(db.Model):
    __tablename__ = "user"
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_blocked = db.Column(db.Boolean, nullable=False, default=False)
    # роль только из допустимых
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'manager')", name="ck_user_role"),
    )



    def __repr__(self):
        return f"<User {self.username} ({self.role})>"
        # методы для flask-login
    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return f"u:{self.id}"


# журнал аудита изменений
class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    table_name = db.Column(db.String(100), nullable=False)
    operation = db.Column(db.String(10), nullable=False)  # INSERT/UPDATE/DELETE
    user_name = db.Column(db.String(100), nullable=True)
    changed_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    old_values = db.Column(db.Text, nullable=True)
    new_values = db.Column(db.Text, nullable=True)