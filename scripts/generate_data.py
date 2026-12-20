# генерация тестовых данных для фитнес-клуба
import random
from datetime import datetime, timedelta, date
from faker import Faker
from werkzeug.security import generate_password_hash
from app import create_app
from app.db import db
from app.models import (
    Client, Trainer, Specialization, TrainerSpecialization,
    Hall, Training, Visit, SubscriptionType, Subscription, Pass, User
)

fake = Faker("ru_RU")
random.seed(42)

app = create_app()

with app.app_context():
    # очистка в правильном порядке (сначала зависимые)
    db.session.query(Pass).delete()
    db.session.query(Subscription).delete()
    db.session.query(Visit).delete()
    db.session.query(Training).delete()
    db.session.query(TrainerSpecialization).delete()
    db.session.query(SubscriptionType).delete()
    db.session.query(Specialization).delete()
    db.session.query(Hall).delete()
    db.session.query(Trainer).delete()
    db.session.query(Client).delete()
    db.session.commit()

    # пользователи-сотрудники
    if not User.query.filter_by(username="admin").first():
        db.session.add(User(username="admin", password_hash=generate_password_hash("admin123"), role="admin"))
    if not User.query.filter_by(username="manager").first():
        db.session.add(User(username="manager", password_hash=generate_password_hash("manager123"), role="manager"))
    db.session.commit()

    # специализации
    spec_names = ["силовые тренировки", "йога", "пилатес", "кардиотренировки", "стретчинг", "бокс"]
    specs = [Specialization(name=n) for n in spec_names]
    db.session.add_all(specs)
    db.session.commit()

    # залы
    halls = [
        Hall(name="Зал №1 (силовой)", capacity=20),
        Hall(name="Зал №2 (кардио)", capacity=30),
        Hall(name="Зал №3 (йога)", capacity=15),
        Hall(name="Зал №4 (бассейн)", capacity=25),
        Hall(name="Зал №5 (бокс)", capacity=12),
    ]
    db.session.add_all(halls)
    db.session.commit()

    # тренеры
    trainers = []
    for _ in range(15):
        t = Trainer(full_name=fake.name(), phone=fake.phone_number())
        trainers.append(t)
    db.session.add_all(trainers)
    db.session.commit()

    # специализации тренеров (m:m)
    for t in trainers:
        for s in random.sample(specs, k=random.randint(1, 3)):
            ts = TrainerSpecialization(
                trainer_id=t.id,
                specialization_id=s.id,
                level=random.choice(["начинающий", "средний", "опытный"]),
                experience_years=random.randint(0, 20),
            )
            db.session.add(ts)
    db.session.commit()

    # типы абонементов
    types = [
        SubscriptionType(name="Месячный", price=3000, duration_days=30, visit_limit=None),
        SubscriptionType(name="Годовой", price=25000, duration_days=365, visit_limit=None),
        SubscriptionType(name="На 10 посещений", price=2500, duration_days=90, visit_limit=10),
        SubscriptionType(name="На 20 посещений", price=4500, duration_days=180, visit_limit=20),
    ]
    db.session.add_all(types)
    db.session.commit()

    # клиенты (1000+)
    clients = []
    for i in range(1200):
        c = Client(
            full_name=fake.name(),
            phone=fake.phone_number(),
            email=f"client{i}@fitness.ru",
            birth_date=fake.date_of_birth(minimum_age=18, maximum_age=70),
            password_hash=generate_password_hash("client123"),
        )
        clients.append(c)
    db.session.add_all(clients)
    db.session.commit()
    print(f"клиентов: {len(clients)}")

    # абонементы (1500+)
    subs = []
    for i in range(1500):
        c = random.choice(clients)
        st = random.choice(types)
        start = fake.date_between(start_date="-1y", end_date="today")
        end = start + timedelta(days=st.duration_days)
        status = random.choice(["active", "active", "active", "expired", "cancelled"])
        sub = Subscription(
            client_id=c.id,
            subscription_type_id=st.id,
            start_date=start,
            end_date=end,
            status=status,
            sale_price=st.price,
        )
        subs.append(sub)
    db.session.add_all(subs)
    db.session.commit()
    print(f"абонементов: {len(subs)}")

    # пропуска (по одному на абонемент)
    for sub in subs[:1000]:
        p = Pass(
            subscription_id=sub.id,
            pass_number=f"PASS-{sub.id:06d}",
            issue_date=sub.start_date,
            is_active=random.choice([True, True, True, False]),
        )
        db.session.add(p)
    db.session.commit()
    print("пропусков: 1000")

    # тренировки (1500+)
    trainings = []
    for _ in range(1500):
        c = random.choice(clients)
        t = random.choice(trainers)
        h = random.choice(halls)
        dt = datetime.combine(fake.date_between(start_date="-6m", end_date="today"), datetime.min.time()) + timedelta(hours=random.randint(7, 21), minutes=random.choice([0, 30]))
        training = Training(
            trainer_id=t.id,
            hall_id=h.id,
            client_id=c.id,
            datetime=dt,
            duration=random.choice([45, 60, 90]),
            type=random.choice(["силовая", "йога", "кардио", "пилатес", "бокс"]),
            price=random.choice([500, 700, 1000, 1200]),
        )
        trainings.append(training)
    db.session.add_all(trainings)
    db.session.commit()
    print(f"тренировок: {len(trainings)}")

    # посещения (1500+)
    visits = []
    for _ in range(1500):
        c = random.choice(clients)
        h = random.choice(halls)
        dt = datetime.combine(fake.date_between(start_date="-6m", end_date="today"), datetime.min.time()) + timedelta(hours=random.randint(7, 21), minutes=random.choice([0, 15, 30, 45]))
        visits.append(Visit(client_id=c.id, hall_id=h.id, datetime=dt))
    db.session.add_all(visits)
    db.session.commit()
    print(f"посещений: {len(visits)}")

    print("готово")