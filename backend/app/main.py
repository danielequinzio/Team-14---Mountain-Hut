import logging
import random
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from zoneinfo import ZoneInfo

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect
from sqlmodel import Session, SQLModel, col, select

from app.database import engine, transaction
from app.models import (
    Booking,
    BookingRequirement,
    BookingTable,
    Hike,
    HikePoint,
    Menu,
    PartyMember,
    Point,
    Roles,
    Slot,
    SlotTable,
    Table,
    User,
)
from app.routers import auth, availability, menu, slot, booking, hike, tables, user, point
from app.config import CORS_ORIGINS, DATA_SEED, OVERDUE_SEED
from app.services.auth import hash_password
from app.services.booking_update_notifier import BookingUpdateMiddleware  # MH-14
from app.services.hike import LAST_ALERT_HOURS, check_overdue_hikes

# `fastapi run` only sets up uvicorn's loggers: without this, the INFO lines of the app's
# modules (logging.getLogger(__name__) under app/) are dropped. Only the "app" logger,
# so libraries (e.g. apscheduler's "Running job..." every minute) stay quiet
app_logger = logging.getLogger("app")
app_logger.setLevel(logging.INFO)
if not app_logger.handlers:  # the module can be imported more than once (reload, tests)
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    app_logger.addHandler(_handler)

scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    drop_unused_salt_column()
    drop_username_unique_constraint()
    migrate_hike_table()
    migrate_party_member_table()
    SQLModel.metadata.create_all(engine)  # creates db + table on startup
    add_hike_description()
    add_hike_party_size()  # after migrate_hike_table: its rebuild has no party_size
    add_slot_table_occupied_seats()
    add_slot_menu_id()
    add_user_profile_columns()
    make_user_email_nullable()  # after add_user_profile_columns: the copy needs every column
    update_warden_seed_email()

    # add some sample data the first time the db is created
    with Session(engine) as session:
        seeding(session)
        seed_points(session)
        seed_hikes(session)  # after seed_points: the hikes go through the predefined points
        seed_overdue_hike(session)  # after seeding and seed_hikes: needs the sample hiker and a popular hike

    scheduler.add_job(check_overdue_hikes, "interval", seconds=15,
                      id="check_overdue_hikes", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown()


OLD_WARDEN_EMAIL = "luca.bonetti@rifugio.example"
WARDEN_EMAIL = "wardermh14@gmail.com"  # a real inbox: the overdue hike alerts are sent here

USERS = [
    # username, name, surname, email, password, role, mobile number, notes, emergency contact
    ("luca.bonetti", "Luca", "Bonetti", WARDEN_EMAIL, "warden", Roles.WARDEN,
     "+39 333 123 4567", "Available for on-call emergencies.", "+39 333 765 4321 - Marco Bonetti"),
    ("giulia.ferrero", "Giulia", "Ferrero", "giulia.ferrero@rifugio.example", "employee", Roles.EMPLOYEE,
     "+39 333 234 5678", None, "+39 333 987 6543 - Paolo Ferrero"),
    ("anna.rossi", "Anna", "Rossi", "anna.rossi@mail.example", "hiker", Roles.HIKER,
     "+39 333 345 6789", "Vegetarian meals preferred.", "+39 333 876 5432 - Elena Rossi"),
    ("paolo.bianchi", "Paolo", "Bianchi", "paolo.bianchi@mail.example", "hiker", Roles.HIKER,
     "+39 333 456 7890", "Arrives after 18:00.", "+39 333 654 3210 - Chiara Bianchi"),
]

TABLES = [
    # number, capacity, location
    (1, 4, "Main hall"),
    (2, 4, "Main hall"),
    (3, 6, "Main hall"),
    (4, 6, "Main hall"),
    (5, 8, "Main hall"),
    (6, 2, "Window"),
    (7, 2, "Window"),
    (8, 4, "Stube"),
    (9, 6, "Stube"),
    (10, 4, "Terrace"),
]

HUT_TIMEZONE = ZoneInfo("Europe/Rome")
SEED_WEEKS = 2  # the current week and the next one
DAY_SLOTS = [
    # start, end and menu (by its name) of the slots of every day, from Monday to Sunday;
    # every slot offers all the tables
    (time(7, 0), time(10, 0), "Breakfast Menu"),
    (time(12, 0), time(14, 0), "Polenta Menu"),
    (time(19, 0), time(23, 0), "Menu Piemontese"),
]

MENUS = [
    # predefined menus the staff can pick for a slot (the first line is the menu name)
    (
        'Menu Piemontese\n'
        '- Starters\n'
        '  - Piedmontese cured meats and toma cheese board, with breadsticks\n'
        '  - Vitello tonnato (sliced veal in a tuna-caper sauce)\n'
        '\n'
        '- First Course\n'
        '  - Agnolotti del plin (small pinched pasta) with roast gravy\n'
        '  - Porcini mushroom risotto\n'
        '\n'
        '- Main Course\n'
        '  - Beef braised in Barolo wine, with polenta\n'
        '  - Oven-baked sea bass with rosemary potatoes\n'
        '- Sides\n'
        '  - Sautéed black cabbage with garlic and chili\n'
        '  - Baked Potato with bbq sauce\n'
        '- Dessert\n'
        '  - Bonet (Piedmontese chocolate-amaretti pudding)\n'
        '  - Tiramisù'
    ),
    (
        'Menu Valdostano\n'
        '- Starters\n'
        "  - Lardo d'Arnad and mocetta (cured meat) with rye bread and honey\n"
        '  - Fontina cheese with chestnuts\n'
        '\n'
        '- First Course\n'
        '  - Zuppa alla valpellinentze (bread, cabbage and fontina soup)\n'
        '  - Gnocchi with fontina fondue\n'
        '\n'
        '- Main Course\n'
        '  - Carbonade (beef stew in red wine and spices), with polenta\n'
        '  - Polenta concia (polenta baked with butter and fontina)\n'
        '\n'
        '- Sides\n'
        '  - Savoy cabbage braised with speck\n'
        '  - Mountain potatoes baked in their skins\n'
        '\n'
        '- Dessert\n'
        '  - Tegole (thin almond biscuits)\n'
        '  - Mountain cream with berries'
    ),
    (
        'Polenta Menu\n'
        '- Starters\n'
        '  - Fried polenta squares with lardo and honey\n'
        '  - Grilled polenta crostini with gorgonzola and walnuts\n'
        '\n'
        '- First Course\n'
        '  - Polenta taragna (buckwheat and corn polenta with melted mountain cheese)\n'
        '  - Polenta uncia (polenta layered with butter, sage and cheese, baked)\n'
        '\n'
        '- Main Course\n'
        '  - Soft polenta with beef and red wine stew\n'
        '  - Polenta with sausages and porcini mushrooms\n'
        '\n'
        '- Sides\n'
        '  - Polenta concia (polenta baked with butter and fontina)\n'
        '  - Polenta pasticciata (baked polenta layers with ragù and cheese)\n'
        '\n'
        '- Dessert\n'
        '  - Amor polenta (corn flour and almond cake)\n'
        '  - Polenta e osei (Bergamo sponge cake with marzipan birds)'
    ),
    (
        'Breakfast Menu\n'
        '- Hot Drinks\n'
        '  - Espresso, cappuccino or caffè latte\n'
        '  - Tea, herbal infusions or hot chocolate\n'
        '\n'
        '- Bakery\n'
        '  - Homemade rye and wholemeal bread\n'
        '  - Croissants and Krapfen (jam-filled doughnuts)\n'
        '\n'
        '- Sweet\n'
        '  - Butter, honey and homemade berry jam\n'
        '  - Hazelnut cake and apple strudel\n'
        '\n'
        '- Savory\n'
        '  - Speck, mountain cheese and boiled eggs\n'
        '  - Polenta with fried egg and cheese\n'
        '\n'
        '- Fruit & Yogurt\n'
        '  - Mountain yogurt with muesli and berries\n'
        '  - Fresh fruit and fruit juices'
    ),
]

POINTS = [
    # predefined points around Sauze d'Oulx (TO), the only ones a suggested hike can use
    "Sauze d'Oulx",
    "Jouvenceaux",
    "Clotes",
    "Sportinia",
    "Monte Genevris",
    "Monte Triplex",
    "Colle Basset",
    "Monte Fraiteve",
    "Lago Nero",
    "Lago Laune",
]

HIKES = [
    # name, destination, average duration in minutes, points in the order they are passed, description
    ("Sportinia loop", "Sportinia", 180, ["Sauze d'Oulx", "Clotes", "Sportinia"],
     "From Sauze d'Oulx to Sportinia, passing through Clotes."),
    ("Lago Nero", "Lago Nero", 300, ["Sauze d'Oulx", "Sportinia", "Lago Nero"],
     "From Sauze d'Oulx to the lake, passing through Sportinia."),
    ("Monte Genevris", "Monte Genevris", 360, ["Sauze d'Oulx", "Sportinia", "Monte Genevris"],
     "From Sauze d'Oulx to Monte Genevris, passing through Sportinia."),
    ("Colle Basset and Monte Fraiteve", "Monte Fraiteve", 420,
     ["Sauze d'Oulx", "Sportinia", "Colle Basset", "Monte Fraiteve"],
     "From Sauze d'Oulx to Monte Fraiteve, passing through Sportinia and Colle Basset."),
    ("Lago Laune", "Lago Laune", 360, ["Jouvenceaux", "Sauze d'Oulx", "Monte Triplex", "Lago Laune"],
     "From Jouvenceaux to the lake, passing through Sauze d'Oulx and Monte Triplex."),
]


def week_slots(today: date) -> list[tuple[datetime, datetime, str]]: # pragma: no cover
    # start, end and menu name of every slot, in order, from the Monday of today's week
    monday = today - timedelta(days=today.weekday())
    return [(datetime.combine(day, start, HUT_TIMEZONE), datetime.combine(day, end, HUT_TIMEZONE), menu)
            for day in (monday + timedelta(days=offset) for offset in range(7 * SEED_WEEKS))
            for start, end, menu in DAY_SLOTS]


BOOKINGS = [
    # username, slot index in the last seeded week (not over yet), party size, [(table number, seats booked)], requirements
    ("anna.rossi", 0, 4, [(1, 4)], [(True, "1 peanut allergy"), (False, "1 vegan")]),
    ("paolo.bianchi", 1, 2, [(6, 2)], []),
    ("paolo.bianchi", 2, 5, [(4, 5)], [(False, "2 vegetarians")]),
    ("anna.rossi", 3, 10, [(5, 8), (7, 2)], []),  # a group split over two tables
    ("paolo.bianchi", 4, 3, [(2, 3)], [(True, "1 shellfish allergy")]),
    ("anna.rossi", 5, 6, [(3, 6)], []),
    ("paolo.bianchi", 6, 2, [(6, 2)], []),
    ("anna.rossi", 7, 4, [(8, 4)], [(False, "2 vegetarians")]),
]


def migrate_hike_table(): # pragma: no cover
    # older dbs have start_time/expected_arrival NOT NULL and no duration_minutes; sqlite can't alter
    # a column, so the table is rebuilt keeping the hikers' hikes. The old suggested hikes (seeded with
    # fixed times) are dropped with their points: seed_hikes adds them again with a duration
    inspector = inspect(engine)
    if not inspector.has_table("hike"):
        return
    if "duration_minutes" in {column["name"] for column in inspector.get_columns("hike")}:
        return

    columns = "id, hiker_id, name, destination_name, start_time, expected_arrival, arrived, suggested"
    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        if inspector.has_table("hike_point"):
            connection.exec_driver_sql(
                "DELETE FROM hike_point WHERE hike_id IN (SELECT id FROM hike WHERE suggested = 1)"
            )
        connection.exec_driver_sql(
            """
            CREATE TABLE hike_new (
                id INTEGER NOT NULL PRIMARY KEY,
                hiker_id INTEGER REFERENCES user (id),
                name VARCHAR NOT NULL,
                destination_name VARCHAR NOT NULL,
                start_time DATETIME,
                expected_arrival DATETIME,
                duration_minutes INTEGER,
                arrived BOOLEAN NOT NULL,
                suggested BOOLEAN NOT NULL,
                CONSTRAINT ck_hike_arrival_after_start CHECK (expected_arrival > start_time),
                CONSTRAINT ck_hike_duration_positive CHECK (duration_minutes > 0)
            )
            """
        )
        connection.exec_driver_sql(
            f"INSERT INTO hike_new ({columns}) SELECT {columns} FROM hike WHERE suggested = 0"
        )
        connection.exec_driver_sql("DROP TABLE hike")
        connection.exec_driver_sql("ALTER TABLE hike_new RENAME TO hike")
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")


def add_hike_description(): # pragma: no cover
    # older dbs have no description: the column is added empty, and filled only for the seeded
    # suggested hikes, which seed_hikes doesn't add again
    inspector = inspect(engine)
    if not inspector.has_table("hike"):
        return
    if "description" in {column["name"] for column in inspector.get_columns("hike")}:
        return

    with engine.begin() as connection:
        connection.exec_driver_sql("ALTER TABLE hike ADD COLUMN description VARCHAR")
        for name, _, _, _, description in HIKES:
            connection.exec_driver_sql(
                "UPDATE hike SET description = ? WHERE name = ? AND suggested = 1", (description, name)
            )


def drop_unused_salt_column(): # pragma: no cover
    inspector = inspect(engine)
    if not inspector.has_table("user"):
        return
    if "salt" not in {column["name"] for column in inspector.get_columns("user")}:
        return
    with engine.begin() as connection:
        connection.exec_driver_sql('ALTER TABLE "user" DROP COLUMN salt')


def drop_username_unique_constraint(): # pragma: no cover
    inspector = inspect(engine)
    if not inspector.has_table("user"):
        return
    unique_constraints = inspector.get_unique_constraints("user")
    if not any(constraint["column_names"] == ["username"] for constraint in unique_constraints):
        return

    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.exec_driver_sql(
            """
            CREATE TABLE user_new (
                id INTEGER NOT NULL PRIMARY KEY,
                username VARCHAR NOT NULL,
                name VARCHAR NOT NULL,
                surname VARCHAR NOT NULL,
                email VARCHAR NOT NULL,
                mobile_number VARCHAR,
                notes VARCHAR,
                emergency_contact VARCHAR,
                password_hash VARCHAR NOT NULL,
                role VARCHAR NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO user_new (
                id, username, name, surname, email, mobile_number, notes,
                emergency_contact, password_hash, role
            )
            SELECT id, username, name, surname, email, NULL, NULL, NULL, password_hash, role
            FROM user
            """
        )
        connection.exec_driver_sql('DROP TABLE "user"')
        connection.exec_driver_sql("ALTER TABLE user_new RENAME TO user")
        connection.exec_driver_sql("CREATE UNIQUE INDEX user_email ON user (email)")
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")


def add_user_profile_columns(): # pragma: no cover
    inspector = inspect(engine)
    if not inspector.has_table("user"):
        return

    existing_columns = {column["name"] for column in inspector.get_columns("user")}
    missing_columns = {
        "mobile_number": "VARCHAR",
        "notes": "VARCHAR",
        "emergency_contact": "VARCHAR",
        "must_change_password": "BOOLEAN NOT NULL DEFAULT 0",
        "is_guest": "BOOLEAN NOT NULL DEFAULT 0",  # existing users all have an account
    }
    with engine.begin() as connection:
        for column_name, column_type in missing_columns.items():
            if column_name not in existing_columns:
                connection.exec_driver_sql(
                    f'ALTER TABLE "user" ADD COLUMN {column_name} {column_type}'
                )


def make_user_email_nullable(): # pragma: no cover
    # guests give no email, but older dbs have email NOT NULL; sqlite can't alter a column,
    # so the table is rebuilt with the same rows and a nullable email
    inspector = inspect(engine)
    if not inspector.has_table("user"):
        return
    email = next(column for column in inspector.get_columns("user") if column["name"] == "email")
    if email["nullable"]:
        return

    columns = (
        "id, username, name, surname, email, mobile_number, notes, emergency_contact, "
        "password_hash, role, must_change_password, is_guest"
    )
    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.exec_driver_sql(
            """
            CREATE TABLE user_new (
                id INTEGER NOT NULL PRIMARY KEY,
                username VARCHAR NOT NULL,
                name VARCHAR NOT NULL,
                surname VARCHAR NOT NULL,
                email VARCHAR,
                mobile_number VARCHAR,
                notes VARCHAR,
                emergency_contact VARCHAR,
                password_hash VARCHAR NOT NULL,
                role VARCHAR NOT NULL,
                must_change_password BOOLEAN NOT NULL DEFAULT 0,
                is_guest BOOLEAN NOT NULL DEFAULT 0
            )
            """
        )
        connection.exec_driver_sql(f"INSERT INTO user_new ({columns}) SELECT {columns} FROM user")
        connection.exec_driver_sql('DROP TABLE "user"')
        connection.exec_driver_sql("ALTER TABLE user_new RENAME TO user")
        # several NULL emails are allowed by a unique index: only real emails must be unique
        connection.exec_driver_sql("CREATE UNIQUE INDEX user_email ON user (email)")
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")


def add_slot_table_occupied_seats(): # pragma: no cover
    inspector = inspect(engine)
    if not inspector.has_table("slot_table"):
        return
    columns = {column["name"] for column in inspector.get_columns("slot_table")}
    if "occupied_seats" in columns:
        return

    with engine.begin() as connection:
        connection.exec_driver_sql(
            'ALTER TABLE "slot_table" ADD COLUMN occupied_seats INTEGER NOT NULL DEFAULT 0'
        )
        connection.exec_driver_sql(
            """
            UPDATE slot_table
            SET occupied_seats = COALESCE((
                SELECT SUM(seats_booked)
                FROM booking_table
                WHERE booking_table.slot_table_id = slot_table.id
            ), 0)
            """
        )


def add_slot_menu_id(): # pragma: no cover
    # create_all does not add columns to an existing table: add slot.menu_id to older dbs
    inspector = inspect(engine)
    if not inspector.has_table("slot"):
        return
    if "menu_id" in {column["name"] for column in inspector.get_columns("slot")}:
        return
    with engine.begin() as connection:
        connection.exec_driver_sql('ALTER TABLE "slot" ADD COLUMN menu_id INTEGER REFERENCES menu (id)')


def update_warden_seed_email(): # pragma: no cover
    # older dbs were seeded with a sample address: move the seeded warden to the real one,
    # only if the email was never changed and the new one isn't taken (emails are unique)
    inspector = inspect(engine)
    if not inspector.has_table("user"):
        return
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            UPDATE user SET email = ?
            WHERE username = 'luca.bonetti' AND email = ?
              AND NOT EXISTS (SELECT 1 FROM user WHERE email = ?)
            """,
            (WARDEN_EMAIL, OLD_WARDEN_EMAIL, WARDEN_EMAIL),
        )


def add_hike_party_size(): # pragma: no cover
    # create_all does not add columns to an existing table: add hike.party_size to older dbs.
    # sqlite accepts a named CHECK on ADD COLUMN; existing rows get NULL, which passes it
    inspector = inspect(engine)
    if not inspector.has_table("hike"):
        return
    if "party_size" in {column["name"] for column in inspector.get_columns("hike")}:
        return
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE hike ADD COLUMN party_size INTEGER "
            "CONSTRAINT ck_hike_party_size_positive CHECK (party_size > 0)"
        )


def migrate_party_member_table(): # pragma: no cover
    # older dbs have party_member.emergency_contact NOT NULL instead of phone_number; sqlite can't
    # alter a column, so the table is rebuilt keeping the members. An emergency contact is not the
    # member's own phone, so phone_number starts empty
    inspector = inspect(engine)
    if not inspector.has_table("party_member"):
        return
    if "phone_number" in {column["name"] for column in inspector.get_columns("party_member")}:
        return

    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.exec_driver_sql(
            """
            CREATE TABLE party_member_new (
                id INTEGER NOT NULL PRIMARY KEY,
                hike_id INTEGER NOT NULL REFERENCES hike (id),
                name VARCHAR NOT NULL,
                surname VARCHAR NOT NULL,
                phone_number VARCHAR
            )
            """
        )
        connection.exec_driver_sql(
            "INSERT INTO party_member_new (id, hike_id, name, surname) "
            "SELECT id, hike_id, name, surname FROM party_member"
        )
        connection.exec_driver_sql("DROP TABLE party_member")
        connection.exec_driver_sql("ALTER TABLE party_member_new RENAME TO party_member")
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")


def seed_points(session: Session): # pragma: no cover
    # reference data, not sample data: added even without SEED_DATA, and also to a db created before points existed
    if session.exec(select(Point)).first():
        return
    with transaction(session):
        session.add_all([Point(name=name, predefined=True) for name in POINTS])


def seed_hikes(session: Session): # pragma: no cover
    # popular suggested hikes: reference data like the points, added even without SEED_DATA, only once.
    # only suggested hikes count: hikes made through the api are never suggested
    if session.exec(select(Hike).where(Hike.suggested == True)).first():  # noqa: E712
        return
    points = {point.name: point for point in session.exec(select(Point).where(Point.predefined == True))}  # noqa: E712
    with transaction(session):
        for name, destination, duration_minutes, stops, description in HIKES:
            # no start/arrival: a suggested hike only says how long it takes on average
            hike = Hike(name=name, destination_name=destination, duration_minutes=duration_minutes,
                        description=description, suggested=True)
            session.add(hike)
            session.flush()  # gives the hike its id, needed by hike_point
            session.add_all([HikePoint(hike_id=hike.id, point_id=points[stop].id) for stop in stops])


OVERDUE_HOURS = 5
OVERDUE_PARTIES = {
    # username: (party size, the hiker included, [(name, surname, phone number)] of the other members)
    "anna.rossi": (3, [("Marta", "Rossi", "+39 333 567 8901"), ("Davide", "Conti", "+39 333 678 9012")]),
    "paolo.bianchi": (2, [("Sara", "Bianchi", None)]),  # the phone number is optional
}


def seed_overdue_hike(session: Session): # pragma: no cover
    # OVERDUE_SEED: every sample hiker gets a copy of a popular hike that should have ended 5 hours ago,
    # a different hike each, picked at random, with the party of OVERDUE_PARTIES
    if not OVERDUE_SEED:
        return
    usernames = [username for username, *_, role, _, _, _ in USERS if role == Roles.HIKER]
    hikers = session.exec(select(User).where(col(User.username).in_(usernames))).all()
    populars = session.exec(
        select(Hike).where(col(Hike.name).in_([name for name, *_ in HIKES]), Hike.suggested == True)  # noqa: E712
    ).all()
    if not hikers or not populars:
        return

    now = datetime.now(timezone.utc)
    # the sample hikers' hikes still in the alert window (late, but not past the last alert hour)
    active = session.exec(select(Hike).where(
        col(Hike.hiker_id).in_([hiker.id for hiker in hikers]),
        Hike.suggested == False,  # noqa: E712
        Hike.arrived == False,    # noqa: E712
        Hike.expected_arrival < now,
        Hike.expected_arrival > now - timedelta(hours=LAST_ALERT_HOURS + 1),
    )).all()
    # a new hike only for the hikers without one, and never one that another hiker is still on
    waiting = [hiker for hiker in hikers if hiker.id not in {hike.hiker_id for hike in active}]
    free = [popular for popular in populars if popular.name not in {hike.name for hike in active}]
    if not waiting or not free:
        return

    expected_arrival = now - timedelta(hours=OVERDUE_HOURS)
    with transaction(session):
        # zip stops at the shorter list: with more hikers than free hikes, the extra hikers wait
        for hiker, popular in zip(waiting, random.sample(free, min(len(waiting), len(free)))):
            point_ids = session.exec(
                select(HikePoint.point_id).where(HikePoint.hike_id == popular.id).order_by(HikePoint.id)
            ).all()
            party_size, members = OVERDUE_PARTIES.get(hiker.username, (None, []))
            hike = Hike(hiker_id=hiker.id, name=popular.name, destination_name=popular.destination_name,
                        description=popular.description, duration_minutes=popular.duration_minutes,
                        start_time=expected_arrival - timedelta(minutes=popular.duration_minutes),
                        expected_arrival=expected_arrival, party_size=party_size)
            session.add(hike)
            session.flush()  # gives the hike its id, needed by hike_point and party_member
            session.add_all([HikePoint(hike_id=hike.id, point_id=point_id) for point_id in point_ids])
            session.add_all([PartyMember(hike_id=hike.id, name=name, surname=surname, phone_number=phone_number)
                             for name, surname, phone_number in members])


def seeding(session: Session): # pragma: no cover
    # only when SEED_DATA is on, and only the first time the db is created
    if not DATA_SEED:
        return
    if session.exec(select(User)).first():
        return
    with transaction(session):
        users = {}
        for username, name, surname, email, password, role, mobile_number, notes, emergency_contact in USERS:
            users[username] = User(username=username, name=name, surname=surname, email=email,
                                   mobile_number=mobile_number, notes=notes,
                                   emergency_contact=emergency_contact,
                                   password_hash=hash_password(password), role=role)
        tables = {number: Table(number=number, capacity=capacity, location=location)
                  for number, capacity, location in TABLES}
        menus = {text_menu.split("\n", 1)[0]: Menu(text_menu=text_menu, predefined=True)
                 for text_menu in MENUS}
        session.add_all([*users.values(), *tables.values(), *menus.values()])
        session.flush()  # gives the rows their ids, needed by the foreign keys below

        # the db wants timezone-aware datetimes: slot times are in the hut's local time
        slots = [Slot(start_time=start, end_time=end, created_by=users["luca.bonetti"].id,
                      menu_id=menus[menu].id)
                 for start, end, menu in week_slots(datetime.now(HUT_TIMEZONE).date())]
        session.add_all(slots)
        session.flush()

        last_week = (SEED_WEEKS - 1) * 7 * len(DAY_SLOTS)
        bookings = [(username, last_week + i, party_size, assignments, requirements)
                    for username, i, party_size, assignments, requirements in BOOKINGS]

        occupied_seats = {(i, number): 0
                          for i in range(len(slots)) for number in tables}
        for _, i, party_size, assignments, _ in bookings:
            assigned_seats = sum(seats for _, seats in assignments)
            if assigned_seats != party_size:
                raise ValueError(
                    f"Seed booking for slot {i} assigns {assigned_seats} seats "
                    f"for a party of {party_size}"
                )
            for number, seats in assignments:
                occupied_seats[i, number] += seats

        slot_tables = {
            (i, number): SlotTable(
                slot_id=slot.id,
                table_id=table.id,
                occupied_seats=occupied_seats[i, number],
            )
            for i, slot in enumerate(slots)
            for number, table in tables.items()
            if occupied_seats[i, number] <= table.capacity
        }
        if len(slot_tables) != len(slots) * len(tables):
            raise ValueError("Seed booking exceeds a table capacity")
        session.add_all(slot_tables.values())
        session.flush()

        for username, i, party_size, seats, requirements in bookings:
            booking = Booking(user_id=users[username].id, slot_id=slots[i].id, party_size=party_size)
            session.add(booking)
            session.flush()
            session.add_all([BookingTable(booking_id=booking.id, slot_table_id=slot_tables[i, number].id,
                                          seats_booked=seats_booked)
                             for number, seats_booked in seats])
            session.add_all(
                [
                    BookingRequirement(
                        booking_id=booking.id,
                        allergies=allergies,
                        description=description,
                    )
                    for allergies, description in requirements
                ]
            )


app = FastAPI(lifespan=lifespan)

app.add_middleware(BookingUpdateMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(slot.router)
app.include_router(slot.management_router)
app.include_router(tables.router)
app.include_router(auth.router)
app.include_router(booking.router)
app.include_router(availability.router)
app.include_router(menu.router)
app.include_router(hike.router)
app.include_router(point.router)
app.include_router(user.router)


"""
app.include_router(tickets.router)
app.include_router(services.router)
app.include_router(counters.router)
"""
