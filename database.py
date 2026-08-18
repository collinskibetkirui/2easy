import sqlite3
import json
import os
from datetime import datetime

# Use in-memory database for Vercel
def get_db():
    """Get database connection - uses in-memory for Vercel, file for local"""
    # Check if running on Vercel
    if os.environ.get('VERCEL') or os.environ.get('NOW'):
        # Use in-memory database (data won't persist between function calls)
        conn = sqlite3.connect(':memory:')
    else:
        # Use file-based database for local development
        # Get the directory where this file is located
        base_dir = os.path.dirname(os.path.abspath(__file__))
        db_path = os.path.join(base_dir, 'bot_database.db')
        conn = sqlite3.connect(db_path)
    
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            language TEXT DEFAULT 'en',
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            item_data TEXT,
            price INTEGER,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Payments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            item_id TEXT,
            amount INTEGER,
            method TEXT,
            proof TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def create_user(user_id, username, first_name):
    """Create a new user if they don't exist"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, username, first_name)
        VALUES (?, ?, ?)
    ''', (user_id, username, first_name))
    conn.commit()
    conn.close()

def get_user_language(user_id):
    """Get user's language preference"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT language FROM users WHERE id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result['language'] if result else 'en'

def set_user_language(user_id, language):
    """Set user's language preference"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET language = ? WHERE id = ?', (language, user_id))
    conn.commit()
    conn.close()

def get_active_items(category):
    """Get active items in a category"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, item_data, price, status 
        FROM items 
        WHERE category = ? AND status = 'active'
        ORDER BY created_at DESC
    ''', (category,))
    results = cursor.fetchall()
    conn.close()
    return results

def get_active_items_by_country(category, country):
    """Get active items in a category filtered by country"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, item_data, price, status 
        FROM items 
        WHERE category = ? AND status = 'active' AND item_data LIKE ?
        ORDER BY created_at DESC
    ''', (category, f'%"{country}"%'))
    results = cursor.fetchall()
    conn.close()
    return results

def get_item_by_id(item_id):
    """Get item by ID"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, category, item_data, price, status 
        FROM items 
        WHERE id = ?
    ''', (item_id,))
    result = cursor.fetchone()
    conn.close()
    if result:
        return {
            'id': result['id'],
            'category': result['category'],
            'item_data': json.loads(result['item_data']),
            'price': result['price'],
            'status': result['status']
        }
    return None

def mark_item_sold(item_id):
    """Mark an item as sold"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE items SET status = "sold" WHERE id = ?', (item_id,))
    conn.commit()
    conn.close()

def add_payment_record(user_id, item_id, amount, method, proof):
    """Add a payment record"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO payments (user_id, item_id, amount, method, proof, status)
        VALUES (?, ?, ?, ?, ?, 'pending')
    ''', (user_id, item_id, amount, method, proof))
    conn.commit()
    conn.close()

def populate_inventory():
    """Populate the database with demo items if empty"""
    try:
        from config import DEMO_ITEMS
        import json
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if items already exist
        cursor.execute('SELECT COUNT(*) FROM items')
        count = cursor.fetchone()[0]
        
        if count == 0:
            for category, items in DEMO_ITEMS.items():
                for item in items:
                    price = item.pop('price', 0)
                    cursor.execute('''
                        INSERT INTO items (category, item_data, price, status)
                        VALUES (?, ?, ?, 'active')
                    ''', (category, json.dumps(item), price))
            conn.commit()
        
        conn.close()
    except Exception as e:
        # If there's an error, just log it - the bot will still work
        print(f"Populate inventory error: {str(e)}")