import sqlite3
import os

def create_database():
    # Eğer veritabanı varsa sil
    if os.path.exists('mail_sender.db'):
        os.remove('mail_sender.db')
    
    conn = sqlite3.connect('mail_sender.db')
    c = conn.cursor()
    
    # SMTP/IMAP Ayarları tablosu
    c.execute('''CREATE TABLE smtp_settings
                (id INTEGER PRIMARY KEY,
                 name TEXT UNIQUE,
                 smtp_server TEXT NOT NULL,
                 smtp_port INTEGER NOT NULL,
                 imap_server TEXT NOT NULL,
                 imap_port INTEGER NOT NULL,
                 email TEXT NOT NULL,
                 password TEXT NOT NULL,
                 sender_name TEXT,
                 batch_size INTEGER DEFAULT 100,
                 delay_seconds INTEGER DEFAULT 60)''')
    
    # Mail şablonları tablosu
    c.execute('''CREATE TABLE templates
                (id INTEGER PRIMARY KEY,
                 name TEXT NOT NULL,
                 subject TEXT NOT NULL,
                 content TEXT NOT NULL,
                 is_html BOOLEAN DEFAULT 0)''')
    
    # Mail grupları tablosu
    c.execute('''CREATE TABLE mail_groups
                (id INTEGER PRIMARY KEY,
                 name TEXT NOT NULL,
                 description TEXT)''')
    
    # Grup üyeleri tablosu
    c.execute('''CREATE TABLE group_members
                (id INTEGER PRIMARY KEY,
                 group_id INTEGER,
                 email TEXT NOT NULL,
                 name TEXT,
                 custom_field1 TEXT,
                 custom_field2 TEXT,
                 custom_field3 TEXT,
                 is_active BOOLEAN DEFAULT 1,
                 FOREIGN KEY (group_id) REFERENCES mail_groups (id))''')
    
    # Mail gönderim logları tablosu
    c.execute('''CREATE TABLE mail_logs
                (id INTEGER PRIMARY KEY,
                 smtp_profile TEXT NOT NULL,
                 group_name TEXT NOT NULL,
                 template_name TEXT NOT NULL,
                 recipient_count INTEGER NOT NULL,
                 success_count INTEGER NOT NULL,
                 failed_count INTEGER DEFAULT 0,
                 send_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                 status TEXT,
                 error_message TEXT)''')
    
    conn.commit()
    conn.close() 