import os
import sqlite3
from datetime import datetime, timedelta

from flask import Flask, redirect, render_template, request, session, url_for


def get_all_users():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM users ORDER BY id').fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_charging_stations():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM charging_stations ORDER BY id DESC').fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_chargers():
    conn = get_db_connection()
    station_ids = {row['station_id'] for row in conn.execute('SELECT station_id FROM charging_stations').fetchall()}
    rows = conn.execute('SELECT * FROM chargers ORDER BY id DESC').fetchall()
    conn.close()
    return [dict(row) for row in rows if row['station_id'] in station_ids]


app = Flask(__name__)
app.secret_key = 'ev-charging-admin-secret'
app.db_path = os.path.join(os.path.dirname(__file__), 'evcsms.db')
app.users = {}

DEFAULT_ABOUT_CONTENT = {
    'hero_title': 'Powering the Future of Electric Mobility',
    'hero_text': 'Smart, fast, secure, and sustainable EV charging solutions for a cleaner and connected tomorrow.',
    'about_title': 'Who We Are',
    'about_text': 'The EV Charging Station Management System is a smart platform that helps electric vehicle owners locate nearby charging stations, check real-time charger availability, book charging slots, make secure online payments, and monitor charging sessions. The system also enables administrators to manage stations, chargers, users, bookings, payments, and reports through a centralized dashboard.',
    'mission_title': 'Our Mission',
    'mission_text': 'Provide reliable, smart, and sustainable EV charging solutions while making charging easy and accessible.',
    'vision_title': 'Our Vision',
    'vision_text': 'Create a connected network of intelligent charging stations that supports clean energy and the future of electric transportation.',
}


def get_db_connection():
    conn = sqlite3.connect(app.db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mobile TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            vehicle_number TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            preferred_city TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''
    )
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS user_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''
    )
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS charging_stations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            station_name TEXT NOT NULL,
            station_id TEXT NOT NULL UNIQUE,
            operator_name TEXT NOT NULL,
            contact_number TEXT NOT NULL,
            email_address TEXT NOT NULL,
            station_description TEXT NOT NULL,
            map_location TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''
    )
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS chargers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            station_id TEXT NOT NULL,
            charger_name TEXT NOT NULL,
            charger_type TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (station_id) REFERENCES charging_stations(station_id)
        )
        '''
    )
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS user_station_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            station_id TEXT NOT NULL,
            charger_id INTEGER NOT NULL,
            charger_name TEXT NOT NULL,
            charger_type TEXT NOT NULL,
            booking_status TEXT NOT NULL DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP NOT NULL,
            ended_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (charger_id) REFERENCES chargers(id)
        )
        '''
    )
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS station_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            station_id TEXT NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (station_id) REFERENCES charging_stations(station_id)
        )
        '''
    )
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS about_content (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            hero_title TEXT NOT NULL,
            hero_text TEXT NOT NULL,
            about_title TEXT NOT NULL,
            about_text TEXT NOT NULL,
            mission_title TEXT NOT NULL,
            mission_text TEXT NOT NULL,
            vision_title TEXT NOT NULL,
            vision_text TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''
    )
    existing = conn.execute('SELECT id FROM about_content LIMIT 1').fetchone()
    if existing is None:
        conn.execute(
            '''
            INSERT INTO about_content (
                id, hero_title, hero_text, about_title, about_text, mission_title, mission_text, vision_title, vision_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                1,
                DEFAULT_ABOUT_CONTENT['hero_title'],
                DEFAULT_ABOUT_CONTENT['hero_text'],
                DEFAULT_ABOUT_CONTENT['about_title'],
                DEFAULT_ABOUT_CONTENT['about_text'],
                DEFAULT_ABOUT_CONTENT['mission_title'],
                DEFAULT_ABOUT_CONTENT['mission_text'],
                DEFAULT_ABOUT_CONTENT['vision_title'],
                DEFAULT_ABOUT_CONTENT['vision_text'],
            ),
        )
    conn.commit()
    conn.close()


