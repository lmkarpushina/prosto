import sqlite3

DB = 'family_tasks.db'

def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        login TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        family_id INTEGER,
        role TEXT,
        points INTEGER DEFAULT 0,
        pet_level INTEGER DEFAULT 0,
        color TEXT DEFAULT '#8ecae6'
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS families (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner TEXT,
        next_member_index INTEGER DEFAULT 0
    )
    ''')

    cur.execute('''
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
    ''')

    conn.commit()
    conn.close()
    print("База данных создана/обновлена:", DB)

if __name__ == '__main__':
    init_db()
