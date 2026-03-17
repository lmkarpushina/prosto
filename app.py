import os
import sqlite3
import time
from datetime import datetime, timedelta

from flask import Flask, flash, redirect, render_template, request, session, url_for

from init_db import init_db

DB = "family_tasks.db"
HEAD_ROLE = "Глава семьи"
MEMBER_ROLE = "Участник семьи"
DEFAULT_COLOR = "#a8e05f"
QUICK_DEADLINES = [
    "30 минут",
    "1 час",
    "2 часа",
    "3 часа",
    "6 часов",
    "сегодня",
    "завтра",
    "3 дня",
    "неделя",
]
PROFILE_COLORS = ["#8ecbff", "#ff9fc8", "#a8e05f", "#ffd85c", "#c5a3ff"]
PET_STAGES = [
    {
        "name": "Лунное яйцо",
        "emoji": "🥚",
        "css": "pet-stage-1",
        "subtitle": "Самое начало. Питомец только просыпается и ждет первых маленьких побед.",
        "min_level": 0,
    },
    {
        "name": "Теплый птенец",
        "emoji": "🐥",
        "css": "pet-stage-2",
        "subtitle": "Он уже узнает вас и радуется каждому выполненному делу.",
        "min_level": 3,
    },
    {
        "name": "Пушистый крольчонок",
        "emoji": "🐰",
        "css": "pet-stage-3",
        "subtitle": "Питомец становится быстрее и смелее. Домашние дела идут заметно бодрее.",
        "min_level": 6,
    },
    {
        "name": "Лесной лисенок",
        "emoji": "🦊",
        "css": "pet-stage-4",
        "subtitle": "Любопытный помощник, который особенно любит серии выполненных задач.",
        "min_level": 9,
    },
    {
        "name": "Северный олененок",
        "emoji": "🦌",
        "css": "pet-stage-5",
        "subtitle": "Питомец становится благородным и уверенным. Семейный прогресс уже хорошо виден.",
        "min_level": 12,
    },
    {
        "name": "Морская выдра",
        "emoji": "🦦",
        "css": "pet-stage-6",
        "subtitle": "Игривый этап: питомец уже большой и очень любит большие семейные цели.",
        "min_level": 15,
    },
    {
        "name": "Полуночная сова",
        "emoji": "🦉",
        "css": "pet-stage-7",
        "subtitle": "Мудрый питомец, который внимательно хранит все достижения семьи.",
        "min_level": 18,
    },
    {
        "name": "Звездный кит",
        "emoji": "🐋",
        "css": "pet-stage-8",
        "subtitle": "Огромная и редкая форма для тех, кто уже давно уверенно идет вперед.",
        "min_level": 21,
    },
    {
        "name": "Небесный единорог",
        "emoji": "🦄",
        "css": "pet-stage-9",
        "subtitle": "Самая последняя форма питомца. Значит, вы собрали уже очень большой прогресс.",
        "min_level": 24,
    },
]

app = Flask(__name__)
app.secret_key = "supersecretkey"

init_db()


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def now_ts():
    return int(time.time())


def is_user_head(conn, user_id, family_id=None):
    if not user_id or not family_id:
        return False
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM family_heads WHERE family_id = ? AND user_id = ?",
        (family_id, user_id),
    )
    return cur.fetchone() is not None


def sync_session(conn):
    if "user_id" not in session:
        return None

    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],))
    user = cur.fetchone()
    if not user:
        session.clear()
        return None

    family_id = user["family_id"]
    is_head = is_user_head(conn, user["id"], family_id)
    role = HEAD_ROLE if is_head else (MEMBER_ROLE if family_id else None)

    session["user"] = user["login"]
    session["user_id"] = user["id"]
    session["family_id"] = family_id
    session["role"] = role
    session["theme_color"] = user["color"] or DEFAULT_COLOR
    return user


def can_manage_family(conn):
    return is_user_head(conn, session.get("user_id"), session.get("family_id"))