def get_about_content():
    conn = get_db_connection()
    row = conn.execute('SELECT * FROM about_content ORDER BY id LIMIT 1').fetchone()
    conn.close()
    if row is None:
        return DEFAULT_ABOUT_CONTENT.copy()
    return {
        'hero_title': row['hero_title'],
        'hero_text': row['hero_text'],
        'about_title': row['about_title'],
        'about_text': row['about_text'],
        'mission_title': row['mission_title'],
        'mission_text': row['mission_text'],
        'vision_title': row['vision_title'],
        'vision_text': row['vision_text'],
    }


def save_about_content(payload):
    conn = get_db_connection()
    row = conn.execute('SELECT id FROM about_content LIMIT 1').fetchone()
    if row is None:
        conn.execute(
            '''
            INSERT INTO about_content (
                id, hero_title, hero_text, about_title, about_text, mission_title, mission_text, vision_title, vision_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                1,
                payload.get('hero_title', DEFAULT_ABOUT_CONTENT['hero_title']),
                payload.get('hero_text', DEFAULT_ABOUT_CONTENT['hero_text']),
                payload.get('about_title', DEFAULT_ABOUT_CONTENT['about_title']),
                payload.get('about_text', DEFAULT_ABOUT_CONTENT['about_text']),
                payload.get('mission_title', DEFAULT_ABOUT_CONTENT['mission_title']),
                payload.get('mission_text', DEFAULT_ABOUT_CONTENT['mission_text']),
                payload.get('vision_title', DEFAULT_ABOUT_CONTENT['vision_title']),
                payload.get('vision_text', DEFAULT_ABOUT_CONTENT['vision_text']),
            ),
        )
    else:
        conn.execute(
            '''
            UPDATE about_content
            SET hero_title = ?,
                hero_text = ?,
                about_title = ?,
                about_text = ?,
                mission_title = ?,
                mission_text = ?,
                vision_title = ?,
                vision_text = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            ''',
            (
                payload.get('hero_title', DEFAULT_ABOUT_CONTENT['hero_title']),
                payload.get('hero_text', DEFAULT_ABOUT_CONTENT['hero_text']),
                payload.get('about_title', DEFAULT_ABOUT_CONTENT['about_title']),
                payload.get('about_text', DEFAULT_ABOUT_CONTENT['about_text']),
                payload.get('mission_title', DEFAULT_ABOUT_CONTENT['mission_title']),
                payload.get('mission_text', DEFAULT_ABOUT_CONTENT['mission_text']),
                payload.get('vision_title', DEFAULT_ABOUT_CONTENT['vision_title']),
                payload.get('vision_text', DEFAULT_ABOUT_CONTENT['vision_text']),
            ),
        )
    conn.commit()
    conn.close()


def log_activity(username, action):
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO user_activity (username, action) VALUES (?, ?)',
        (username, action),
    )
    conn.commit()
    conn.close()


init_db()


def load_users_from_db():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM users ORDER BY id').fetchall()
    conn.close()
    users = {row['username']: dict(row) for row in rows}
    app.users = users
    return users


def get_next_charging_station_id():
    conn = get_db_connection()
    count = conn.execute('SELECT COUNT(*) FROM charging_stations').fetchone()[0]
    conn.close()
    return f"CS-{count + 1:04d}"


def get_station_by_station_id(station_id):
    conn = get_db_connection()
    row = conn.execute('SELECT * FROM charging_stations WHERE station_id = ?', (station_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_station_chargers(station_id):
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM chargers WHERE station_id = ? ORDER BY id', (station_id,)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_bookings():
    conn = get_db_connection()
    rows = conn.execute(
        '''
        SELECT b.id AS booking_id,
               b.user_id,
               b.station_id,
               b.charger_id,
               b.charger_name,
               b.charger_type,
               b.booking_status,
               b.created_at,
               b.expires_at,
               b.ended_at,
               u.full_name AS user_full_name,
               u.username AS user_username,
               s.station_name,
               s.operator_name,
               s.contact_number,
               s.email_address,
               s.station_description,
               s.map_location,
               c.status AS charger_status
        FROM user_station_bookings b
        JOIN users u ON u.id = b.user_id
        JOIN charging_stations s ON s.station_id = b.station_id
        JOIN chargers c ON c.id = b.charger_id
        ORDER BY b.id DESC
        '''
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_user_active_bookings(user_id):
    conn = get_db_connection()
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    rows = conn.execute(
        '''
        SELECT b.id AS booking_id,
               b.user_id,
               b.station_id,
               b.charger_id,
               b.charger_name,
               b.charger_type,
               b.booking_status,
               b.created_at,
               b.expires_at,
               s.station_name,
               s.operator_name,
               s.station_id
        FROM user_station_bookings b
        JOIN charging_stations s ON s.station_id = b.station_id
        WHERE b.user_id = ? AND b.booking_status = 'active'
        ORDER BY b.created_at DESC
        ''',
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_user_booking_history(user_id):
    conn = get_db_connection()
    rows = conn.execute(
        '''
        SELECT b.id AS booking_id,
               b.user_id,
               b.station_id,
               b.charger_id,
               b.charger_name,
               b.charger_type,
               b.booking_status,
               b.created_at,
               b.expires_at,
               b.ended_at,
               s.station_name,
               s.operator_name
        FROM user_station_bookings b
        JOIN charging_stations s ON s.station_id = b.station_id
        WHERE b.user_id = ? AND b.booking_status IN ('expired', 'cancelled')
        ORDER BY b.created_at DESC
        ''',
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_station_feedback():
    conn = get_db_connection()
    rows = conn.execute(
        '''
        SELECT f.id,
               f.user_id,
               u.full_name AS user_name,
               u.username,
               f.station_id,
               s.station_name,
               f.rating,
               f.comment,
               f.created_at
        FROM station_feedback f
        JOIN users u ON u.id = f.user_id
        JOIN charging_stations s ON s.station_id = f.station_id
        ORDER BY f.created_at DESC
        '''
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_notifications(username=None, limit=5):
    conn = get_db_connection()
    if username:
        rows = conn.execute(
            'SELECT * FROM user_activity WHERE username = ? ORDER BY id DESC LIMIT ?',
            (username, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT * FROM user_activity ORDER BY id DESC LIMIT ?',
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.context_processor
def inject_notifications():
    username = session.get('username')
    role = session.get('role')
    if role == 'admin':
        notes = get_notifications(limit=5)
    elif username:
        notes = get_notifications(username=username, limit=5)
    else:
        notes = []
    return {'notifications': notes, 'notification_count': len(notes), 'is_admin': role == 'admin'}


def expire_old_bookings():
    from datetime import datetime
    conn = get_db_connection()
    now = datetime.utcnow().isoformat()
    expired_bookings = conn.execute(
        '''
        SELECT b.id, b.charger_id, b.user_id, b.charger_name, b.station_id, s.station_name
        FROM user_station_bookings b
        JOIN charging_stations s ON s.station_id = b.station_id
        WHERE b.booking_status = 'active' AND b.expires_at <= ?
        ''',
        (now,),
    ).fetchall()

    completed_logs = []
    for booking in expired_bookings:
        booking = dict(booking)
        conn.execute(
            'UPDATE user_station_bookings SET booking_status = ?, ended_at = ? WHERE id = ?',
            ('expired', now, booking['id']),
        )
        conn.execute(
            'UPDATE chargers SET status = ? WHERE id = ?',
            ('Available', booking['charger_id']),
        )

        user_row = conn.execute('SELECT username FROM users WHERE id = ?', (booking['user_id'],)).fetchone()
        username = user_row['username'] if user_row else 'Unknown'
        completed_logs.append((username, f"Your charging session for {booking['charger_name']} at {booking['station_name']} has completed."))
        completed_logs.append(('admin', f"{username}'s charging session for {booking['charger_name']} at {booking['station_name']} has completed."))

    conn.commit()
    conn.close()

    for username, message in completed_logs:
        log_activity(username, message)


def get_user_by_username_or_email(value):
    if not value:
        return None

    lookup = value.strip().lower()
    conn = get_db_connection()
    row = conn.execute(
        'SELECT * FROM users WHERE lower(username) = ? OR lower(email) = ?',
        (lookup, lookup),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


@app.route('/')
def index():
    registered = request.args.get('registered', 'false').lower() == 'true'
    message = 'Registration successful! Please log in with your new username and password.' if registered else None
    return render_template('index.html', error=None, success_message=message)


@app.route('/login')
def login_page():
    return render_template('index.html', error=None)


@app.route('/about')
def about_page():
    return render_template(
        'about_us.html',
        about_content=get_about_content(),
        editable=False,
        user_dashboard_link=url_for('user_dashboard') if session.get('role') == 'user' else None,
    )


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        mobile = ''.join(filter(str.isdigit, request.form.get('mobile', '')))
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        vehicle_number = request.form.get('vehicle_number', '').strip().upper()
        vehicle_type = request.form.get('vehicle_type', '').strip()
        preferred_city = request.form.get('preferred_city', '').strip()

        if not all([full_name, email, mobile, username, password, confirm_password, vehicle_number, vehicle_type, preferred_city]):
            return render_template('register.html', error='Please fill in all the registration fields.')

        if password != confirm_password:
            return render_template('register.html', error='Passwords do not match.')

        if get_user_by_username_or_email(username) or get_user_by_username_or_email(email):
            return render_template('register.html', error='A user with that username or email already exists.')

        conn = get_db_connection()
        conn.execute(
            '''
            INSERT INTO users (full_name, email, mobile, username, password, vehicle_number, vehicle_type, preferred_city)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (full_name, email, mobile, username, password, vehicle_number, vehicle_type, preferred_city),
        )
        conn.commit()
        conn.close()
        log_activity(username, 'registered')
        load_users_from_db()
        session.pop('role', None)
        session.pop('username', None)
        session.pop('user_id', None)
        return redirect(url_for('index', registered='true'))

    return render_template('register.html', error=None)


