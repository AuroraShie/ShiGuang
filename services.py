"""账号、Excel 和备份功能，供主界面调用。"""
import hashlib
import hmac
import os
import re
import sqlite3
import zipfile
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import datetime, timedelta
from xml.sax.saxutils import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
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
        with closing(accounts_db()) as db:
            with db:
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


def read_excel(path, columns):
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as book:
        names = book.namelist()
        sheets = sorted(n for n in names if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n))
        if not sheets: raise ValueError('工作簿中没有工作表')
        strings = []
        if 'xl/sharedStrings.xml' in names:
            root = ET.fromstring(book.read('xl/sharedStrings.xml'))
            strings = [''.join(t.text or '' for t in si.findall('.//m:t', ns)) for si in root.findall('m:si', ns)]
        root = ET.fromstring(book.read(sheets[0]))
        rows = []
        for row in root.findall('.//m:sheetData/m:row', ns):
            values = {}
            for cell in row.findall('m:c', ns):
                ref = re.match(r'([A-Z]+)', cell.get('r', ''))
                if not ref: continue
                index = 0
                for char in ref.group(1): index = index * 26 + ord(char) - 64
                typ = cell.get('t', '')
                v = cell.find('m:v', ns)
                value = v.text if v is not None and v.text is not None else ''
                if typ == 's': value = strings[int(value)]
                if typ == 'inlineStr': value = ''.join(t.text or '' for t in cell.findall('.//m:t', ns))
                values[index-1] = value
            if values: rows.append(values)
        if not rows: raise ValueError('Excel 文件为空')
        header = rows[0]
        indexes = []
        for column in columns:
            found = [i for i, value in header.items() if value == column]
            if not found: raise ValueError('Excel 表头不完整，应包含：' + ', '.join(columns))
            indexes.append(found[0])
        result = []
        for row in rows[1:]:
            values = [row.get(i, '') for i in indexes]
            if not any(values): continue
            # Excel 以数字存储日期；模板使用文本格式，但也兼容常见的 1900 日期系统。
            date_index = columns.index('due_date') if 'due_date' in columns else columns.index('date')
            value = values[date_index]
            if re.fullmatch(r'\d+(\.0+)?', value or '') and 1 <= float(value) <= 2958465:
                values[date_index] = (datetime(1899, 12, 30) + timedelta(days=float(value))).strftime('%Y-%m-%d')
            result.append(values)
        return result


def write_excel(path, columns, rows):
    all_rows = [columns] + list(rows)
    xml_rows = []
    for number, row in enumerate(all_rows, 1):
        cells = []
        for i, value in enumerate(row):
            ref = chr(65+i) + str(number)
            cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>')
        xml_rows.append(f'<row r="{number}">{"".join(cells)}</row>')
    sheet = '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cols><col min="1" max="20" width="22" customWidth="1"/></cols><sheetData>' + ''.join(xml_rows) + '</sheetData></worksheet>'
    files = {
        '[Content_Types].xml': '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        '_rels/.rels': '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml': '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="数据" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml': sheet,
    }
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as book:
        for name, content in files.items(): book.writestr(name, content.encode('utf-8'))


def backup_database(connection, path):
    # SQLite 在线备份接口可得到一致性快照。
    with closing(sqlite3.connect(path)) as target:
        connection.backup(target)
