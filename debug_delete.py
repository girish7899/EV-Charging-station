from app import app, get_all_users
import sqlite3

conn = sqlite3.connect(app.db_path)
conn.execute('DELETE FROM users')
conn.commit()
conn.close()

client = app.test_client()
client.post('/register', data={
    'full_name': 'Alice Brown',
    'email': 'alice@example.com',
    'mobile': '9988776655',
    'username': 'aliceuser',
    'password': 'Strong1234',
    'confirm_password': 'Strong1234',
    'vehicle_number': 'EV-77-AB-7777',
    'vehicle_type': 'Electric Car',
    'preferred_city': 'Bengaluru',
}, follow_redirects=False)
with client.session_transaction() as session:
    session['role'] = 'admin'
resp = client.post('/admin/users/delete', data={'user_id': 1}, follow_redirects=False)
print(resp.status_code, resp.headers.get('Location'))
print(get_all_users())