@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    login_type = request.form.get('login_type', 'user').strip().lower()

    if login_type == 'admin' and username == 'admin' and password == 'admin123':
        session['role'] = 'admin'
        session['username'] = 'admin'
        log_activity('admin', 'Admin logged in.')
        return redirect(url_for('admin_dashboard'))

    if login_type == 'user':
        user = get_user_by_username_or_email(username)
        if user and user.get('password') == password:
            session['role'] = 'user'
            session['username'] = user['username']
            session['user_id'] = user['id']
            log_activity(user['username'], 'You logged in.')
            log_activity('admin', f"{user['username']} logged in.")
            return redirect(url_for('user_dashboard'))

    if login_type == 'admin':
        error = 'Invalid credentials. Use admin / admin123 for admin access.'
    else:
        error = 'Invalid credentials. Use a registered username/email and password.'

    return render_template('index.html', error=error)


@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        active_page='about',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/admin/about', methods=['GET', 'POST'])
def admin_about_page():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    edit_mode = request.args.get('edit_mode', 'true').lower() == 'true'

    if request.method == 'POST':
        save_about_content({
            'hero_title': request.form.get('hero_title', DEFAULT_ABOUT_CONTENT['hero_title']).strip(),
            'hero_text': request.form.get('hero_text', DEFAULT_ABOUT_CONTENT['hero_text']).strip(),
            'about_title': request.form.get('about_title', DEFAULT_ABOUT_CONTENT['about_title']).strip(),
            'about_text': request.form.get('about_text', DEFAULT_ABOUT_CONTENT['about_text']).strip(),
            'mission_title': request.form.get('mission_title', DEFAULT_ABOUT_CONTENT['mission_title']).strip(),
            'mission_text': request.form.get('mission_text', DEFAULT_ABOUT_CONTENT['mission_text']).strip(),
            'vision_title': request.form.get('vision_title', DEFAULT_ABOUT_CONTENT['vision_title']).strip(),
            'vision_text': request.form.get('vision_text', DEFAULT_ABOUT_CONTENT['vision_text']).strip(),
        })
        return redirect(url_for('admin_about_page', edit_mode='true'))

    return render_template(
        'about_us.html',
        about_content=get_about_content(),
        editable=edit_mode,
    )


