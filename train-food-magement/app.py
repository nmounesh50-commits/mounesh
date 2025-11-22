import threading
import webbrowser
from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime

app = Flask(__name__)

# ----------- DATABASE SETUP -----------


def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Drop and recreate food table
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

    # Drop and recreate orders table with new fields
    c.execute('DROP TABLE IF EXISTS orders')
    c.execute('''
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            train_number TEXT,
            passenger_name TEXT,
            seat_number TEXT,
            phone_number TEXT,
            food_id INTEGER,
            quantity INTEGER,
            from_station TEXT,
            to_station TEXT,
            delivery_station TEXT,
            latitude REAL,
            longitude REAL,
            order_time TEXT
        )
    ''')

    # Insert food items
    items = [
        ("Veg Thali", 80, "Rice, roti, dal, pickle",
         "https://th.bing.com/th/id/OIP.yhZTGdREPuh9q10FYPKDcQHaHN?rs=1&pid=ImgDetMain"),
        ("Chicken Curry Combo", 130, "Chicken curry + rice or roti",
         "https://th.bing.com/th/id/OIP.tnYtSsDnYQ3Rf4sf_2SB9gHaGB?rs=1&pid=ImgDetMain"),
        ("Idli with Sambar", 50, "2-3 idlies with sambhar & chutney",
         "https://vaya.in/recipes/wp-content/uploads/2018/02/Idli-and-Sambar-1.jpg"),
        ("Poori Bhaji", 60, "4 puris + aloo sabzi + pickle",
         "https://cdn.cdnparenting.com/articles/2020/02/26144721/PURI-BHAJI-RECIPE-1024x700.webp"),
        ("Veg Biryani", 90, "Veg biryani with raita",
         "https://www.yummyfoodrecipes.com/resources/picture/org/Vegetable-Dum-Biryani.jpg"),
        ("Egg Curry with Rice", 100, "Boiled eggs in curry + rice",
         "https://th.bing.com/th/id/R.c92046e1e940ad83d8f0823411b3b0f4?rik=VCwKvqt%2bNRxS3A&riu=http%3a%2f%2fworkingwomenskitchen.com%2fassets%2fimages%2fegg-curry-with-rice.jpg"),
        ("Snacks Box", 60, "Samosa + sweet + small juice",
         "https://th.bing.com/th/id/OIP._wIeoZvMfOx7WGepSlqWpQHaHa?rs=1&pid=ImgDetMain")
    ]

    c.executemany(
        "INSERT INTO food (name, price, description, image_url) VALUES (?, ?, ?, ?)", items)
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

    if request.method == 'POST':
        train = request.form['train_number']
        passenger = request.form['passenger_name']
        seat_number = request.form['seat_number']
        phone = request.form['phone_number']
        food_id = request.form['food_id']
        quantity = int(request.form['quantity'])
        from_station = request.form['from_station']
        to_station = request.form['to_station']
        delivery_station = request.form['delivery_station']
        latitude = float(request.form['latitude'])
        longitude = float(request.form['longitude'])
        order_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cur.execute('''
            INSERT INTO orders 
            (train_number, passenger_name, seat_number, phone_number, food_id, quantity,
             from_station, to_station, delivery_station, latitude, longitude, order_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (train, passenger, seat_number, phone, food_id, quantity,
              from_station, to_station, delivery_station, latitude, longitude, order_time))
        conn.commit()

        cur.execute('SELECT name, price FROM food WHERE id = ?', (food_id,))
        food_data = cur.fetchone()
        conn.close()

        return render_template('receipt.html',
                               food_name=food_data[0],
                               price=food_data[1],
                               quantity=quantity,
                               total=food_data[1] * quantity,
                               passenger=passenger,
                               train=train,
                               seat_number=seat_number,
                               phone=phone,
                               from_station=from_station,
                               to_station=to_station,
                               delivery_station=delivery_station,
                               latitude=latitude,
                               longitude=longitude,
                               order_time=order_time)

    conn.close()
    return render_template('order_food.html', food=food)


@app.route('/view_orders')
def view_orders():
    search = request.args.get('search', '')

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    query = '''
        SELECT o.id, o.train_number, o.passenger_name, o.seat_number, o.phone_number,
               f.name, o.quantity, o.from_station, o.to_station, o.delivery_station,
               o.latitude, o.longitude
        FROM orders o
        JOIN food f ON o.food_id = f.id
    '''
    params = ()

    if search:
        query += ''' WHERE o.train_number LIKE ? OR o.passenger_name LIKE ?'''
        params = (f'%{search}%', f'%{search}%')

    cur.execute(query, params)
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


def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")


if __name__ == '__main__':
    init_db()
    threading.Timer(1.5, open_browser).start()
    app.run(debug=True)
