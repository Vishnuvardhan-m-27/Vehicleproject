from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)
app.secret_key = 'vehicle_secret_2026'

# ================= MYSQL CONNECTION =================
db = mysql.connector.connect(
    host='localhost',
    user='vishnu',
    password='Vishnu@123',
    database='vehicle_store'
)

# ================= USER LOGIN =================
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email'].strip()
        password = request.form['password']

        cursor = db.cursor(dictionary=True)

        cursor.execute(
            'SELECT * FROM users WHERE email=%s',
            (email,)
        )

        user = cursor.fetchone()
        cursor.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['username'] = user['username']

            return redirect(url_for('home'))

        flash('Invalid email or password')

    return render_template('login.html')


# ================= REGISTER =================
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        hashed_password = generate_password_hash(password)

        cursor = db.cursor()

        try:
            cursor.execute(
                '''
                INSERT INTO users (username, email, password)
                VALUES (%s, %s, %s)
                ''',
                (username, email, hashed_password)
            )

            db.commit()

            flash('Registration successful!')

            return redirect(url_for('login'))

        except:
            flash('Email already exists')

        finally:
            cursor.close()

    return render_template('register.html')


# ================= FORGOT PASSWORD =================
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():

    message = ''

    if request.method == 'POST':

        email = request.form['email']
        new_password = request.form['new_password']

        hashed_password = generate_password_hash(new_password)

        cursor = db.cursor()

        cursor.execute(
            '''
            UPDATE users
            SET password=%s
            WHERE email=%s
            ''',
            (hashed_password, email)
        )

        db.commit()

        if cursor.rowcount > 0:
            message = 'Password updated successfully! Please login.'
        else:
            message = 'Email not found.'

        cursor.close()

    return render_template('forgot_password.html', message=message)


# ================= HOME + AI =================
@app.route('/')
def home():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = db.cursor(dictionary=True)

    # Get products
    cursor.execute('SELECT * FROM products LIMIT 50')
    products = cursor.fetchall()

    cart = session.get('cart', [])
    cart_count = len(cart)

    # AI Recommendations
    recommended_products = []

    if len(cart) > 0:

        last_product_id = cart[-1]

        cursor.execute('''
            SELECT p.*
            FROM recommendations r
            JOIN products p ON r.recommended_id = p.id
            WHERE r.product_id = %s
            LIMIT 4
        ''', (last_product_id,))

        recommended_products = cursor.fetchall()

    cursor.close()

    return render_template(
        'index.html',
        products=products,
        cart_count=cart_count,
        recommended_products=recommended_products
    )


# ================= SEARCH =================
@app.route('/search')
def search():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    query = request.args.get('q', '').strip()

    cursor = db.cursor(dictionary=True)

    if query == '':
        cursor.execute('SELECT * FROM products LIMIT 50')
    else:
        cursor.execute(
            '''
            SELECT * FROM products
            WHERE name LIKE %s
            OR description LIKE %s
            OR category LIKE %s
            LIMIT 50
            ''',
            (
                '%' + query + '%',
                '%' + query + '%',
                '%' + query + '%'
            )
        )

    products = cursor.fetchall()

    cart = session.get('cart', [])
    cart_count = len(cart)

    # AI still works in search page
    recommended_products = []

    if len(cart) > 0:

        last_product_id = cart[-1]

        cursor.execute('''
            SELECT p.*
            FROM recommendations r
            JOIN products p ON r.recommended_id = p.id
            WHERE r.product_id = %s
            LIMIT 4
        ''', (last_product_id,))

        recommended_products = cursor.fetchall()

    cursor.close()

    return render_template(
        'index.html',
        products=products,
        cart_count=cart_count,
        recommended_products=recommended_products
    )


# ================= ADD TO CART =================
@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):

    if 'cart' not in session:
        session['cart'] = []

    session['cart'].append(product_id)
    session.modified = True

    return redirect(url_for('home'))


# ================= REMOVE FROM CART =================
@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):

    cart = session.get('cart', [])

    if product_id in cart:
        cart.remove(product_id)

    session['cart'] = cart
    session.modified = True

    return redirect(url_for('cart'))


# ================= CART PAGE =================
@app.route('/cart')
def cart():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    cart_items = session.get('cart', [])

    if len(cart_items) == 0:

        return render_template(
            'cart.html',
            items=[],
            total=0,
            cart_count=0
        )

    placeholders = ','.join(['%s'] * len(cart_items))

    query = f'SELECT * FROM products WHERE id IN ({placeholders})'

    cursor = db.cursor(dictionary=True)
    cursor.execute(query, cart_items)
    items = cursor.fetchall()
    cursor.close()

    total = sum(float(item['price']) for item in items)

    return render_template(
        'cart.html',
        items=items,
        total=total,
        cart_count=len(cart_items)
    )


# ================= CHECKOUT =================
@app.route('/checkout')
def checkout():

    session['cart'] = []
    session.modified = True

    return render_template('checkout.html')


# ================= USER LOGOUT =================
@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('login'))


# ================= ADMIN LOGIN =================
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        # Simple admin credentials
        if username == 'admin' and password == 'admin123':

            session['admin'] = True

            return redirect(url_for('admin_dashboard'))

        flash('Invalid admin credentials')

    return render_template('admin_login.html')


# ================= ADMIN DASHBOARD =================
@app.route('/admin/dashboard')
def admin_dashboard():

    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        '''
        SELECT * FROM products
        ORDER BY id DESC
        '''
    )

    products = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin_dashboard.html',
        products=products
    )


# ================= ADD PRODUCT =================
@app.route('/admin/add-product', methods=['POST'])
def add_product():

    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    name = request.form['name']
    description = request.form['description']
    category = request.form['category']
    price = request.form['price']
    image_url = request.form['image_url']

    cursor = db.cursor()

    cursor.execute(
        '''
        INSERT INTO products
        (name, description, category, price, image_url)
        VALUES (%s, %s, %s, %s, %s)
        ''',
        (name, description, category, price, image_url)
    )

    db.commit()

    cursor.close()

    flash('Product added successfully!')

    return redirect(url_for('admin_dashboard'))


# ================= DELETE PRODUCT =================
@app.route('/admin/delete/<int:product_id>')
def delete_product(product_id):

    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    cursor = db.cursor()

    cursor.execute(
        'DELETE FROM products WHERE id=%s',
        (product_id,)
    )

    db.commit()

    cursor.close()

    flash('Product deleted successfully!')

    return redirect(url_for('admin_dashboard'))


# ================= ADMIN LOGOUT =================
@app.route('/admin/logout')
def admin_logout():

    session.pop('admin', None)

    return redirect(url_for('admin_login'))


# ================= MAIN =================
if __name__ == '__main__':

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