@app.route('/admin/feedback')
def admin_feedback():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        feedback_records=get_station_feedback(),
        active_page='feedback',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/admin/map')
def admin_map():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        active_page='map',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/admin/charging-stations', methods=['GET', 'POST'])
def admin_charging_stations():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    active_tab = request.args.get('tab', 'add').lower()
    if active_tab not in {'add', 'view'}:
        active_tab = 'add'

    charging_stations = get_charging_stations()
    generated_station_id = get_next_charging_station_id()

    if request.method == 'POST':
        station_name = request.form.get('station_name', '').strip()
        operator_name = request.form.get('operator_name', '').strip()
        contact_number = request.form.get('contact_number', '').strip()
        email_address = request.form.get('email_address', '').strip()
        station_description = request.form.get('station_description', '').strip()
        map_location = request.form.get('map_location', '').strip()

        if not all([station_name, operator_name, contact_number, email_address, station_description]):
            return render_template(
                'admin.html',
                users=get_all_users(),
                charging_stations=charging_stations,
                active_page='stations',
                active_tab='add',
                generated_station_id=generated_station_id,
                form_error='Please fill in all charging station fields.',
            )

        conn = get_db_connection()
        station_id = get_next_charging_station_id()
        conn.execute(
            '''
            INSERT INTO charging_stations (station_name, station_id, operator_name, contact_number, email_address, station_description, map_location)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''',
            (station_name, station_id, operator_name, contact_number, email_address, station_description, map_location or None),
        )
        conn.commit()
        conn.close()
        return redirect(url_for('admin_charging_stations', tab='view'))

    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=charging_stations,
        active_page='stations',
        active_tab=active_tab,
        generated_station_id=generated_station_id,
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/admin/users')
def admin_users():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        active_page='users',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/admin/users/edit', methods=['POST'])
def edit_user():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    user_id = request.form.get('user_id', '').strip()
    full_name = request.form.get('full_name', '').strip()
    password = request.form.get('password', '').strip()
    mobile = ''.join(filter(str.isdigit, request.form.get('mobile', '')))
    vehicle_number = request.form.get('vehicle_number', '').strip().upper()
    vehicle_type = request.form.get('vehicle_type', '').strip()
    preferred_city = request.form.get('preferred_city', '').strip()

    if not all([user_id, full_name, password, mobile, vehicle_number, vehicle_type, preferred_city]):
        return redirect(url_for('admin_users'))

    conn = get_db_connection()
    conn.execute(
        '''UPDATE users SET full_name = ?, password = ?, mobile = ?, vehicle_number = ?, vehicle_type = ?, preferred_city = ? WHERE id = ?''',
        (full_name, password, mobile, vehicle_number, vehicle_type, preferred_city, user_id),
    )
    conn.commit()
    conn.close()
    load_users_from_db()
    log_activity('admin', 'admin_updated_user_password')
    return redirect(url_for('admin_users'))


