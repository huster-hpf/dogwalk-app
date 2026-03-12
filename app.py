import sqlite3
import hashlib
import os
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, g

app = Flask(__name__)
app.secret_key = 'dogwalk-secret-key-2026'

DATABASE = '/root/dogwalk-app/dogwalk.db'


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS dogs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                breed TEXT,
                age REAL,
                weight REAL,
                emoji TEXT DEFAULT '🐶',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                dog_id INTEGER NOT NULL,
                daily_count INTEGER DEFAULT 2,
                target_duration INTEGER DEFAULT 30,
                reminder_times TEXT DEFAULT '',
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (dog_id) REFERENCES dogs(id)
            );
            CREATE TABLE IF NOT EXISTS walks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                dog_id INTEGER NOT NULL,
                start_time DATETIME,
                end_time DATETIME,
                duration INTEGER DEFAULT 0,
                pooped INTEGER DEFAULT 0,
                notes TEXT DEFAULT '',
                date TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (dog_id) REFERENCES dogs(id)
            );
        ''')
        # Create demo user
        pw = hashlib.sha256('demo123'.encode()).hexdigest()
        try:
            db.execute("INSERT INTO users (username, password) VALUES ('demo', ?)", (pw,))
            db.commit()
            # Add demo dog
            cur = db.execute("SELECT id FROM users WHERE username='demo'")
            user = cur.fetchone()
            if user:
                db.execute("INSERT INTO dogs (user_id, name, breed, age, weight, emoji) VALUES (?, '小黑', '拉布拉多', 2, 25, '🐕')", (user['id'],))
                db.commit()
        except:
            db.rollback()


def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=? AND password=?", (username, hash_pw(password))).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        error = '用户名或密码错误'
    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            error = '请填写用户名和密码'
        elif len(password) < 6:
            error = '密码至少6位'
        else:
            db = get_db()
            try:
                db.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hash_pw(password)))
                db.commit()
                return redirect(url_for('login'))
            except:
                db.rollback()
                error = '用户名已存在'
    return render_template('register.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    dogs = db.execute("SELECT * FROM dogs WHERE user_id=?", (session['user_id'],)).fetchall()
    today = date.today().isoformat()
    week_start = (date.today() - timedelta(days=date.today().weekday())).isoformat()
    month_start = date.today().replace(day=1).isoformat()

    stats = {}
    for dog in dogs:
        today_walks = db.execute("SELECT COUNT(*) as c, SUM(duration) as d, SUM(pooped) as p FROM walks WHERE dog_id=? AND date=?", (dog['id'], today)).fetchone()
        week_walks = db.execute("SELECT COUNT(*) as c, SUM(duration) as d FROM walks WHERE dog_id=? AND date>=?", (dog['id'], week_start)).fetchone()
        month_walks = db.execute("SELECT COUNT(*) as c, SUM(duration) as d FROM walks WHERE dog_id=? AND date>=?", (dog['id'], month_start)).fetchone()
        plan = db.execute("SELECT * FROM plans WHERE dog_id=?", (dog['id'],)).fetchone()
        stats[dog['id']] = {
            'today_count': today_walks['c'] or 0,
            'today_duration': today_walks['d'] or 0,
            'today_pooped': today_walks['p'] or 0,
            'week_count': week_walks['c'] or 0,
            'week_duration': week_walks['d'] or 0,
            'month_count': month_walks['c'] or 0,
            'month_duration': month_walks['d'] or 0,
            'plan': dict(plan) if plan else {'daily_count': 2, 'target_duration': 30, 'reminder_times': ''},
        }

    recent_walks = db.execute("""
        SELECT w.*, d.name as dog_name, d.emoji as dog_emoji 
        FROM walks w JOIN dogs d ON w.dog_id=d.id 
        WHERE w.user_id=? ORDER BY w.start_time DESC LIMIT 10
    """, (session['user_id'],)).fetchall()

    dogs_list = [dict(d) for d in dogs]
    return render_template('dashboard.html', dogs=dogs, dogs_list=dogs_list, stats=stats, recent_walks=recent_walks, today=today)


# Dog CRUD
@app.route('/dogs')
@login_required
def dogs():
    db = get_db()
    dogs = db.execute("SELECT * FROM dogs WHERE user_id=?", (session['user_id'],)).fetchall()
    return render_template('dogs.html', dogs=dogs)


@app.route('/dogs/add', methods=['GET', 'POST'])
@login_required
def add_dog():
    if request.method == 'POST':
        db = get_db()
        db.execute("INSERT INTO dogs (user_id, name, breed, age, weight, emoji) VALUES (?,?,?,?,?,?)",
                   (session['user_id'], request.form['name'], request.form.get('breed', ''),
                    request.form.get('age') or None, request.form.get('weight') or None,
                    request.form.get('emoji', '🐶')))
        db.commit()
        return redirect(url_for('dogs'))
    return render_template('dog_form.html', dog=None, action='add')


@app.route('/dogs/<int:dog_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_dog(dog_id):
    db = get_db()
    dog = db.execute("SELECT * FROM dogs WHERE id=? AND user_id=?", (dog_id, session['user_id'])).fetchone()
    if not dog:
        return redirect(url_for('dogs'))
    if request.method == 'POST':
        db.execute("UPDATE dogs SET name=?, breed=?, age=?, weight=?, emoji=? WHERE id=?",
                   (request.form['name'], request.form.get('breed', ''),
                    request.form.get('age') or None, request.form.get('weight') or None,
                    request.form.get('emoji', '🐶'), dog_id))
        db.commit()
        return redirect(url_for('dogs'))
    return render_template('dog_form.html', dog=dog, action='edit')


@app.route('/dogs/<int:dog_id>/delete', methods=['POST'])
@login_required
def delete_dog(dog_id):
    db = get_db()
    db.execute("DELETE FROM dogs WHERE id=? AND user_id=?", (dog_id, session['user_id']))
    db.execute("DELETE FROM walks WHERE dog_id=? AND user_id=?", (dog_id, session['user_id']))
    db.execute("DELETE FROM plans WHERE dog_id=? AND user_id=?", (dog_id, session['user_id']))
    db.commit()
    return redirect(url_for('dogs'))


# Walk operations
@app.route('/walk/start', methods=['POST'])
@login_required
def start_walk():
    dog_id = request.form.get('dog_id')
    db = get_db()
    now = datetime.now().isoformat()
    today = date.today().isoformat()
    cur = db.execute("INSERT INTO walks (user_id, dog_id, start_time, date) VALUES (?,?,?,?)",
                     (session['user_id'], dog_id, now, today))
    db.commit()
    return jsonify({'walk_id': cur.lastrowid, 'start_time': now})


@app.route('/walk/end', methods=['POST'])
@login_required
def end_walk():
    data = request.get_json()
    walk_id = data.get('walk_id')
    duration = data.get('duration', 0)
    pooped = 1 if data.get('pooped') else 0
    notes = data.get('notes', '')
    now = datetime.now().isoformat()
    db = get_db()
    db.execute("UPDATE walks SET end_time=?, duration=?, pooped=?, notes=? WHERE id=? AND user_id=?",
               (now, duration, pooped, notes, walk_id, session['user_id']))
    db.commit()
    return jsonify({'ok': True})


# Plan
@app.route('/plan/<int:dog_id>', methods=['GET', 'POST'])
@login_required
def plan(dog_id):
    db = get_db()
    dog = db.execute("SELECT * FROM dogs WHERE id=? AND user_id=?", (dog_id, session['user_id'])).fetchone()
    if not dog:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        daily_count = request.form.get('daily_count', 2)
        target_duration = request.form.get('target_duration', 30)
        reminder_times = request.form.get('reminder_times', '')
        existing = db.execute("SELECT id FROM plans WHERE dog_id=?", (dog_id,)).fetchone()
        if existing:
            db.execute("UPDATE plans SET daily_count=?, target_duration=?, reminder_times=?, updated_at=? WHERE dog_id=?",
                       (daily_count, target_duration, reminder_times, datetime.now().isoformat(), dog_id))
        else:
            db.execute("INSERT INTO plans (user_id, dog_id, daily_count, target_duration, reminder_times) VALUES (?,?,?,?,?)",
                       (session['user_id'], dog_id, daily_count, target_duration, reminder_times))
        db.commit()
        return redirect(url_for('dashboard'))
    plan_data = db.execute("SELECT * FROM plans WHERE dog_id=?", (dog_id,)).fetchone()
    return render_template('plan.html', dog=dog, plan=plan_data)


# History
@app.route('/history')
@login_required
def history():
    db = get_db()
    dogs = db.execute("SELECT * FROM dogs WHERE user_id=?", (session['user_id'],)).fetchall()
    dog_id = request.args.get('dog_id')
    if dog_id:
        walks = db.execute("""
            SELECT w.*, d.name as dog_name, d.emoji as dog_emoji 
            FROM walks w JOIN dogs d ON w.dog_id=d.id 
            WHERE w.user_id=? AND w.dog_id=? AND w.end_time IS NOT NULL
            ORDER BY w.start_time DESC LIMIT 50
        """, (session['user_id'], dog_id)).fetchall()
    else:
        walks = db.execute("""
            SELECT w.*, d.name as dog_name, d.emoji as dog_emoji 
            FROM walks w JOIN dogs d ON w.dog_id=d.id 
            WHERE w.user_id=? AND w.end_time IS NOT NULL
            ORDER BY w.start_time DESC LIMIT 50
        """, (session['user_id'],)).fetchall()
    return render_template('history.html', walks=walks, dogs=dogs, selected_dog=dog_id)


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8999, debug=False)
