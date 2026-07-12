import sqlite3
from datetime import datetime
from typing import Optional, List
import os

class Database:
    def __init__(self, db_path: str = 'data/cards.db'):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def init_db(self):
        """初始化数据库"""
        conn = self.get_connection()
        c = conn.cursor()
        
        # 卡密表
        c.execute('''CREATE TABLE IF NOT EXISTS cards
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      card_key TEXT UNIQUE NOT NULL,
                      price REAL NOT NULL,
                      sold INTEGER DEFAULT 0,
                      sold_to_user_id INTEGER,
                      sold_time TIMESTAMP,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # 订单表
        c.execute('''CREATE TABLE IF NOT EXISTS orders
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      order_id TEXT UNIQUE NOT NULL,
                      user_id INTEGER NOT NULL,
                      username TEXT,
                      amount REAL NOT NULL,
                      card_key TEXT,
                      payment_method TEXT,
                      status TEXT DEFAULT 'pending',
                      transaction_id TEXT,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                      paid_at TIMESTAMP,
                      expired_at TIMESTAMP)''')
        
        # 用户表
        c.execute('''CREATE TABLE IF NOT EXISTS users
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      user_id INTEGER UNIQUE NOT NULL,
                      username TEXT,
                      first_name TEXT,
                      last_name TEXT,
                      total_spent REAL DEFAULT 0,
                      total_purchases INTEGER DEFAULT 0,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                      last_purchase_at TIMESTAMP)''')
        
        # 管理日志表
        c.execute('''CREATE TABLE IF NOT EXISTS admin_logs
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      admin_id INTEGER,
                      action TEXT,
                      details TEXT,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        conn.commit()
        conn.close()
    
    # ==================== 卡密管理 ====================
    def add_card(self, card_key: str, price: float) -> bool:
        """添加卡密"""
        try:
            conn = self.get_connection()
            c = conn.cursor()
            c.execute('INSERT INTO cards (card_key, price) VALUES (?, ?)',
                     (card_key, price))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def get_available_card(self, price: float) -> Optional[str]:
        """获取可用卡密"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('SELECT card_key FROM cards WHERE sold=0 AND price=? LIMIT 1', 
                 (price,))
        result = c.fetchone()
        conn.close()
        return result[0] if result else None
    
    def mark_card_sold(self, card_key: str, user_id: int):
        """标记卡密已售"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('UPDATE cards SET sold=1, sold_to_user_id=?, sold_time=CURRENT_TIMESTAMP WHERE card_key=?',
                 (user_id, card_key))
        conn.commit()
        conn.close()
    
    def get_cards_status(self) -> dict:
        """获取卡密统计"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('SELECT COUNT(*) as total, SUM(sold) as sold FROM cards')
        result = c.fetchone()
        conn.close()
        
        total = result[0] or 0
        sold = result[1] or 0
        return {
            'total': total,
            'sold': sold,
            'available': total - sold
        }
    
    def get_all_unsold_cards(self) -> List[tuple]:
        """获取所有未售卡密"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('SELECT id, card_key, price FROM cards WHERE sold=0 ORDER BY created_at')
        results = c.fetchall()
        conn.close()
        return results
    
    def delete_card(self, card_id: int) -> bool:
        """删除卡密"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('DELETE FROM cards WHERE id=?', (card_id,))
        conn.commit()
        conn.close()
        return True
    
    # ==================== 订单管理 ====================
    def create_order(self, order_id: str, user_id: int, username: str, 
                    amount: float, payment_method: str) -> bool:
        """创建订单"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('''INSERT INTO orders 
                     (order_id, user_id, username, amount, payment_method, status)
                     VALUES (?, ?, ?, ?, ?, 'pending')''',
                 (order_id, user_id, username, amount, payment_method))
        conn.commit()
        conn.close()
        return True
    
    def update_order_status(self, order_id: str, status: str, 
                           card_key: str = None, transaction_id: str = None) -> bool:
        """更新订单状态"""
        conn = self.get_connection()
        c = conn.cursor()
        
        if status == 'paid':
            c.execute('''UPDATE orders 
                        SET status=?, card_key=?, transaction_id=?, paid_at=CURRENT_TIMESTAMP
                        WHERE order_id=?''',
                     (status, card_key, transaction_id, order_id))
        else:
            c.execute('UPDATE orders SET status=? WHERE order_id=?', (status, order_id))
        
        conn.commit()
        conn.close()
        return True
    
    def get_order(self, order_id: str) -> Optional[dict]:
        """获取订单详情"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE order_id=?', (order_id,))
        result = c.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'order_id': result[1],
                'user_id': result[2],
                'username': result[3],
                'amount': result[4],
                'card_key': result[5],
                'payment_method': result[6],
                'status': result[7],
                'transaction_id': result[8],
                'created_at': result[9],
                'paid_at': result[10]
            }
        return None
    
    def get_user_orders(self, user_id: int) -> List[dict]:
        """获取用户订单"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC LIMIT 10',
                 (user_id,))
        results = c.fetchall()
        conn.close()
        
        orders = []
        for result in results:
            orders.append({
                'order_id': result[1],
                'amount': result[4],
                'card_key': result[5],
                'status': result[7],
                'created_at': result[9]
            })
        return orders
    
    # ==================== 用户管理 ====================
    def add_or_update_user(self, user_id: int, username: str, first_name: str, last_name: str):
        """添加或更新用户"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('''INSERT OR REPLACE INTO users 
                     (user_id, username, first_name, last_name)
                     VALUES (?, ?, ?, ?)''',
                 (user_id, username, first_name, last_name))
        conn.commit()
        conn.close()
    
    def update_user_purchase(self, user_id: int, amount: float):
        """更新用户购买记录"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('''UPDATE users 
                    SET total_spent = total_spent + ?,
                        total_purchases = total_purchases + 1,
                        last_purchase_at = CURRENT_TIMESTAMP
                    WHERE user_id=?''',
                 (amount, user_id))
        conn.commit()
        conn.close()
    
    def get_user_stats(self, user_id: int) -> Optional[dict]:
        """获取用户统计"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('SELECT total_spent, total_purchases FROM users WHERE user_id=?',
                 (user_id,))
        result = c.fetchone()
        conn.close()
        
        if result:
            return {
                'total_spent': result[0],
                'total_purchases': result[1]
            }
        return None
    
    # ==================== 统计 ====================
    def get_statistics(self) -> dict:
        """获取统计信息"""
        conn = self.get_connection()
        c = conn.cursor()
        
        # 订单统计
        c.execute('SELECT COUNT(*), SUM(amount) FROM orders WHERE status="paid"')
        orders = c.fetchone()
        
        # 用户统计
        c.execute('SELECT COUNT(*) FROM users')
        users = c.fetchone()
        
        # 卡密统计
        c.execute('SELECT COUNT(*), SUM(sold) FROM cards')
        cards = c.fetchone()
        
        conn.close()
        
        return {
            'total_orders': orders[0] or 0,
            'total_revenue': orders[1] or 0,
            'total_users': users[0] or 0,
            'total_cards': cards[0] or 0,
            'sold_cards': cards[1] or 0
        }
    
    def add_admin_log(self, admin_id: int, action: str, details: str):
        """添加管理日志"""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute('INSERT INTO admin_logs (admin_id, action, details) VALUES (?, ?, ?)',
                 (admin_id, action, details))
        conn.commit()
        conn.close()