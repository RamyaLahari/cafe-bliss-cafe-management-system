import os
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_connection
from werkzeug.security import check_password_hash
from decimal import Decimal

app = Flask(__name__)
UPLOAD_FOLDER = 'static/images/menu'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.secret_key = "cafe_project_secret_key"

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM admin WHERE username = %s",
            (username,)
        )

        admin = cursor.fetchone()

        cursor.close()
        connection.close()

        if admin and check_password_hash(admin['password'], password):
            session['admin'] = admin['username']
            return redirect(url_for('dashboard'))

        flash("Invalid username or password!")

    return render_template('login.html')



@app.route('/dashboard')
def dashboard():
    if 'admin' not in session:
        return redirect(url_for('login'))

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM menu")
    total_menu = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers")
    total_customers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COALESCE(SUM(total_amount), 0) FROM orders"
    )
    total_revenue = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return render_template(
        'dashboard.html',
        total_menu=total_menu,
        total_customers=total_customers,
        total_orders=total_orders,
        total_revenue=total_revenue
    )



@app.route('/menu')
def menu():
    if 'admin' not in session:
        return redirect(url_for('login'))

    category = request.args.get('category', 'All')

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor(dictionary=True)

    if category == 'All':
        cursor.execute("SELECT * FROM menu ORDER BY item_id DESC")
    else:
        cursor.execute(
            "SELECT * FROM menu WHERE category = %s ORDER BY item_id DESC",
            (category,)
        )

    menu_items = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'menu.html',
        menu_items=menu_items,
        selected_category=category
    )
    

@app.route('/add-item', methods=['GET', 'POST'])
def add_item():
    if 'admin' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        item_name = request.form['item_name']
        category = request.form['category']
        price = request.form['price']
        description = request.form['description']

        image = request.files.get('image')
        image_filename = None

        if image and image.filename:
            filename = secure_filename(image.filename)
            extension = os.path.splitext(filename)[1].lower()

            if extension not in ['.jpg', '.jpeg', '.png', '.webp']:
                return "Only JPG, PNG and WEBP images are allowed."

            image_filename = filename
            image.save(os.path.join(
                app.config['UPLOAD_FOLDER'], image_filename
            ))

        connection = get_connection()

        if connection is None:
            return "Database connection failed", 500

        cursor = connection.cursor()

        query = """
            INSERT INTO menu
            (item_name, category, price, description, image_filename)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(query, (
            item_name, category, price,
            description, image_filename
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for('menu', category=category))

    return render_template('add_item.html')




@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect(url_for('login'))


@app.route('/edit-item/<int:item_id>', methods=['GET', 'POST'])
def edit_item(item_id):
    if 'admin' not in session:
        return redirect(url_for('login'))

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        item_name = request.form['item_name']
        category = request.form['category']
        price = request.form['price']
        description = request.form['description']

        cursor.execute("""
            UPDATE menu
            SET item_name=%s, category=%s, price=%s,
                description=%s
            WHERE item_id=%s
        """, (item_name, category, price, description, item_id))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for('menu'))

    cursor.execute(
        "SELECT * FROM menu WHERE item_id=%s", (item_id,)
    )
    item = cursor.fetchone()

    cursor.close()
    connection.close()

    if not item:
        return "Menu item not found", 404

    return render_template('edit_item.html', item=item)


@app.route('/delete-item/<int:item_id>', methods=['POST'])
def delete_item(item_id):
    if 'admin' not in session:
        return redirect(url_for('login'))

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM menu WHERE item_id=%s", (item_id,)
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for('menu'))


@app.route('/orders')
def orders():
    if 'admin' not in session:
        return redirect(url_for('login'))

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            o.order_id,
            c.customer_name,
            o.order_date,
            o.total_amount,
            o.status
        FROM orders o
        LEFT JOIN customers c
            ON o.customer_id = c.customer_id
        ORDER BY o.order_date DESC
    """

    cursor.execute(query)
    all_orders = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('orders.html', orders=all_orders)


