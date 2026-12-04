"""本地账户与 SQLite 备份；兼容旧版账户格式。"""
import hashlib
import hmac
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)


def accounts_db():
    db = sqlite3.connect(DATA / 'accounts.db')
    db.execute('CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt BLOB NOT NULL, password BLOB NOT NULL)')
    return db


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 200000)


def register(name, password):
    if not re.fullmatch(r'[\w\u4e00-\u9fff]{1,20}', name):
        raise ValueError('用户名须为 1～20 位字母、数字、下划线或中文')
    if len(password) < 6:
        raise ValueError('密码至少 6 位')
    salt = os.urandom(16)
    try:
        with closing(accounts_db()) as db, db:
            db.execute('INSERT INTO users VALUES (?, ?, ?)', (name, salt, password_hash(password, salt)))
    except sqlite3.IntegrityError:
        raise ValueError('用户名已存在')


def authenticate(name, password):
    with closing(accounts_db()) as db:
        row = db.execute('SELECT salt,password FROM users WHERE name=?', (name,)).fetchone()
    return bool(row and hmac.compare_digest(row[1], password_hash(password, row[0])))


def user_db(name):
    # 文件名使用哈希，避免用户名影响文件路径。
    folder = DATA / 'users'
    folder.mkdir(exist_ok=True)
    return folder / (hashlib.sha256(name.encode()).hexdigest() + '.db')


def backup_database(connection, path):
    # SQLite 在线备份接口可得到一致性快照。
    with closing(sqlite3.connect(path)) as target:
        connection.backup(target)
