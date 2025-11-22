from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime
import os
from dotenv import load_dotenv
import smtplib
from email.message import EmailMessage

app = Flask(__name__)

# ----------- LOAD ENVIRONMENT VARIABLES -----------
load_dotenv()
EMAIL_USER = os.getenv('EMAIL_USER')
EMAIL_PASS = os.getenv('EMAIL_PASS')

# Debug check
print("✅ EMAIL_USER:", EMAIL_USER)
print("✅ EMAIL_PASS length:", len(EMAIL_PASS) if EMAIL_PASS else "Not found")

# ----------- SEND EMAIL FUNCTION -----------
def send_email_receipt(to_email, subject, content):
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = EMAIL_USER
    msg['To'] = to_email
    msg.set_content(content)

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(EMAIL_USER, EMAIL_PASS)
            smtp.send_message(msg)
        print("✅ Email sent to", to_email)
    except Exception as e:
        print("❌ Failed to send email:", e)

# ----------- DATABASE SETUP -----------
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute('DROP TABLE IF EXISTS food')
    c.execute('''
        CREATE TABLE food (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            price INTEGER,
            description TEXT,
            image_url TEXT
        )
    ''')

    c.execute('DROP TABLE IF EXISTS orders')
    c.execute('''
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            train_number TEXT,
            passenger_name TEXT,
            email TEXT,
            phone_number TEXT,
            food_id INTEGER,
            quantity INTEGER,
            order_time TEXT
        )
    ''')

    items = [
        ("Veg Thali", 80, "Rice, roti, dal, pickle", "https://th.bing.com/th/id/OIP.yhZTGdREPuh9q10FYPKDcQHaHN?rs=1&pid=ImgDetMain"),
        ("Chicken Curry Combo", 130, "Chicken curry + rice or roti", "https://th.bing.com/th/id/OIP.tnYtSsDnYQ3Rf4sf_2SB9gHaGB?rs=1&pid=ImgDetMain"),
        ("Idli with Sambar", 50, "2-3 idlies with sambhar & chutney", "https://vaya.in/recipes/wp-content/uploads/2018/02/Idli-and-Sambar-1.jpg"),
        ("Poori Bhaji", 60, "4 puris + aloo sabzi + pickle", "https://cdn.cdnparenting.com/articles/2020/02/26144721/PURI-BHAJI-RECIPE-1024x700.webp"),
        ("Veg Biryani", 90, "Veg biryani with raita", "https://www.yummyfoodrecipes.com/resources/picture/org/Vegetable-Dum-Biryani.jpg"),
        ("Egg Curry with Rice", 100, "Boiled eggs in curry + rice", "https://myfoodstory.com/wp-content/uploads/2015/11/south-indian-style-egg-curry-recipe.1024x1024-3.jpg"),
        ("Snacks Box", 60, "Samosa + sweet + small juice", "https://th.bing.com/th/id/OIP._wIeoZvMfOx7WGepSlqWpQHaHa?rs=1&pid=ImgDetMain")
    ]

    c.executemany("INSERT INTO food (name, price, description, image_url) VALUES (?, ?, ?, ?)", items)
    conn.commit()
    conn.close()

# ----------- ROUTES -----------
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/view_food')
def view_food():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute('SELECT id, name, price, description, image_url FROM food')
    food = cur.fetchall()
    conn.close()
    return render_template('view_food.html', food=food)

@app.route('/assign_order', methods=['GET', 'POST'])
def assign_order():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute('SELECT * FROM food')
    food = cur.fetchall()
    selected_food_id = request.args.get('food_id')

    if request.method == 'POST':
        train = request.form['train_number']
        passenger = request.form['passenger_name']
        phone = request.form['phone_number']
        email = request.form['email']
        food_id = request.form['food_id']
        quantity = int(request.form['quantity'])
        order_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cur.execute('''
            INSERT INTO orders (train_number, passenger_name, email, phone_number, food_id, quantity, order_time)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (train, passenger, email, phone, food_id, quantity, order_time))
        conn.commit()

        cur.execute('SELECT name, price FROM food WHERE id = ?', (food_id,))
        food_data = cur.fetchone()
        conn.close()

        # Compose and send receipt email
        subject = "Train Food Order Receipt"
        total = food_data[1] * quantity
        content = f"""Hello {passenger},

Thank you for your order on Train #{train}.

Order Details:
- Food: {food_data[0]}
- Quantity: {quantity}
- Total: ₹{total}
- Ordered At: {order_time}

We'll deliver your food soon.

Regards,
Train Food Management Team"""

        send_email_receipt(email, subject, content)

        return render_template('receipt.html',
                               food_name=food_data[0],
                               price=food_data[1],
                               quantity=quantity,
                               total=total,
                               passenger=passenger,
                               train=train,
                               phone=phone,
                               email=email,
                               order_time=order_time)

    conn.close()
    return render_template('assign_order.html', food=food, selected_food_id=selected_food_id)

@app.route('/view_orders')
def view_orders():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute('''
        SELECT o.id, o.train_number, o.passenger_name, o.email, o.phone_number, f.name, o.quantity, o.order_time
        FROM orders o
        JOIN food f ON o.food_id = f.id
    ''')
    orders = cur.fetchall()
    conn.close()
    return render_template('view_orders.html', orders=orders)

@app.route('/delete_order/<int:order_id>')
def delete_order(order_id):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute('DELETE FROM orders WHERE id = ?', (order_id,))
    conn.commit()
    conn.close()
    return redirect('/view_orders')

@app.route('/about')
def about():
    return render_template('about.html')

# ----------- RUN APP -----------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)1