@app.route('/admin/users/add', methods=['POST'])
def add_user():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    mobile = ''.join(filter(str.isdigit, request.form.get('mobile', '')))
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    confirm_password = request.form.get('confirm_password', '').strip()
    vehicle_number = request.form.get('vehicle_number', '').strip().upper()
    vehicle_type = request.form.get('vehicle_type', '').strip()
    preferred_city = request.form.get('preferred_city', '').strip()

    if not all([full_name, email, mobile, username, password, confirm_password, vehicle_number, vehicle_type, preferred_city]):
        return redirect(url_for('admin_users'))

    if password != confirm_password:
        return redirect(url_for('admin_users'))

    if get_user_by_username_or_email(username) or get_user_by_username_or_email(email):
        return redirect(url_for('admin_users'))

    conn = get_db_connection()
    conn.execute(
        '''
        INSERT INTO users (full_name, email, mobile, username, password, vehicle_number, vehicle_type, preferred_city)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (full_name, email, mobile, username, password, vehicle_number, vehicle_type, preferred_city),
    )
    conn.commit()
    conn.close()
    load_users_from_db()
    log_activity(username, 'admin_added_user')
    return redirect(url_for('admin_users'))


@app.route('/admin/chargers', methods=['GET', 'POST'])
def admin_chargers():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    station_ids = [station['station_id'] for station in get_charging_stations()]
    chargers = get_chargers()
    edit_charger_id = request.args.get('edit_id', '').strip()

    if request.method == 'POST':
        station_id = request.form.get('station_id', '').strip()
        charger_name = request.form.get('charger_name', '').strip()
        charger_type = request.form.get('charger_type', '').strip()
        status = request.form.get('status', '').strip()

        if not all([station_id, charger_name, charger_type, status]):
            return render_template(
                'admin.html',
                users=get_all_users(),
                charging_stations=get_charging_stations(),
                chargers=chargers,
                active_page='chargers',
                active_tab='add',
                generated_station_id=get_next_charging_station_id(),
                form_error='Please fill in all charger fields.',
                station_ids=station_ids,
                edit_charger_id=edit_charger_id,
            )

        if station_id not in station_ids:
            return render_template(
                'admin.html',
                users=get_all_users(),
                charging_stations=get_charging_stations(),
                chargers=chargers,
                active_page='chargers',
                active_tab='add',
                generated_station_id=get_next_charging_station_id(),
                form_error='Please select a valid registered charging station ID.',
                station_ids=station_ids,
                edit_charger_id=edit_charger_id,
            )

        conn = get_db_connection()
        conn.execute(
            '''
            INSERT INTO chargers (station_id, charger_name, charger_type, status)
            VALUES (?, ?, ?, ?)
            ''',
            (station_id, charger_name, charger_type, status),
        )
        conn.commit()
        conn.close()
        return redirect(url_for('admin_chargers'))

    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        chargers=chargers,
        active_page='chargers',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        station_ids=station_ids,
        edit_charger_id=edit_charger_id,
        edit_mode=edit_mode,
    )


@app.route('/admin/chargers/<int:charger_id>/update', methods=['POST'])
def update_charger(charger_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    station_id = request.form.get('station_id', '').strip()
    charger_name = request.form.get('charger_name', '').strip()
    charger_type = request.form.get('charger_type', '').strip()
    status = request.form.get('status', '').strip()

    if not all([station_id, charger_name, charger_type, status]):
        return redirect(url_for('admin_chargers', edit_id=charger_id))

    conn = get_db_connection()
    conn.execute(
        '''
        UPDATE chargers
        SET station_id = ?, charger_name = ?, charger_type = ?, status = ?
        WHERE id = ?
        ''',
        (station_id, charger_name, charger_type, status, charger_id),
    )
    conn.commit()
    conn.close()
    return redirect(url_for('admin_chargers'))


@app.route('/admin/chargers/<int:charger_id>/delete', methods=['POST'])
def delete_charger(charger_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    conn = get_db_connection()
    conn.execute('DELETE FROM chargers WHERE id = ?', (charger_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_chargers'))


@app.route('/admin/charging-stations/<int:station_id>/delete', methods=['POST'])
def delete_charging_station(station_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    conn = get_db_connection()
    conn.execute('DELETE FROM charging_stations WHERE id = ?', (station_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_charging_stations', tab='view'))


@app.route('/admin/charging-stations/<int:station_id>/update', methods=['POST'])
def update_charging_station(station_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    station_name = request.form.get('station_name', '').strip()
    operator_name = request.form.get('operator_name', '').strip()
    contact_number = request.form.get('contact_number', '').strip()
    email_address = request.form.get('email_address', '').strip()
    station_description = request.form.get('station_description', '').strip()
    map_location = request.form.get('map_location', '').strip()

    if not all([station_name, operator_name, contact_number, email_address, station_description]):
        return redirect(url_for('admin_charging_stations', tab='view', edit_id=station_id))

    conn = get_db_connection()
    conn.execute(
        '''
        UPDATE charging_stations
        SET station_name = ?, operator_name = ?, contact_number = ?, email_address = ?, station_description = ?, map_location = ?
        WHERE id = ?
        ''',
        (station_name, operator_name, contact_number, email_address, station_description, map_location or None, station_id),
    )
    conn.commit()
    conn.close()
    return redirect(url_for('admin_charging_stations', tab='view'))


@app.route('/admin/users/delete', methods=['POST'])
def delete_user():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    user_id = request.form.get('user_id')
    if user_id is None:
        return redirect(url_for('admin_users'))

    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    load_users_from_db()
    return redirect(url_for('admin_users'))


@app.route('/user')
def user_dashboard():
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    user = None
    current_username = session.get('username')
    if current_username:
        user = get_user_by_username_or_email(current_username)

    if not user:
        user = {
            'full_name': current_username or 'User',
            'username': current_username or 'user',
            'email': '',
            'mobile': '',
            'vehicle_number': '',
            'vehicle_type': '',
            'preferred_city': '',
        }

    return render_template('user_dashboard.html', user=user)


@app.route('/user/charging-stations')
def user_charging_stations():
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    current_username = session.get('username')
    user = get_user_by_username_or_email(current_username) if current_username else None

    if not user:
        user = {
            'full_name': current_username or 'User',
            'username': current_username or 'user',
            'email': '',
            'mobile': '',
            'vehicle_number': '',
            'vehicle_type': '',
            'preferred_city': '',
        }

    stations = get_charging_stations()
    return render_template('user_charging_stations.html', user=user, charging_stations=stations)


@app.route('/user/feedback', methods=['GET', 'POST'])
def user_feedback():
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    user_id = session.get('user_id')
    current_username = session.get('username')
    user = get_user_by_username_or_email(current_username) if current_username else None

    if not user:
        user = {
            'full_name': current_username or 'User',
            'username': current_username or 'user',
            'email': '',
            'mobile': '',
            'vehicle_number': '',
            'vehicle_type': '',
            'preferred_city': '',
        }

    if request.method == 'POST':
        station_id = request.form.get('station_id', '').strip()
        rating = request.form.get('rating', '').strip()
        comment = request.form.get('comment', '').strip()

        if station_id and rating and comment and user_id:
            station = get_station_by_station_id(station_id)
            if station:
                conn = get_db_connection()
                conn.execute(
                    'INSERT INTO station_feedback (user_id, station_id, rating, comment) VALUES (?, ?, ?, ?)',
                    (user_id, station_id, int(rating), comment),
                )
                conn.commit()
                conn.close()
                log_activity(current_username or 'user', f"Submitted feedback for {station['station_name']}.")

        return redirect(url_for('user_feedback'))

    stations = get_charging_stations()
    return render_template('user_feedback.html', user=user, charging_stations=stations)


@app.route('/user/nearby-stations')
def user_nearby_stations():
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    current_username = session.get('username')
    user = get_user_by_username_or_email(current_username) if current_username else None

    if not user:
        user = {
            'full_name': current_username or 'User',
            'username': current_username or 'user',
            'email': '',
            'mobile': '',
            'vehicle_number': '',
            'vehicle_type': '',
            'preferred_city': '',
        }

    stations = get_charging_stations()
    return render_template('user_nearby_stations.html', user=user, charging_stations=stations)


@app.route('/user/charging-stations/<station_id>/book', methods=['GET', 'POST'])
def user_station_book(station_id):
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    user_id = session.get('user_id')
    user = None
    if session.get('username'):
        user = get_user_by_username_or_email(session.get('username'))

    if not user or not user_id:
        return redirect(url_for('index'))

    station = get_station_by_station_id(station_id)
    if not station:
        return redirect(url_for('user_charging_stations'))

    if request.method == 'POST':
        charger_id = request.form.get('charger_id')
        if not charger_id:
            return redirect(url_for('user_station_book', station_id=station_id))

        charger = None
        conn = get_db_connection()
        charger_row = conn.execute('SELECT * FROM chargers WHERE id = ? AND station_id = ?', (charger_id, station_id)).fetchone()
        if charger_row:
            charger = dict(charger_row)
        conn.close()

        if not charger:
            return redirect(url_for('user_station_book', station_id=station_id))

        if charger.get('status', '').strip().lower() not in {'available', 'free'}:
            return redirect(url_for('user_station_book', station_id=station_id))

        expires_at = (datetime.utcnow() + timedelta(hours=2)).replace(microsecond=0).isoformat()

        booking_conn = get_db_connection()
        booking_conn.execute(
            '''
            INSERT INTO user_station_bookings (user_id, station_id, charger_id, charger_name, charger_type, booking_status, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                user_id,
                station_id,
                charger['id'],
                charger['charger_name'],
                charger['charger_type'],
                'active',
                expires_at,
            ),
        )
        booking_conn.commit()
        booking_conn.close()

        charger_update = get_db_connection()
        charger_update.execute(
            'UPDATE chargers SET status = ? WHERE id = ? AND station_id = ?',
            ('Occupied', charger['id'], station_id),
        )
        charger_update.commit()
        charger_update.close()

        log_activity(user['username'], f"You have booked {charger['charger_name']} at {station['station_name']}.")
        log_activity('admin', f"{user['username']} booked {charger['charger_name']} at {station['station_name']}.")
        session['booking_success'] = True
        session['booking_message'] = f"{station['station_name']} - {charger['charger_name']} booked successfully."
        return redirect(url_for('user_bookings'))

    chargers = get_station_chargers(station_id)
    return render_template(
        'user_booking_chargers.html',
        user=user,
        station=station,
        chargers=chargers,
    )


