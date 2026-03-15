from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os, time
from datetime import datetime, timedelta

DB = 'family_tasks.db'
app = Flask(__name__)
app.secret_key = 'supersecretkey'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def now_ts():
    return int(time.time())

# simple overdue check: unassign overdue tasks and deduct points
def check_and_handle_overdue():
    conn = get_db()
    cur = conn.cursor()
    now = now_ts()
    cur.execute("SELECT * FROM tasks WHERE assigned_to IS NOT NULL AND done=0 AND deadline_ts IS NOT NULL AND start_ts IS NOT NULL AND deadline_ts < ?", (now,))
    rows = cur.fetchall()
    for r in rows:
        if r['assigned_to']:
            cur.execute("UPDATE users SET points = MAX(0, points - ?) WHERE login = ?", (r['points'], r['assigned_to']))
        cur.execute("UPDATE tasks SET assigned_to=NULL, start_ts=NULL WHERE id=?", (r['id'],))
    conn.commit()
    conn.close()

@app.before_request
def before_request():
    try:
        check_and_handle_overdue()
    except Exception:
        pass

# ----- Routes -----
@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('main'))
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        login = request.form.get('login','').strip()
        password = request.form.get('password','')
        if not login or not password:
            flash('Введите логин и пароль')
            return redirect(url_for('register'))
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (login,password) VALUES (?,?)", (login,password))
            conn.commit()
            user_id = cur.lastrowid
            conn.close()
            session['user'] = login
            session['user_id'] = user_id
            session['family_id'] = None
            session['role'] = None
            flash('Регистрация успешна')
            return redirect(url_for('choose_family'))
        except sqlite3.IntegrityError:
            conn.close()
            flash('Логин уже занят')
            return redirect(url_for('register'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        login = request.form.get('login','').strip()
        password = request.form.get('password','')
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE login=? AND password=?", (login,password))
        u = cur.fetchone()
        conn.close()
        if u:
            session['user'] = u['login']
            session['user_id'] = u['id']
            session['family_id'] = u['family_id']
            session['role'] = u['role']
            flash('Вход выполнен')
            return redirect(url_for('main'))
        else:
            flash('Неверный логин или пароль')
    return render_template('login.html')

@app.route('/choose_family')
def choose_family():
    if 'user' not in session:
        return redirect(url_for('index'))
    return render_template('choose_family.html')

@app.route('/create_family', methods=['GET','POST'])
def create_family():
    if 'user' not in session:
        return redirect(url_for('index'))
    if request.method=='POST':
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO families (owner) VALUES (?)", (session['user'],))
        fid = cur.lastrowid
        cur.execute("UPDATE users SET family_id=?, role='Глава семьи' WHERE id=?", (fid, session['user_id']))
        conn.commit()
        conn.close()
        session['family_id'] = fid
        session['role'] = 'Глава семьи'
        flash(f'Семья создана. ID семьи: {fid}')
        return redirect(url_for('main'))
    return render_template('create_family.html')

@app.route('/join_family', methods=['GET','POST'])
def join_family():
    if 'user' not in session:
        return redirect(url_for('index'))
    if request.method=='POST':
        fid_s = request.form.get('family_id','').strip()
        if not fid_s.isdigit():
            flash('Введите корректный числовой ID')
            return redirect(url_for('join_family'))
        fid = int(fid_s)
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM families WHERE id=?", (fid,))
        f = cur.fetchone()
        if not f:
            conn.close()
            flash('Семья не найдена')
            return redirect(url_for('join_family'))
        cur.execute("UPDATE users SET family_id=?, role='Участник семьи' WHERE id=?", (fid, session['user_id']))
        conn.commit()
        conn.close()
        session['family_id'] = fid
        session['role'] = 'Участник семьи'
        flash('Вы присоединились к семье')
        return redirect(url_for('main'))
    return render_template('join_family.html')

@app.route('/main')
def main():
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    family_id = session.get('family_id')
    tasks = []
    if family_id:
        cur.execute("SELECT * FROM tasks WHERE family_id=? AND assigned_to IS NULL AND done=0", (family_id,))
        tasks = cur.fetchall()
    # user info
    points = 0
    color = '#8ecae6'
    pet_level = 0
    username = session.get('user')
    if session.get('user_id'):
        cur.execute("SELECT points,color,pet_level FROM users WHERE id=?", (session['user_id'],))
        r = cur.fetchone()
        if r:
            points = r['points']
            if r['color']:
                color = r['color']
            pet_level = r['pet_level'] or 0
    conn.close()
    # family name optional
    family_name = f"#{family_id}" if family_id else "—"
    return render_template('main.html', tasks=tasks, points=points, role=session.get('role'),
                           family_id=family_id, color=color, pet_level=pet_level, username=username, family_name=family_name)

@app.route('/add_task', methods=['GET','POST'])
def add_task():
    if 'user' not in session:
        return redirect(url_for('index'))
    if session.get('role') != 'Глава семьи':
        flash('Нет доступа — только глава семьи может добавлять задачи')
        return redirect(url_for('main'))
    if request.method=='POST':
        title = request.form.get('title','').strip()
        pts = int(request.form.get('points') or 0)
        deadline_text = request.form.get('deadline_text','').strip()
        quick = request.form.get('quick_deadline','').strip()
        deadline_ts = None
        if quick:
            now = datetime.now()
            if quick == 'сегодня':
                dt = now.replace(hour=23, minute=59, second=59)
            elif quick == 'завтра':
                dt = (now + timedelta(days=1)).replace(hour=23, minute=59, second=59)
            elif quick == 'час':
                dt = now + timedelta(hours=1)
            elif quick == '2 часа':
                dt = now + timedelta(hours=2)
            else:
                dt = None
            if dt:
                deadline_ts = int(dt.timestamp())
                deadline_text = deadline_text or quick
        urgent = 1 if request.form.get('urgent') == 'on' else 0
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO tasks (family_id,title,points,deadline_text,deadline_ts,urgent) VALUES (?,?,?,?,?,?)",
                    (session['family_id'], title, pts, deadline_text, deadline_ts, urgent))
        tid = cur.lastrowid
        conn.commit()
        conn.close()
        flash('Задача добавлена')
        return redirect(url_for('main'))
    quicks = ['сегодня','завтра','час','2 часа']
    return render_template('add_task.html', quicks=quicks)

@app.route('/task/<int:task_id>')
def task_view(task_id):
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM tasks WHERE id=?", (task_id,))
    t = cur.fetchone()
    conn.close()
    if not t:
        flash('Задача не найдена')
        return redirect(url_for('main'))
    return render_template('task_view.html', task=t)

@app.route('/take_task/<int:task_id>')
def take_task(task_id):
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET assigned_to=?, start_ts=? WHERE id=?", (session['user'], now_ts(), task_id))
    conn.commit()
    conn.close()
    flash('Задача взята в работу')
    return redirect(url_for('my_tasks'))

@app.route('/my_tasks')
def my_tasks():
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM tasks WHERE assigned_to=? AND done=0", (session['user'],))
    my_tasks = cur.fetchall()
    conn.close()
    return render_template('my_tasks.html', tasks=my_tasks)

@app.route('/complete_task/<int:task_id>')
def complete_task(task_id):
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM tasks WHERE id=? AND assigned_to=?", (task_id, session['user']))
    t = cur.fetchone()
    if not t:
        conn.close()
        flash('Задача не найдена или не ваша')
        return redirect(url_for('my_tasks'))
    pts = int(t['points'] or 0)
    cur.execute("UPDATE users SET points = points + ?, pet_level = pet_level + ? WHERE login=?", (pts, max(1, pts//5), session['user']))
    cur.execute("UPDATE tasks SET done=1 WHERE id=?", (task_id,))
    conn.commit()
    conn.close()
    flash(f'Задача завершена +{pts} баллов')
    return redirect(url_for('my_tasks'))

@app.route('/settings', methods=['GET','POST'])
def settings():
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    if request.method=='POST':
        color = request.form.get('color') or '#8ecae6'
        leave = request.form.get('leave') == 'on'
        if leave:
            cur.execute("UPDATE users SET family_id=NULL, role=NULL WHERE login=?", (session['user'],))
            session['family_id'] = None
            session['role'] = None
        cur.execute("UPDATE users SET color=? WHERE login=?", (color, session['user']))
        conn.commit()
        flash('Настройки сохранены')
    cur.execute("SELECT color, points, pet_level FROM users WHERE login=?", (session['user'],))
    user = cur.fetchone()
    conn.close()
    return render_template('settings.html', user=user)

@app.route('/pet')
def pet():
    if 'user' not in session:
        return redirect(url_for('index'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT pet_level, points FROM users WHERE login=?", (session['user'],))
    u = cur.fetchone()
    conn.close()
    return render_template('pet.html', user=u)

@app.route('/family_menu')
def family_menu():
    if 'user' not in session:
        return redirect(url_for('index'))
    # show some basic family info
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM families WHERE id=?", (session.get('family_id'),))
    fam = cur.fetchone()
    conn.close()
    return render_template('family_menu.html', family=fam)

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли')
    return redirect(url_for('index'))

if __name__ == '__main__':
    if not os.path.exists(DB):
        from init_db import init_db
        init_db()
    app.run(debug=True)
