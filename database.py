import sqlite3
import json
from datetime import datetime

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('database.db', check_same_thread=False)
        self.create_tables()
    
    def create_tables(self):
        cursor = self.conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                balance INTEGER DEFAULT 0,
                total_orders INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Orders table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                order_id INTEGER,
                phone_number TEXT,
                country_id INTEGER,
                service TEXT,
                status TEXT DEFAULT 'pending',
                otp_code TEXT,
                price INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expired_at TIMESTAMP
            )
        ''')
        
        # Transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                type TEXT, -- 'topup', 'order', 'refund'
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def add_user(self, user_id, username, full_name):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username, full_name) 
            VALUES (?, ?, ?)
        ''', (user_id, username, full_name))
        self.conn.commit()
    
    def get_user(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        return cursor.fetchone()
    
    def add_order(self, user_id, order_data):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO orders 
            (user_id, order_id, phone_number, country_id, service, price, expired_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            order_data['order_id'],
            order_data['number'],
            order_data['country_id'],
            order_data['service'],
            order_data['price'],
            order_data['expired_at']
        ))
        self.conn.commit()
        return cursor.lastrowid
    
    def update_order_otp(self, order_id, otp_code):
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE orders SET otp_code = ?, status = 'completed' 
            WHERE order_id = ?
        ''', (otp_code, order_id))
        self.conn.commit()
    
    def cancel_order(self, order_id):
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE orders SET status = 'cancelled' 
            WHERE order_id = ?
        ''', (order_id,))
        self.conn.commit()
    
    def get_pending_orders(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM orders 
            WHERE status = 'pending' 
            AND datetime(expired_at) > datetime('now')
        ''')
        return cursor.fetchall()
    
    def get_user_orders(self, user_id, limit=10):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM orders 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (user_id, limit))
        return cursor.fetchall()
    
    def close(self):
        self.conn.close()