# app.py
from flask import Flask, render_template, request, jsonify
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

# НАСТРОЙКИ БАЗЫ ДАННЫХ 
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '1234',  
    'database': 'TravelAgency',
    'port': 3306
}

def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Ошибка подключения: {e}")
        return None

def test_connection():
    conn = get_db_connection()
    if conn:
        print("✅ Подключение к MySQL успешно!")
        conn.close()
        return True
    else:
        print("❌ Не удалось подключиться к MySQL")
        return False

# ==================== СТРАНИЦЫ ====================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/clients')
def clients():
    return render_template('clients.html')

@app.route('/tours')
def tours():
    return render_template('tours.html')

@app.route('/sales')
def sales():
    return render_template('sales.html')

# ==================== API КЛИЕНТЫ ====================

@app.route('/api/clients', methods=['GET'])
def get_clients():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения к БД'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT ClientID, Name, SurName, MiddleName, PassportNum, DateOfBirth,
               TIMESTAMPDIFF(YEAR, DateOfBirth, CURDATE()) as Age
        FROM Clients
        ORDER BY ClientID DESC
    """)
    clients = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(clients)

@app.route('/api/clients', methods=['POST'])
def add_client():
    data = request.json
    
    required = ['Name', 'SurName', 'PassportNum', 'DateOfBirth']
    for field in required:
        if field not in data:
            return jsonify({'error': f'Отсутствует поле {field}'}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Clients (Name, SurName, MiddleName, PassportNum, DateOfBirth)
            VALUES (%s, %s, %s, %s, %s)
        """, (data['Name'], data['SurName'], data.get('MiddleName'), 
              data['PassportNum'], data['DateOfBirth']))
        conn.commit()
        return jsonify({'message': 'Клиент добавлен', 'id': cursor.lastrowid}), 201
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/clients/<int:client_id>', methods=['DELETE'])
def delete_client(client_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Clients WHERE ClientID = %s", (client_id,))
        conn.commit()
        return jsonify({'message': 'Клиент удален'})
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

# ==================== API ТУРЫ ====================

@app.route('/api/tours', methods=['GET'])
def get_tours():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT t.TourID, c.CountryName, t.TimeFrame, t.Price, c.VisaState
        FROM Tours t
        JOIN Countries c ON t.CountryID = c.CountryID
        ORDER BY t.TourID DESC
    """)
    tours = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(tours)

@app.route('/api/countries', methods=['GET'])
def get_countries():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT CountryID, CountryName FROM Countries ORDER BY CountryName")
    countries = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(countries)

# ==================== API ПРОДАВЦЫ ====================

@app.route('/api/salers', methods=['GET'])
def get_salers():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT SalerID, Name, SurName, MiddleName, Position
        FROM Salers
        WHERE Status = 'Active'
    """)
    salers = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(salers)

# ==================== API ПРОДАЖИ ====================

@app.route('/api/sales', methods=['GET'])
def get_sales():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT 
            s.SaleID,
            CONCAT(cl.SurName, ' ', cl.Name) AS ClientName,
            CONCAT(sa.SurName, ' ', sa.Name) AS SalerName,
            c.CountryName,
            t.TimeFrame,
            t.Price,
            s.DateStart,
            s.DateEnd,
            s.Status
        FROM Sales s
        JOIN Clients cl ON s.ClientID = cl.ClientID
        JOIN Salers sa ON s.SalerID = sa.SalerID
        JOIN Tours t ON s.TourID = t.TourID
        JOIN Countries c ON t.CountryID = c.CountryID
        ORDER BY s.SaleID DESC
    """)
    sales = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(sales)

@app.route('/api/sales', methods=['POST'])
def add_sale():
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Sales (ClientID, SalerID, TourID, DateStart, DateEnd, Status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (data['ClientID'], data['SalerID'], data['TourID'],
              data['DateStart'], data['DateEnd'], data.get('Status', 'Active')))
        conn.commit()
        return jsonify({'message': 'Продажа добавлена', 'id': cursor.lastrowid}), 201
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

# Обновление статуса продажи
@app.route('/api/sales/<int:sale_id>/status', methods=['PUT'])
def update_sale_status(sale_id):
    data = request.json
    new_status = data.get('status')
    
    if new_status not in ['Active', 'Completed', 'Cancelled', 'Pending']:
        return jsonify({'error': 'Недопустимый статус'}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Sales 
            SET Status = %s 
            WHERE SaleID = %s
        """, (new_status, sale_id))
        conn.commit()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'Продажа не найдена'}), 404
            
        return jsonify({'message': 'Статус обновлен'})
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

# Удаление продажи
@app.route('/api/sales/<int:sale_id>', methods=['DELETE'])
def delete_sale(sale_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Sales WHERE SaleID = %s", (sale_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'Продажа не найдена'}), 404
            
        return jsonify({'message': 'Продажа удалена'})
    except Error as e:
        return jsonify({'error': str(e)}), 400
    finally:
        cursor.close()
        conn.close()

# ==================== СТАТИСТИКА ====================

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Ошибка подключения'}), 500
    
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT COUNT(*) as count FROM Clients")
    clients_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM Tours")
    tours_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM Sales")
    sales_count = cursor.fetchone()['count']
    
    cursor.execute("""
        SELECT SUM(t.Price) as total 
        FROM Sales s
        JOIN Tours t ON s.TourID = t.TourID
        WHERE s.Status = 'Completed'
    """)
    total_revenue = cursor.fetchone()['total'] or 0
    
    cursor.close()
    conn.close()
    
    return jsonify({
        'clients': clients_count,
        'tours': tours_count,
        'sales': sales_count,
        'revenue': total_revenue
    })

# ==================== ЗАПУСК ====================

if __name__ == '__main__':
    print("=" * 50)
    print("🏖️  Туристическое агентство - Система управления")
    print("=" * 50)
    
    if test_connection():
        print("\n🚀 Запуск сервера...")
        print("📍 Откройте в браузере: http://127.0.0.1:5000")
        print("📁 Нажмите Ctrl+C для остановки сервера")
        print("=" * 50)
        app.run(debug=True, host='127.0.0.1', port=5000)
    else:
        print("\n❌ Не удалось запустить приложение")