@app.route('/user/bookings')
def user_bookings():
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    current_username = session.get('username')
    user = get_user_by_username_or_email(current_username) if current_username else None

    if not user:
        user = {
            'full_name': current_username or 'User',
            'username': current_username or 'user',
            'email': '',
            'mobile': '',
            'vehicle_number': '',
            'vehicle_type': '',
            'preferred_city': '',
        }

    expire_old_bookings()
    bookings = get_user_active_bookings(user_id)
    booking_success = session.pop('booking_success', False)
    booking_message = session.pop('booking_message', '')

    return render_template(
        'user_bookings.html',
        user=user,
        bookings=bookings,
        booking_success=booking_success,
        booking_message=booking_message,
    )


@app.route('/user/bookings/<int:booking_id>/cancel', methods=['POST'])
def cancel_user_booking(booking_id):
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    conn = get_db_connection()
    booking = conn.execute(
        'SELECT * FROM user_station_bookings WHERE id = ? AND user_id = ? AND booking_status = ?',
        (booking_id, user_id, 'active'),
    ).fetchone()

    if not booking:
        conn.close()
        return redirect(url_for('user_bookings'))

    booking_dict = dict(booking)
    now = datetime.utcnow().isoformat()

    conn.execute(
        'UPDATE user_station_bookings SET booking_status = ?, ended_at = ? WHERE id = ?',
        ('cancelled', now, booking_id),
    )
    conn.execute(
        'UPDATE chargers SET status = ? WHERE id = ?',
        ('Available', booking_dict['charger_id']),
    )
    conn.commit()
    conn.close()

    station = get_station_by_station_id(booking_dict['station_id'])
    station_name = station['station_name'] if station else booking_dict['station_id']
    log_activity(session.get('username'), f"Your booking for {booking_dict['charger_name']} at {station_name} was cancelled.")
    log_activity('admin', f"{session.get('username')} cancelled booking for {booking_dict['charger_name']} at {station_name}.")

    return redirect(url_for('user_bookings'))