def format_deadline_ts(quick_value):
    now = datetime.now()
    mapping = {
        "30 минут": now + timedelta(minutes=30),
        "1 час": now + timedelta(hours=1),
        "2 часа": now + timedelta(hours=2),
        "3 часа": now + timedelta(hours=3),
        "6 часов": now + timedelta(hours=6),
        "сегодня": now.replace(hour=23, minute=59, second=59, microsecond=0),
        "завтра": (now + timedelta(days=1)).replace(
            hour=23, minute=59, second=59, microsecond=0
        ),
        "3 дня": now + timedelta(days=3),
        "неделя": now + timedelta(days=7),
    }
    dt = mapping.get(quick_value)
    return int(dt.timestamp()) if dt else None


def hex_to_rgb(value):
    value = (value or DEFAULT_COLOR).lstrip("#")
    if len(value) != 6:
        value = DEFAULT_COLOR.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def blend_hex(value, target, ratio):
    base = hex_to_rgb(value)
    target_rgb = hex_to_rgb(target)
    mixed = tuple(
        max(0, min(255, round(base[i] * (1 - ratio) + target_rgb[i] * ratio)))
        for i in range(3)
    )
    return rgb_to_hex(mixed)


def build_theme(color):
    accent = color or DEFAULT_COLOR
    return {
        "accent": accent,
        "accent_strong": blend_hex(accent, "#243020", 0.22),
        "accent_soft": blend_hex(accent, "#ffffff", 0.76),
        "bg": blend_hex(accent, "#ffffff", 0.9),
        "bg_deep": blend_hex(accent, "#ffffff", 0.78),
        "surface": blend_hex(accent, "#ffffff", 0.94),
        "line": blend_hex(accent, "#ffffff", 0.56),
        "shadow": blend_hex(accent, "#7a8794", 0.42),
    }