@app.route('/update-order-status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if 'admin' not in session:
        return redirect(url_for('login'))

    new_status = request.form.get('status')

    allowed_statuses = [
        'Pending', 'Preparing', 'Completed', 'Cancelled'
    ]

    if new_status not in allowed_statuses:
        return "Invalid order status", 400

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor()

    cursor.execute(
        "UPDATE orders SET status = %s WHERE order_id = %s",
        (new_status, order_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for('orders'))


@app.route('/customer-menu')
def customer_menu():
    category = request.args.get('category', 'All')

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor(dictionary=True)

    if category == 'All':
        cursor.execute("""
            SELECT * FROM menu
            WHERE availability = TRUE
            ORDER BY category, item_name
        """)
    else:
        cursor.execute("""
            SELECT * FROM menu
            WHERE category = %s AND availability = TRUE
            ORDER BY item_name
        """, (category,))

    menu_items = cursor.fetchall()

    cursor.close()
    connection.close()

    cart = session.get('cart', {})
    cart_count = sum(cart.values())

    return render_template(
        'customer_menu.html',
        menu_items=menu_items,
        selected_category=category,
        cart_count=cart_count
    )


@app.route('/add-to-cart/<int:item_id>', methods=['POST'])
def add_to_cart(item_id):
    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor()

    cursor.execute("""
        SELECT item_id FROM menu
        WHERE item_id = %s AND availability = TRUE
    """, (item_id,))

    item = cursor.fetchone()

    cursor.close()
    connection.close()

    if item is None:
        return "Item is unavailable", 404

    cart = session.get('cart', {})
    item_key = str(item_id)

    cart[item_key] = cart.get(item_key, 0) + 1

    session['cart'] = cart

    return redirect(url_for('customer_menu'))


@app.route('/cart')
def cart():
    cart_items = session.get('cart', {})
    items = []
    grand_total = 0

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor(dictionary=True)

    for item_id, quantity in cart_items.items():

        cursor.execute("""
            SELECT * FROM menu
            WHERE item_id = %s AND availability = TRUE
        """, (int(item_id),))

        item = cursor.fetchone()

        if item:
            item['quantity'] = quantity
            item['subtotal'] = float(item['price']) * quantity

            grand_total += item['subtotal']
            items.append(item)

    cursor.close()
    connection.close()

    return render_template(
        'cart.html',
        items=items,
        grand_total=grand_total
    )


@app.route('/update-cart/<int:item_id>', methods=['POST'])
def update_cart(item_id):
    cart_items = session.get('cart', {})
    item_key = str(item_id)

    action = request.form.get('action')

    if item_key in cart_items:

        if action == 'increase':
            cart_items[item_key] += 1

        elif action == 'decrease':
            cart_items[item_key] -= 1

            if cart_items[item_key] <= 0:
                cart_items.pop(item_key)

        elif action == 'remove':
            cart_items.pop(item_key)

    session['cart'] = cart_items

    return redirect(url_for('cart'))



@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart_items = session.get('cart', {})

    if not cart_items:
        return redirect(url_for('customer_menu'))

    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor(dictionary=True)

    items = []
    grand_total = Decimal('0.00')

    for item_id, quantity in cart_items.items():
        cursor.execute("""
            SELECT item_id, item_name, price, availability
            FROM menu
            WHERE item_id = %s
        """, (int(item_id),))

        item = cursor.fetchone()

        if item is None or not item['availability']:
            cursor.close()
            connection.close()
            return "One or more items in your cart are unavailable. Please update your cart.", 400

        item['quantity'] = int(quantity)
        item['subtotal'] = Decimal(str(item['price'])) * int(quantity)

        grand_total += item['subtotal']
        items.append(item)

    cursor.close()
    connection.close()

    if request.method == 'POST':
        customer_name = request.form.get('customer_name', '').strip()
        phone = request.form.get('phone', '').strip()
        order_type = request.form.get('order_type', '')

        if not customer_name or not phone:
            flash("Please enter your name and phone number.")
            return render_template(
                'checkout.html',
                items=items,
                grand_total=grand_total
            )

        if not phone.isdigit() or not 7 <= len(phone) <= 15:
            flash("Please enter a valid phone number.")
            return render_template(
                'checkout.html',
                items=items,
                grand_total=grand_total
            )

        if order_type not in ['Dine-in', 'Takeaway']:
            flash("Please select a valid order type.")
            return render_template(
                'checkout.html',
                items=items,
                grand_total=grand_total
            )

        connection = get_connection()

        if connection is None:
            return "Database connection failed", 500

        cursor = connection.cursor()

        try:
            # Find an existing customer by phone number
            cursor.execute(
                "SELECT customer_id FROM customers WHERE phone = %s",
                (phone,)
            )

            customer = cursor.fetchone()

            if customer:
                customer_id = customer[0]

                cursor.execute("""
                    UPDATE customers
                    SET customer_name = %s
                    WHERE customer_id = %s
                """, (customer_name, customer_id))

            else:
                cursor.execute("""
                    INSERT INTO customers (customer_name, phone)
                    VALUES (%s, %s)
                """, (customer_name, phone))

                customer_id = cursor.lastrowid

            # Create the main order
            cursor.execute("""
                INSERT INTO orders
                (customer_id, total_amount, status, order_type)
                VALUES (%s, %s, 'Pending', %s)
            """, (customer_id, grand_total, order_type))

            order_id = cursor.lastrowid

            # Save each ordered item
            for item in items:
                cursor.execute("""
                    INSERT INTO order_items
                    (order_id, item_id, quantity, subtotal)
                    VALUES (%s, %s, %s, %s)
                """, (
                    order_id,
                    item['item_id'],
                    item['quantity'],
                    item['subtotal']
                ))

            # Save all changes together
            connection.commit()

            # Clear cart only after successful order placement
            session.pop('cart', None)

            return redirect(
                url_for('order_confirmation', order_id=order_id)
            )

        except Exception as error:
            connection.rollback()
            print("Order placement failed:", error)
            return "Unable to place order. Please try again.", 500

        finally:
            cursor.close()
            connection.close()

    return render_template(
        'checkout.html',
        items=items,
        grand_total=grand_total
    )


@app.route('/order-confirmation/<int:order_id>')
def order_confirmation(order_id):
    connection = get_connection()

    if connection is None:
        return "Database connection failed", 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT o.order_id, o.order_date, o.total_amount,
               o.status, o.order_type, c.customer_name
        FROM orders o
        JOIN customers c
        ON o.customer_id = c.customer_id
        WHERE o.order_id = %s
    """, (order_id,))

    order = cursor.fetchone()

    cursor.close()
    connection.close()

    if not order:
        return "Order not found", 404

    return render_template(
        'order_confirmation.html',
        order=order
    )



if __name__ == '__main__':
    app.run(debug=True, port=5001)
