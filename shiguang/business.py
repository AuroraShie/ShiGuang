"""与旧版数据库格式兼容的业务规则和数据访问。"""
import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

TASK_COLUMNS = ('title', 'due_date', 'category', 'priority', 'done', 'note')
MONEY_COLUMNS = ('date', 'type', 'category', 'amount', 'note')


def valid_date(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d').strftime('%Y-%m-%d') == value
    except ValueError:
        return False


def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount <= 0 or amount > Decimal(100000000):
            raise ValueError
        if amount.quantize(Decimal('.01')) != amount:
            raise ValueError
        return int(amount * 100)
    except (InvalidOperation, ValueError):
        raise ValueError('金额须大于 0，且最多保留两位小数') from None


def validate_task(values):
    title, due, category, priority, done, note = [str(x).strip() for x in values]
    if not title or not category or not valid_date(due):
        raise ValueError('请填写标题、分类及有效日期（YYYY-MM-DD）')
    if priority not in ('高', '中', '低') or done not in ('0', '1'):
        raise ValueError('优先级须为高、中、低；完成状态须为 0 或 1')
    return title, due, category, priority, int(done), note


def validate_transaction(values):
    day, kind, category, amount, note = [str(x).strip() for x in values]
    if not valid_date(day) or kind not in ('收入', '支出') or not category:
        raise ValueError('请填写有效日期、收支类型和分类')
    return day, kind, category, cents(amount), note


class Repository:
    """只接受显式指定的业务库路径；每个实例代表一个账号会话。"""

    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS tasks (
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, due_date TEXT NOT NULL,
          category TEXT NOT NULL, priority TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0,
          note TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS transactions (
          id INTEGER PRIMARY KEY, date TEXT NOT NULL, type TEXT NOT NULL,
          category TEXT NOT NULL, amount INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '');
        ''')

    def close(self):
        self.db.close()

    @staticmethod
    def columns(table):
        if table == 'tasks':
            return TASK_COLUMNS
        if table == 'transactions':
            return MONEY_COLUMNS
        raise ValueError('不支持的数据类型')

    def add_many(self, table, rows):
        columns = self.columns(table)
        sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})"
        with self.db:
            self.db.executemany(sql, rows)

    def update(self, table, row_id, values):
        columns = self.columns(table)
        sql = f"UPDATE {table} SET {','.join(c + '=?' for c in columns)} WHERE id=?"
        with self.db:
            cursor = self.db.execute(sql, (*values, row_id))
            if cursor.rowcount != 1:
                raise ValueError('记录不存在')

    def delete(self, table, row_id):
        self.columns(table)
        with self.db:
            cursor = self.db.execute(f'DELETE FROM {table} WHERE id=?', (row_id,))
            if cursor.rowcount != 1:
                raise ValueError('记录不存在')

    def list(self, table):
        self.columns(table)
        order = 'done, due_date, id DESC' if table == 'tasks' else 'date DESC, id DESC'
        return self.db.execute(f'SELECT * FROM {table} ORDER BY {order}').fetchall()


class BusinessService:
    def __init__(self, repository):
        self.repository = repository

    def add_many(self, table, rows):
        self.repository.columns(table)
        validator = validate_task if table == 'tasks' else validate_transaction
        validated = [validator(row) for row in rows]
        self.repository.add_many(table, validated)

    def update(self, table, row_id, values):
        self.repository.columns(table)
        validator = validate_task if table == 'tasks' else validate_transaction
        self.repository.update(table, row_id, validator(values))
