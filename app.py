import os
import sqlite3
from flask import Flask, render_template, redirect, request, g

app = Flask(__name__)
app.secret_key = os.environ.get('APP_SECRET_KEY', 'dev-secret')

DATABASE = os.path.join(os.path.dirname(__file__), 'data.db')
POLAR_PRODUCT_ID = os.environ.get('POLAR_PRODUCT_ID', '')
PLAUSIBLE_DOMAIN = os.environ.get('PLAUSIBLE_DOMAIN', '')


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
        db.execute('''
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                product_name TEXT NOT NULL,
                product_url TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        db.commit()


@app.route('/')
def index():
    return render_template('index.html', plausible_domain=PLAUSIBLE_DOMAIN)


@app.route('/submit', methods=['POST'])
def submit():
    email = request.form.get('email', '').strip()
    product_name = request.form.get('product_name', '').strip()
    product_url = request.form.get('product_url', '').strip()
    if not (email and product_name and product_url):
        return {'success': False, 'error': 'Missing required fields'}, 400
    db = get_db()
    db.execute(
        'INSERT INTO submissions (email, product_name, product_url) VALUES (?, ?, ?)',
        (email, product_name, product_url)
    )
    db.commit()
    return {'success': True}, 200


@app.route('/pay')
def pay():
    if POLAR_PRODUCT_ID:
        return redirect(f'https://buy.polar.sh/{POLAR_PRODUCT_ID}')
    return redirect('/')


@app.route('/success')
def success():
    return render_template('success.html', plausible_domain=PLAUSIBLE_DOMAIN)


@app.route('/cancel')
def cancel():
    return render_template('cancel.html', plausible_domain=PLAUSIBLE_DOMAIN)


@app.route('/health')
def health():
    return {'status': 'ok'}, 200


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
else:
    init_db()