def level_from_total_points(points):
    return max(0, int(points or 0) // 10)


def get_level_progress(points):
    points = max(0, int(points or 0))
    level = level_from_total_points(points)
    level_floor = level * 10
    next_level_points = (level + 1) * 10
    points_into_level = points - level_floor
    points_to_next_level = next_level_points - points
    progress_percent = int((points_into_level / 10) * 100)
    return {
        "level": level,
        "points": points,
        "points_into_level": points_into_level,
        "next_level_points": next_level_points,
        "points_to_next_level": points_to_next_level,
        "progress_percent": progress_percent,
    }


def get_pet_stage(level):
    stage = PET_STAGES[0]
    stage_index = 0
    for index, candidate in enumerate(PET_STAGES):
        if level >= candidate["min_level"]:
            stage = candidate
            stage_index = index
        else:
            break

    next_stage = PET_STAGES[stage_index + 1] if stage_index + 1 < len(PET_STAGES) else None
    stage_data = dict(stage)
    stage_data["stage_index"] = stage_index
    stage_data["next_stage_name"] = next_stage["name"] if next_stage else None
    stage_data["next_stage_level"] = next_stage["min_level"] if next_stage else None
    stage_data["levels_to_next_stage"] = (
        max(0, next_stage["min_level"] - level) if next_stage else 0
    )
    return stage_data


def award_new_achievements(cur, user_id, family_id, pet_level):
    if not family_id:
        return []

    cur.execute(
        """
        SELECT a.id, a.title, a.description, a.target_level
        FROM achievements a
        LEFT JOIN user_achievements ua
            ON ua.achievement_id = a.id AND ua.user_id = ?
        WHERE a.family_id = ?
          AND a.assigned_user_id = ?
          AND a.target_level <= ?
          AND ua.id IS NULL
        ORDER BY a.target_level ASC
        """,
        (user_id, family_id, user_id, pet_level),
    )
    unlocked = cur.fetchall()
    for achievement in unlocked:
        cur.execute(
            """
            INSERT INTO user_achievements (user_id, achievement_id, unlocked_at)
            VALUES (?, ?, ?)
            """,
            (user_id, achievement["id"], now_ts()),
        )
    return unlocked


def get_family_members(cur, family_id):
    cur.execute(
        """
        SELECT
            u.id,
            u.login,
            u.points,
            CAST(u.points / 10 AS INTEGER) AS pet_level,
            u.color,
            CASE WHEN fh.user_id IS NULL THEN 0 ELSE 1 END AS is_head
        FROM users u
        LEFT JOIN family_heads fh
            ON fh.user_id = u.id AND fh.family_id = u.family_id
        WHERE u.family_id = ?
        ORDER BY is_head DESC, u.points DESC, u.login ASC
        """,
        (family_id,),
    )
    return cur.fetchall()


def get_family_achievements(cur, family_id, user_id):
    cur.execute(
        """
        SELECT
            a.*,
            CASE WHEN ua.id IS NULL THEN 0 ELSE 1 END AS unlocked
        FROM achievements a
        LEFT JOIN user_achievements ua
            ON ua.achievement_id = a.id AND ua.user_id = ?
        WHERE a.family_id = ?
          AND a.assigned_user_id = ?
        ORDER BY a.target_level ASC, a.id ASC
        """,
        (user_id, family_id, user_id),
    )
    return cur.fetchall()


def get_current_user_bundle(conn):
    user = sync_session(conn)
    if not user:
        return None

    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            u.id,
            u.login,
            u.family_id,
            u.points,
            CAST(u.points / 10 AS INTEGER) AS pet_level,
            u.color,
            CASE WHEN fh.user_id IS NULL THEN 0 ELSE 1 END AS is_head
        FROM users u
        LEFT JOIN family_heads fh
            ON fh.user_id = u.id AND fh.family_id = u.family_id
        WHERE u.id = ?
        """,
        (user["id"],),
    )
    row = cur.fetchone()
    if not row:
        return None

    user = dict(row)
    user["progress"] = get_level_progress(user["points"])
    return user


def get_head_count(cur, family_id):
    cur.execute("SELECT COUNT(*) AS cnt FROM family_heads WHERE family_id = ?", (family_id,))
    return cur.fetchone()["cnt"]


def get_member_count(cur, family_id):
    cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE family_id = ?", (family_id,))
    return cur.fetchone()["cnt"]


def require_login():
    if "user" not in session:
        return redirect(url_for("index"))
    return None


@app.context_processor
def inject_theme():
    theme_color = session.get("theme_color", DEFAULT_COLOR)
    if session.get("user_id"):
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT color FROM users WHERE id = ?", (session["user_id"],))
            row = cur.fetchone()
            conn.close()
            if row and row["color"]:
                theme_color = row["color"]
                session["theme_color"] = theme_color
        except Exception:
            pass
    return {"theme": build_theme(theme_color)}


@app.before_request
def before_request():
    try:
        conn = get_db()
        sync_session(conn)
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE users
            SET pet_level = CAST(points / 10 AS INTEGER)
            WHERE pet_level != CAST(points / 10 AS INTEGER)
            """
        )
        now = now_ts()
        cur.execute(
            """
            SELECT * FROM tasks
            WHERE assigned_to IS NOT NULL
              AND done = 0
              AND COALESCE(submitted, 0) = 0
              AND deadline_ts IS NOT NULL
              AND start_ts IS NOT NULL
              AND deadline_ts < ?
            """,
            (now,),
        )
        overdue_tasks = cur.fetchall()
        for task in overdue_tasks:
              cur.execute(
                  "UPDATE users SET points = MAX(0, points - ?) WHERE login = ?",
                  (task["points"], task["assigned_to"]),
              )
              cur.execute(
                  """
                  UPDATE tasks
                  SET assigned_to = NULL, start_ts = NULL, submitted = 0, submitted_ts = NULL
                  WHERE id = ?
                  """,
                  (task["id"],),
              )
        conn.commit()
        conn.close()
    except Exception:
        pass


@app.route("/")
def index():
    if "user" in session:
        return redirect(url_for("main"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        login = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        if not login or not password:
            flash("Введите логин и пароль.")
            return redirect(url_for("register"))

        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (login, password, color) VALUES (?, ?, ?)",
                (login, password, DEFAULT_COLOR),
            )
            conn.commit()
            session["user_id"] = cur.lastrowid
            session["user"] = login
            session["family_id"] = None
            session["role"] = None
            conn.close()
            flash("Аккаунт создан. Теперь можно выбрать семью.")
            return redirect(url_for("choose_family"))
        except sqlite3.IntegrityError:
            conn.close()
            flash("Такой логин уже занят.")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM users WHERE login = ? AND password = ?",
            (login, password),
        )
        user = cur.fetchone()
        if not user:
            conn.close()
            flash("Неверный логин или пароль.")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["user"] = user["login"]
        sync_session(conn)
        conn.close()
        flash("Вы вошли в аккаунт.")
        return redirect(url_for("main"))

    return render_template("login.html")


