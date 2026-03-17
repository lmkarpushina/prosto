import sqlite3

DB = "family_tasks.db"


def column_exists(cur, table_name, column_name):
    cur.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cur.fetchall()]
    return column_name in columns


def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            family_id INTEGER,
            role TEXT,
            points INTEGER DEFAULT 0,
            pet_level INTEGER DEFAULT 0,
            color TEXT DEFAULT '#b7e36d'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT,
            next_member_index INTEGER DEFAULT 0
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER,
            title TEXT,
            points INTEGER DEFAULT 0,
            deadline_text TEXT,
            deadline_ts INTEGER,
            assigned_to TEXT,
            start_ts INTEGER,
            done INTEGER DEFAULT 0,
            urgent INTEGER DEFAULT 0
        )
        """
    )

    if not column_exists(cur, "tasks", "created_by"):
        cur.execute("ALTER TABLE tasks ADD COLUMN created_by TEXT")

    if not column_exists(cur, "tasks", "submitted"):
        cur.execute("ALTER TABLE tasks ADD COLUMN submitted INTEGER DEFAULT 0")

    if not column_exists(cur, "tasks", "submitted_ts"):
        cur.execute("ALTER TABLE tasks ADD COLUMN submitted_ts INTEGER")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS family_heads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            granted_at INTEGER,
            UNIQUE(family_id, user_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER NOT NULL,
            assigned_user_id INTEGER,
            title TEXT NOT NULL,
            description TEXT,
            target_level INTEGER NOT NULL,
            created_by TEXT,
            created_at INTEGER
        )
        """
    )

    if not column_exists(cur, "achievements", "assigned_user_id"):
        cur.execute("ALTER TABLE achievements ADD COLUMN assigned_user_id INTEGER")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            achievement_id INTEGER NOT NULL,
            unlocked_at INTEGER,
            UNIQUE(user_id, achievement_id)
        )
        """
    )

    cur.execute(
        """
        INSERT OR IGNORE INTO family_heads (family_id, user_id, granted_at)
        SELECT family_id, id, strftime('%s', 'now')
        FROM users
        WHERE family_id IS NOT NULL AND role = 'Глава семьи'
        """
    )

    cur.execute(
        """
        INSERT OR IGNORE INTO family_heads (family_id, user_id, granted_at)
        SELECT u.family_id, u.id, strftime('%s', 'now')
        FROM families f
        JOIN users u ON u.login = f.owner
        WHERE u.family_id IS NOT NULL
        """
    )

    conn.commit()
    conn.close()
    print("База данных создана/обновлена:", DB)


if __name__ == "__main__":
    init_db()