@app.route('/user/booking-history')
def user_booking_history():
    if session.get('role') != 'user':
        return redirect(url_for('index'))

    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    current_username = session.get('username')
    user = get_user_by_username_or_email(current_username) if current_username else None

    if not user:
        user = {
            'full_name': current_username or 'User',
            'username': current_username or 'user',
            'email': '',
            'mobile': '',
            'vehicle_number': '',
            'vehicle_type': '',
            'preferred_city': '',
        }

    expire_old_bookings()
    history = get_user_booking_history(user_id)

    return render_template('user_booking_history.html', user=user, history=history)


@app.route('/admin/booking-history')
def admin_booking_history():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    expire_old_bookings()
    bookings = get_all_bookings()
    expired_and_cancelled = [b for b in bookings if b['booking_status'] in ('expired', 'cancelled')]

    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        bookings=expired_and_cancelled,
        active_page='booking_history',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/admin/bookings')
def admin_bookings():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    edit_mode = request.args.get('edit_mode', 'false').lower() == 'true'
    expire_old_bookings()
    all_bookings = get_all_bookings()
    active_bookings = [b for b in all_bookings if b['booking_status'] == 'active']

    return render_template(
        'admin.html',
        users=get_all_users(),
        charging_stations=get_charging_stations(),
        bookings=active_bookings,
        active_page='bookings',
        active_tab='add',
        generated_station_id=get_next_charging_station_id(),
        form_error=None,
        edit_mode=edit_mode,
    )


@app.route('/logout')
def logout():
    username = session.get('username')
    role = session.get('role')
    if username:
        if role == 'admin':
            log_activity('admin', 'Admin logged out.')
        else:
            log_activity(username, 'You logged out.')
            log_activity('admin', f"{username} logged out.")

    session.pop('role', None)
    session.pop('username', None)
    session.pop('user_id', None)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