@app.route("/choose_family")
def choose_family():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    return render_template("choose_family.html")


@app.route("/create_family", methods=["GET", "POST"])
def create_family():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    if request.method == "POST":
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO families (owner) VALUES (?)", (session["user"],))
        family_id = cur.lastrowid
        cur.execute(
            "UPDATE users SET family_id = ?, role = ? WHERE id = ?",
            (family_id, HEAD_ROLE, session["user_id"]),
        )
        cur.execute(
            "INSERT OR IGNORE INTO family_heads (family_id, user_id, granted_at) VALUES (?, ?, ?)",
            (family_id, session["user_id"], now_ts()),
        )
        conn.commit()
        sync_session(conn)
        conn.close()
        flash(f"Семья создана. Код семьи: {family_id}.")
        return redirect(url_for("main"))

    return render_template("create_family.html")


@app.route("/join_family", methods=["GET", "POST"])
def join_family():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    if request.method == "POST":
        family_id_raw = request.form.get("family_id", "").strip()
        if not family_id_raw.isdigit():
            flash("Введите числовой код семьи.")
            return redirect(url_for("join_family"))

        family_id = int(family_id_raw)
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM families WHERE id = ?", (family_id,))
        family = cur.fetchone()
        if not family:
            conn.close()
            flash("Семья с таким кодом не найдена.")
            return redirect(url_for("join_family"))

        cur.execute(
            "UPDATE users SET family_id = ?, role = ? WHERE id = ?",
            (family_id, MEMBER_ROLE, session["user_id"]),
        )
        cur.execute(
            "DELETE FROM family_heads WHERE user_id = ? AND family_id != ?",
            (session["user_id"], family_id),
        )
        conn.commit()
        sync_session(conn)
        conn.close()
        flash("Вы присоединились к семье.")
        return redirect(url_for("main"))

    return render_template("join_family.html")


@app.route("/main")
def main():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not current_user:
        conn.close()
        return redirect(url_for("index"))

    cur = conn.cursor()
    tasks = []
    members = []
    personal_achievements = []
    pending_reviews = []
    family = None
    if current_user["family_id"]:
        cur.execute("SELECT * FROM families WHERE id = ?", (current_user["family_id"],))
        family = cur.fetchone()
        cur.execute(
            """
            SELECT *
            FROM tasks
            WHERE family_id = ?
              AND assigned_to IS NULL
              AND done = 0
              AND COALESCE(submitted, 0) = 0
            ORDER BY urgent DESC, deadline_ts IS NULL, deadline_ts ASC, id DESC
            """,
            (current_user["family_id"],),
        )
        tasks = cur.fetchall()
        if current_user["is_head"]:
            cur.execute(
                """
                SELECT *
                FROM tasks
                WHERE family_id = ?
                  AND done = 0
                  AND COALESCE(submitted, 0) = 1
                ORDER BY urgent DESC, submitted_ts DESC, id DESC
                """,
                (current_user["family_id"],),
            )
            pending_reviews = cur.fetchall()
        members = get_family_members(cur, current_user["family_id"])
        personal_achievements = get_family_achievements(
            cur, current_user["family_id"], current_user["id"]
        )

    pet_stage = get_pet_stage(current_user["pet_level"] or 0)
    conn.close()
    return render_template(
        "main.html",
        user=current_user,
        family=family,
        tasks=tasks,
        members=members,
        pet_stage=pet_stage,
        personal_achievements=personal_achievements,
        pending_reviews=pending_reviews,
    )


@app.route("/add_task", methods=["GET", "POST"])
def add_task():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    sync_session(conn)
    if not can_manage_family(conn):
        conn.close()
        flash("Добавлять дела могут только главы семьи.")
        return redirect(url_for("main"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        points_raw = request.form.get("points", "0").strip()
        quick_deadline = request.form.get("quick_deadline", "").strip()
        urgent = 1 if request.form.get("urgent") == "on" else 0

        if not title:
            conn.close()
            flash("Укажите название дела.")
            return redirect(url_for("add_task"))

        try:
            points = max(1, int(points_raw))
        except ValueError:
            conn.close()
            flash("Баллы должны быть числом.")
            return redirect(url_for("add_task"))

        deadline_ts = format_deadline_ts(quick_deadline) if quick_deadline else None
        deadline_text = quick_deadline if quick_deadline else ""

        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO tasks (
                family_id, title, points, deadline_text, deadline_ts, urgent, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["family_id"],
                title,
                points,
                deadline_text,
                deadline_ts,
                urgent,
                session["user"],
            ),
        )
        conn.commit()
        conn.close()
        flash("Новое дело добавлено в общий список.")
        return redirect(url_for("main"))

    conn.close()
    return render_template(
        "add_task.html",
        quicks=QUICK_DEADLINES,
    )


@app.route("/task/<int:task_id>")
def task_view(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()
    cur.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    task = cur.fetchone()
    conn.close()
    if not task:
        flash("Дело не найдено.")
        return redirect(url_for("main"))

    if current_user["family_id"] != task["family_id"] and task["assigned_to"] != current_user["login"]:
        flash("Нет доступа к этому делу.")
        return redirect(url_for("main"))

    return render_template("task_view.html", task=task)


@app.route("/take_task/<int:task_id>")
def take_task(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT * FROM tasks
        WHERE id = ? AND family_id = ? AND assigned_to IS NULL AND done = 0
          AND COALESCE(submitted, 0) = 0
        """,
        (task_id, current_user["family_id"]),
    )
    task = cur.fetchone()
    if not task:
        conn.close()
        flash("Это дело уже занято или недоступно.")
        return redirect(url_for("main"))

    cur.execute(
        "UPDATE tasks SET assigned_to = ?, start_ts = ?, submitted = 0, submitted_ts = NULL WHERE id = ?",
        (current_user["login"], now_ts(), task_id),
    )
    conn.commit()
    conn.close()
    flash("Дело добавлено в ваши задачи.")
    return redirect(url_for("my_tasks"))


@app.route("/my_tasks")
def my_tasks():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM tasks
        WHERE assigned_to = ? AND done = 0
        ORDER BY urgent DESC, deadline_ts IS NULL, deadline_ts ASC, id DESC
        """,
        (current_user["login"],),
    )
    tasks = cur.fetchall()
    conn.close()
    return render_template("my_tasks.html", tasks=tasks, user=current_user)


@app.route("/drop_task/<int:task_id>", methods=["POST"])
def drop_task(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM tasks
        WHERE id = ?
          AND assigned_to = ?
          AND done = 0
          AND COALESCE(submitted, 0) = 0
        """,
        (task_id, current_user["login"]),
    )
    task = cur.fetchone()
    if not task:
        conn.close()
        return redirect(url_for("my_tasks"))

    cur.execute(
        "UPDATE tasks SET assigned_to = NULL, start_ts = NULL WHERE id = ?",
        (task_id,),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("my_tasks"))


@app.route("/complete_task/<int:task_id>", methods=["POST"])
def complete_task(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not current_user["is_head"]:
        conn.close()
        return redirect(url_for("my_tasks"))

    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM tasks
        WHERE id = ?
          AND assigned_to = ?
          AND done = 0
          AND COALESCE(submitted, 0) = 0
        """,
        (task_id, current_user["login"]),
    )
    task = cur.fetchone()
    if not task:
        conn.close()
        return redirect(url_for("my_tasks"))

    points = int(task["points"] or 0)
    old_level = current_user["pet_level"]
    new_points = current_user["points"] + points
    new_level = level_from_total_points(new_points)

    cur.execute(
        "UPDATE users SET points = ?, pet_level = ? WHERE id = ?",
        (new_points, new_level, current_user["id"]),
    )
    cur.execute(
        "UPDATE tasks SET done = 1, submitted = 0, submitted_ts = NULL WHERE id = ?",
        (task_id,),
    )
    award_new_achievements(cur, current_user["id"], current_user["family_id"], new_level)
    conn.commit()
    conn.close()
    return redirect(url_for("my_tasks"))


@app.route("/submit_task/<int:task_id>")
def submit_task(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM tasks
        WHERE id = ?
          AND assigned_to = ?
          AND done = 0
          AND COALESCE(submitted, 0) = 0
        """,
        (task_id, current_user["login"]),
    )
    task = cur.fetchone()
    if not task:
        conn.close()
        flash("???? ?? ???????, ??? ?????????? ?? ???????? ??? ?????????.")
        return redirect(url_for("my_tasks"))

    cur.execute(
        "UPDATE tasks SET submitted = 1, submitted_ts = ? WHERE id = ?",
        (now_ts(), task_id),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("my_tasks"))


@app.route("/approve_task/<int:task_id>", methods=["POST"])
def approve_task(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not current_user["is_head"]:
        conn.close()
        flash("???????????? ?????????? ????? ?????? ????? ?????.")
        return redirect(url_for("main"))

    cur = conn.cursor()
    cur.execute(
        """
        SELECT u.id AS user_id, u.points AS user_points, CAST(u.points / 10 AS INTEGER) AS pet_level, t.*
        FROM tasks t
        JOIN users u ON u.login = t.assigned_to AND u.family_id = t.family_id
        WHERE t.id = ?
          AND t.family_id = ?
          AND t.done = 0
          AND COALESCE(t.submitted, 0) = 1
        """,
        (task_id, current_user["family_id"]),
    )
    task = cur.fetchone()
    if not task:
        conn.close()
        flash("??? ?????? ?????????? ??? ?????????????.")
        return redirect(url_for("main"))

    points = int(task["points"] or 0)
    old_level = int(task["pet_level"] or 0)
    new_points = int(task["user_points"] or 0) + points
    new_level = level_from_total_points(new_points)
    level_gain = max(0, new_level - old_level)

    cur.execute(
        "UPDATE users SET points = ?, pet_level = ? WHERE id = ?",
        (new_points, new_level, task["user_id"]),
    )
    cur.execute(
        "UPDATE tasks SET done = 1, submitted = 0, submitted_ts = NULL WHERE id = ?",
        (task_id,),
    )
    unlocked = award_new_achievements(cur, task["user_id"], current_user["family_id"], new_level)
    conn.commit()
    conn.close()

    if level_gain > 0:
        flash(f"?????? ????????????. {task['assigned_to']} ???????? +{points} ?????? ? +{level_gain} ? ?????? ???????.")
    else:
        next_level_in = get_level_progress(new_points)["points_to_next_level"]
        flash(
            f"?????? ????????????. {task['assigned_to']} ???????? +{points} ??????. ?? ?????????? ?????? ???????? {next_level_in} ??????."
        )
    for achievement in unlocked:
        flash(f"????? ?????????? ? {task['assigned_to']}: {achievement['title']} (??????? {achievement['target_level']}).")
    return redirect(url_for("main"))


@app.route("/reject_task/<int:task_id>", methods=["POST"])
def reject_task(task_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not current_user["is_head"]:
        conn.close()
        flash("?????????? ?????? ????? ?????? ????? ?????.")
        return redirect(url_for("main"))

    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM tasks
        WHERE id = ?
          AND family_id = ?
          AND done = 0
          AND COALESCE(submitted, 0) = 1
        """,
        (task_id, current_user["family_id"]),
    )
    task = cur.fetchone()
    if not task:
        conn.close()
        flash("??? ?????? ?????????? ??? ????????.")
        return redirect(url_for("main"))

    cur.execute(
        "UPDATE tasks SET submitted = 0, submitted_ts = NULL WHERE id = ?",
        (task_id,),
    )
    conn.commit()
    conn.close()
    flash(f"?????? ?????????? ????????? {task['assigned_to']} ?? ?????????.")
    return redirect(url_for("main"))

    points = int(task["points"] or 0)
    old_level = current_user["pet_level"]
    new_points = current_user["points"] + points
    new_level = level_from_total_points(new_points)
    level_gain = max(0, new_level - old_level)

    cur.execute(
        "UPDATE users SET points = ?, pet_level = ? WHERE id = ?",
        (new_points, new_level, current_user["id"]),
    )
    cur.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
    unlocked = award_new_achievements(
        cur, current_user["id"], current_user["family_id"], new_level
    )
    conn.commit()
    conn.close()

    if level_gain > 0:
        flash(f"Дело завершено. +{points} баллов и +{level_gain} к уровню питомца.")
    else:
        next_level_in = get_level_progress(new_points)["points_to_next_level"]
        flash(
            f"Дело завершено. +{points} баллов. До следующего уровня питомца осталось {next_level_in} баллов."
        )
    for achievement in unlocked:
        flash(
            f"Новое достижение: {achievement['title']} (уровень {achievement['target_level']})."
        )
    return redirect(url_for("my_tasks"))


@app.route("/family_menu", methods=["GET", "POST"])
def family_menu():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not current_user["family_id"]:
        conn.close()
        flash("Сначала присоединитесь к семье.")
        return redirect(url_for("choose_family"))

    cur = conn.cursor()

    if request.method == "POST":
        if not can_manage_family(conn):
            conn.close()
            flash("Управлять семьей могут только главы семьи.")
            return redirect(url_for("family_menu"))

        title = request.form.get("title", "").strip()
        target_level_raw = request.form.get("target_level", "").strip()
        assigned_user_raw = request.form.get("assigned_user_id", "").strip()
        if not title or not target_level_raw or not assigned_user_raw:
            conn.close()
            flash("Для достижения нужны участник, название и уровень.")
            return redirect(url_for("family_menu"))

        try:
            target_level = max(1, int(target_level_raw))
            assigned_user_id = int(assigned_user_raw)
        except ValueError:
            conn.close()
            flash("Уровень и участник должны быть корректными.")
            return redirect(url_for("family_menu"))

        cur.execute(
            "SELECT id, login FROM users WHERE id = ? AND family_id = ?",
            (assigned_user_id, current_user["family_id"]),
        )
        assigned_user = cur.fetchone()
        if not assigned_user:
            conn.close()
            flash("Участник для достижения не найден.")
            return redirect(url_for("family_menu"))

        cur.execute(
            """
            INSERT INTO achievements (
                family_id, assigned_user_id, title, target_level, created_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                current_user["family_id"],
                assigned_user_id,
                title,
                target_level,
                current_user["login"],
                now_ts(),
            ),
        )
        conn.commit()
        conn.close()
        flash(f"Личное достижение добавлено для {assigned_user['login']}.")
        return redirect(url_for("family_menu"))

    cur.execute("SELECT * FROM families WHERE id = ?", (current_user["family_id"],))
    family = cur.fetchone()
    members = get_family_members(cur, current_user["family_id"])
    selected_member_id = request.args.get("member_id", str(current_user["id"]))
    try:
        selected_member_id = int(selected_member_id)
    except ValueError:
        selected_member_id = current_user["id"]

    member_ids = {member["id"] for member in members}
    if selected_member_id not in member_ids:
        selected_member_id = current_user["id"]

    selected_member = next(
        (member for member in members if member["id"] == selected_member_id),
        dict(current_user),
    )
    achievements = get_family_achievements(cur, current_user["family_id"], selected_member_id)
    conn.close()
    return render_template(
        "family_menu.html",
        user=current_user,
        family=family,
        members=members,
        achievements=achievements,
        selected_member=selected_member,
    )


@app.route("/promote_head/<int:user_id>", methods=["POST"])
def promote_head(user_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not can_manage_family(conn):
        conn.close()
        flash("Назначать глав могут только действующие главы семьи.")
        return redirect(url_for("family_menu"))

    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM users WHERE id = ? AND family_id = ?",
        (user_id, current_user["family_id"]),
    )
    target = cur.fetchone()
    if not target:
        conn.close()
        flash("Участник не найден.")
        return redirect(url_for("family_menu"))

    cur.execute(
        "INSERT OR IGNORE INTO family_heads (family_id, user_id, granted_at) VALUES (?, ?, ?)",
        (current_user["family_id"], user_id, now_ts()),
    )
    cur.execute("UPDATE users SET role = ? WHERE id = ?", (HEAD_ROLE, user_id))
    conn.commit()
    conn.close()
    flash(f"{target['login']} теперь тоже глава семьи.")
    return redirect(url_for("family_menu"))


@app.route("/demote_head/<int:user_id>", methods=["POST"])
def demote_head(user_id):
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    if not can_manage_family(conn):
        conn.close()
        flash("Изменять роли могут только главы семьи.")
        return redirect(url_for("family_menu"))

    cur = conn.cursor()
    head_count = get_head_count(cur, current_user["family_id"])
    if head_count <= 1:
        conn.close()
        flash("В семье должен остаться хотя бы один глава.")
        return redirect(url_for("family_menu"))

    cur.execute(
        "SELECT * FROM users WHERE id = ? AND family_id = ?",
        (user_id, current_user["family_id"]),
    )
    target = cur.fetchone()
    if not target:
        conn.close()
        flash("Участник не найден.")
        return redirect(url_for("family_menu"))

    cur.execute(
        "DELETE FROM family_heads WHERE family_id = ? AND user_id = ?",
        (current_user["family_id"], user_id),
    )
    cur.execute("UPDATE users SET role = ? WHERE id = ?", (MEMBER_ROLE, user_id))
    conn.commit()
    if user_id == current_user["id"]:
        sync_session(conn)
    conn.close()
    flash(f"{target['login']} больше не глава семьи.")
    return redirect(url_for("family_menu"))


@app.route("/settings", methods=["GET", "POST"])
def settings():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()

    if request.method == "POST":
        color = request.form.get("color") or DEFAULT_COLOR
        leave_family = request.form.get("leave_family") == "on"

        cur.execute("UPDATE users SET color = ? WHERE id = ?", (color, current_user["id"]))

        if leave_family and current_user["family_id"]:
            head_count = get_head_count(cur, current_user["family_id"])
            member_count = get_member_count(cur, current_user["family_id"])
            if current_user["is_head"] and head_count <= 1 and member_count > 1:
                conn.close()
                flash("Сначала назначьте еще одного главу семьи, потом можно выйти.")
                return redirect(url_for("settings"))

            cur.execute(
                "DELETE FROM family_heads WHERE family_id = ? AND user_id = ?",
                (current_user["family_id"], current_user["id"]),
            )
            cur.execute(
                "UPDATE users SET family_id = NULL, role = NULL WHERE id = ?",
                (current_user["id"],),
            )
            flash("Вы вышли из семьи.")
        else:
            flash("Настройки сохранены.")

        conn.commit()
        sync_session(conn)
        conn.close()
        return redirect(url_for("settings"))

    achievements = []
    next_achievement = None
    if current_user["family_id"]:
        achievements = get_family_achievements(cur, current_user["family_id"], current_user["id"])
        for achievement in achievements:
            if not achievement["unlocked"]:
                next_achievement = achievement
                break

    conn.close()
    return render_template(
        "settings.html",
        user=current_user,
        colors=PROFILE_COLORS,
        achievements=achievements,
        next_achievement=next_achievement,
    )


@app.route("/pet")
def pet():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect

    conn = get_db()
    current_user = get_current_user_bundle(conn)
    cur = conn.cursor()
    achievements = []
    if current_user["family_id"]:
        achievements = get_family_achievements(cur, current_user["family_id"], current_user["id"])
    conn.close()

    unlocked = [item for item in achievements if item["unlocked"]]
    pending = [item for item in achievements if not item["unlocked"]]
    return render_template(
        "pet.html",
        user=current_user,
        pet_stage=get_pet_stage(current_user["pet_level"] or 0),
        unlocked_achievements=unlocked,
        pending_achievements=pending,
    )


@app.route("/logout_confirm")
def logout_confirm():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    return render_template("logout_confirm.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из аккаунта.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    if not os.path.exists(DB):
        init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
