import csv
import sqlite3
import tkinter as tk
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from tkinter import ttk, messagebox, filedialog

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib import rcParams
from services import register, authenticate, user_db, read_excel, write_excel, backup_database
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'data' / 'manager.db'
rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False


def valid_date(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d').strftime('%Y-%m-%d') == value
    except ValueError:
        return False


def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount <= 0 or amount > Decimal('100000000'):
            raise ValueError
        if amount.quantize(Decimal('.01'), rounding=ROUND_HALF_UP) != amount:
            raise ValueError
        return int(amount * 100)
    except (InvalidOperation, ValueError):
        raise ValueError('金额须大于 0，且最多保留两位小数')


class Store:
    def __init__(self, path=DB):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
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
        self.db.commit()

    def insert(self, table, values):
        columns = ('title','due_date','category','priority','done','note') if table == 'tasks' else ('date','type','category','amount','note')
        self.db.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", values)

    def update(self, table, rowid, values):
        columns = ('title','due_date','category','priority','done','note') if table == 'tasks' else ('date','type','category','amount','note')
        self.db.execute(f"UPDATE {table} SET {','.join(c+'=?' for c in columns)} WHERE id=?", (*values, rowid))
        self.db.commit()


def validate_task(v):
    title, due, category, priority, done, note = [str(x).strip() for x in v]
    if not title or not category or not valid_date(due):
        raise ValueError('请填写标题、分类及有效日期（YYYY-MM-DD）')
    if priority not in ('高', '中', '低') or done not in ('0', '1'):
        raise ValueError('优先级须为高、中、低；完成状态须为 0 或 1')
    return title, due, category, priority, int(done), note


def validate_transaction(v):
    day, kind, category, amount, note = [str(x).strip() for x in v]
    if not valid_date(day) or kind not in ('收入', '支出') or not category:
        raise ValueError('请填写有效日期、收支类型和分类')
    return day, kind, category, cents(amount), note


class Form(tk.Toplevel):
    def __init__(self, parent, title, fields, initial, on_save):
        super().__init__(parent)
        self.title(title); self.resizable(False, False); self.transient(parent); self.grab_set()
        self.inputs = []
        body = ttk.Frame(self, padding=20); body.grid(sticky='nsew')
        for i, (label, options) in enumerate(fields):
            ttk.Label(body, text=label, width=12).grid(row=i, column=0, sticky='w', pady=6)
            var = tk.StringVar(value=str(initial[i]))
            widget = ttk.Combobox(body, textvariable=var, values=options, state='readonly', width=30) if options else ttk.Entry(body, textvariable=var, width=33)
            widget.grid(row=i, column=1, sticky='ew', pady=6); self.inputs.append(var)
        def save():
            try:
                on_save([v.get() for v in self.inputs]); self.destroy()
            except (ValueError, sqlite3.Error) as e:
                messagebox.showerror('无法保存', str(e), parent=self)
        ttk.Button(body, text='保存', command=save).grid(row=len(fields), column=1, sticky='e', pady=(12, 0))


class App(tk.Tk):
    def __init__(self, username=None):
        super().__init__(); self.title('拾光 · 个人事务与记账管理'); self.geometry('1100x720'); self.minsize(900, 600)
        self.username = username or '本地用户'
        self.store = Store(user_db(username) if username else DB); self.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style(self); style.theme_use('clam')
        self.configure(bg='#eaf0f6')
        style.configure('TFrame', background='#f4f7fb'); style.configure('TLabel', background='#f4f7fb', foreground='#263d55', font=('Microsoft YaHei', 10))
        style.configure('TButton', padding=(10,7), background='#e1eaf3', foreground='#214766', font=('Microsoft YaHei', 9))
        style.map('TButton', background=[('active','#c7dceb')])
        style.configure('TNotebook', background='#eaf0f6', borderwidth=0)
        style.configure('TNotebook.Tab', padding=(22, 10), background='#dce7f1', foreground='#33546f')
        style.map('TNotebook.Tab', background=[('selected','#ffffff')], foreground=[('selected','#174f7a')])
        style.configure('Treeview', rowheight=32, background='#ffffff', fieldbackground='#ffffff', foreground='#263d55')
        style.configure('Treeview.Heading', font=('Microsoft YaHei', 10, 'bold'), background='#dbe9f4', foreground='#244966')
        style.map('Treeview', background=[('selected','#5398c6')])
        style.configure('Header.TLabel', font=('Microsoft YaHei', 20, 'bold'), foreground='#1b527b')
        style.configure('Metric.TLabel', font=('Microsoft YaHei', 13, 'bold'))
        header = ttk.Frame(self, padding=(22, 16)); header.pack(fill='x')
        ttk.Label(header, text='拾光  /  个人管理中心', style='Header.TLabel').pack(side='left')
        ttk.Button(header, text='备份数据', command=self.backup).pack(side='right')
        ttk.Label(header, text=f'当前用户：{self.username}    ').pack(side='right')
        self.tabs = ttk.Notebook(self); self.tabs.pack(fill='both', expand=True, padx=18, pady=(0, 18))
        self.dashboard = ttk.Frame(self.tabs, padding=18); self.task_page = ttk.Frame(self.tabs, padding=18); self.money_page = ttk.Frame(self.tabs, padding=18)
        for page, name in [(self.dashboard, '数据看板'), (self.task_page, '待办日程'), (self.money_page, '收支记录')]: self.tabs.add(page, text=name)
        self.make_dashboard(); self.make_tasks(); self.make_money(); self.refresh_all()
        self.reminded = set(); self.after(1500, self.check_reminders)

    def make_dashboard(self):
        bar = ttk.Frame(self.dashboard); bar.pack(fill='x')
        ttk.Label(bar, text='月度概览', style='Metric.TLabel').pack(side='left')
        self.month = tk.StringVar(value=date.today().strftime('%Y-%m'))
        ttk.Entry(bar, textvariable=self.month, width=10).pack(side='left', padx=12)
        ttk.Button(bar, text='查看月份', command=self.refresh_dashboard).pack(side='left')
        ttk.Label(bar, text='格式：YYYY-MM').pack(side='left', padx=8)
        ttk.Button(bar, text='导出月报 Excel', command=self.export_month).pack(side='right')
        self.summary = ttk.Label(self.dashboard, style='Metric.TLabel'); self.summary.pack(fill='x', pady=20)
        self.figure = Figure(figsize=(10, 5), dpi=100, facecolor='white')
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.dashboard); self.canvas.get_tk_widget().pack(fill='both', expand=True)

    def table(self, parent, columns, headings, widths):
        frame = ttk.Frame(parent); frame.pack(fill='both', expand=True, pady=12)
        tree = ttk.Treeview(frame, columns=columns, show='headings', selectmode='browse')
        for col, title, width in zip(columns, headings, widths): tree.heading(col, text=title); tree.column(col, width=width, minwidth=60, stretch=True)
        scroll = ttk.Scrollbar(frame, orient='vertical', command=tree.yview); tree.configure(yscrollcommand=scroll.set)
        tree.pack(side='left', fill='both', expand=True); scroll.pack(side='right', fill='y')
        return tree

    def make_tasks(self):
        row = ttk.Frame(self.task_page); row.pack(fill='x')
        for title, cmd in [('新增待办', lambda:self.task_form()), ('编辑', lambda:self.task_form(True)), ('删除', lambda:self.delete('tasks')), ('切换完成状态', self.toggle), ('导入 CSV', lambda:self.csv_io('tasks', True)), ('导出 CSV', lambda:self.csv_io('tasks', False))]: ttk.Button(row, text=title, command=cmd).pack(side='left', padx=(0, 6))
        ttk.Button(row, text='Excel 导入', command=lambda:self.excel_io('tasks', True)).pack(side='left', padx=(0,6))
        ttk.Button(row, text='Excel 导出', command=lambda:self.excel_io('tasks', False)).pack(side='left')
        filters = ttk.Frame(self.task_page); filters.pack(fill='x', pady=(12, 0))
        ttk.Label(filters, text='截止日期').pack(side='left'); self.task_filter = tk.StringVar(); ttk.Entry(filters, textvariable=self.task_filter, width=15).pack(side='left', padx=8)
        ttk.Label(filters, text='留空显示全部，格式 YYYY-MM-DD').pack(side='left'); ttk.Button(filters, text='筛选', command=self.refresh_tasks).pack(side='left', padx=8)
        self.task_tree = self.table(self.task_page, ('title','due','category','priority','done','note'), ('事项','截止日期','分类','优先级','状态','备注'), (220,120,100,80,80,240))

    def make_money(self):
        row = ttk.Frame(self.money_page); row.pack(fill='x')
        for title, cmd in [('新增记录', lambda:self.money_form()), ('编辑', lambda:self.money_form(True)), ('删除', lambda:self.delete('transactions')), ('导入 CSV', lambda:self.csv_io('transactions', True)), ('导出 CSV', lambda:self.csv_io('transactions', False))]: ttk.Button(row, text=title, command=cmd).pack(side='left', padx=(0, 6))
        ttk.Button(row, text='Excel 导入', command=lambda:self.excel_io('transactions', True)).pack(side='left', padx=(0,6))
        ttk.Button(row, text='Excel 导出', command=lambda:self.excel_io('transactions', False)).pack(side='left')
        filters = ttk.Frame(self.money_page); filters.pack(fill='x', pady=(12, 0))
        ttk.Label(filters, text='月份').pack(side='left'); self.money_filter = tk.StringVar(); ttk.Entry(filters, textvariable=self.money_filter, width=12).pack(side='left', padx=8)
        ttk.Label(filters, text='留空显示全部，格式 YYYY-MM').pack(side='left'); ttk.Button(filters, text='筛选', command=self.refresh_money).pack(side='left', padx=8)
        self.money_tree = self.table(self.money_page, ('date','type','category','amount','note'), ('日期','类型','分类','金额（元）','备注'), (130,100,140,140,300))

    def selected(self, table):
        tree = self.task_tree if table == 'tasks' else self.money_tree
        selected = tree.selection()
        if not selected: messagebox.showinfo('提示', '请先选择一条记录'); return None
        return self.store.db.execute(f'SELECT * FROM {table} WHERE id=?', (int(selected[0]),)).fetchone()

    def task_form(self, edit=False):
        row = self.selected('tasks') if edit else None
        if edit and row is None: return
        fields = [('事项标题',None),('截止日期',None),('分类',None),('优先级',('高','中','低')),('完成状态',('0','1')),('备注',None)]
        initial = [row[k] for k in ('title','due_date','category','priority','done','note')] if row else ['',date.today().isoformat(),'学习','中','0','']
        def save(values):
            values = validate_task(values)
            if row: self.store.update('tasks', row['id'], values)
            else: self.store.insert('tasks', values); self.store.db.commit()
            self.refresh_all()
        Form(self, '编辑待办' if edit else '新增待办', fields, initial, save)

    def money_form(self, edit=False):
        row = self.selected('transactions') if edit else None
        if edit and row is None: return
        fields = [('日期',None),('类型',('收入','支出')),('分类',None),('金额（元）',None),('备注',None)]
        initial = [row['date'], row['type'], row['category'], f"{row['amount']/100:.2f}", row['note']] if row else [date.today().isoformat(),'支出','餐饮','','']
        def save(values):
            values = validate_transaction(values)
            if row: self.store.update('transactions', row['id'], values)
            else: self.store.insert('transactions', values); self.store.db.commit()
            self.refresh_all()
        Form(self, '编辑收支' if edit else '新增收支', fields, initial, save)

    def delete(self, table):
        row = self.selected(table)
        if row and messagebox.askyesno('确认删除', '确定删除选中的记录吗？'):
            self.store.db.execute(f'DELETE FROM {table} WHERE id=?', (row['id'],)); self.store.db.commit(); self.refresh_all()

    def toggle(self):
        row = self.selected('tasks')
        if row: self.store.db.execute('UPDATE tasks SET done=? WHERE id=?', (1-row['done'], row['id'])); self.store.db.commit(); self.refresh_all()

    def refresh_tasks(self):
        value = self.task_filter.get().strip()
        if value and not valid_date(value): messagebox.showerror('日期错误', '请使用 YYYY-MM-DD 格式'); return
        self.task_tree.delete(*self.task_tree.get_children())
        rows = self.store.db.execute('SELECT * FROM tasks WHERE (? = "" OR due_date=?) ORDER BY done, due_date, id DESC', (value,value))
        for r in rows: self.task_tree.insert('', 'end', iid=r['id'], values=(r['title'],r['due_date'],r['category'],r['priority'],'已完成' if r['done'] else '待完成',r['note']))

    @staticmethod
    def valid_month(value):
        try: return datetime.strptime(value, '%Y-%m').strftime('%Y-%m') == value
        except ValueError: return False

    def refresh_money(self):
        value = self.money_filter.get().strip()
        if value and not self.valid_month(value): messagebox.showerror('月份错误', '请使用 YYYY-MM 格式'); return
        self.money_tree.delete(*self.money_tree.get_children())
        rows = self.store.db.execute('SELECT * FROM transactions WHERE (? = "" OR substr(date,1,7)=?) ORDER BY date DESC,id DESC', (value,value))
        for r in rows: self.money_tree.insert('', 'end', iid=r['id'], values=(r['date'],r['type'],r['category'],f"{r['amount']/100:.2f}",r['note']))

    def refresh_dashboard(self):
        month = self.month.get().strip()
        if not self.valid_month(month): messagebox.showerror('月份错误', '请使用 YYYY-MM 格式'); return
        db = self.store.db
        totals = {r['type']:r['total'] for r in db.execute('SELECT type,SUM(amount) total FROM transactions WHERE substr(date,1,7)=? GROUP BY type', (month,))}
        inc, out = totals.get('收入',0)/100, totals.get('支出',0)/100
        pending = db.execute('SELECT COUNT(*) FROM tasks WHERE done=0').fetchone()[0]
        self.summary.config(text=f'收入  ¥{inc:,.2f}     支出  ¥{out:,.2f}     结余  ¥{inc-out:,.2f}     待完成  {pending} 项')
        self.figure.clear(); ax1 = self.figure.add_subplot(121); ax2 = self.figure.add_subplot(122)
        ax1.bar(['收入','支出'], [inc,out], color=['#36a77b','#ee9271'], width=.5); ax1.set_title(month+' 收支对比'); ax1.set_ylabel('金额（元）')
        rows = list(db.execute('SELECT category,SUM(amount) total FROM transactions WHERE type=? AND substr(date,1,7)=? GROUP BY category ORDER BY total DESC', ('支出',month)))
        if rows: ax2.pie([r['total'] for r in rows], labels=[r['category'] for r in rows], autopct='%1.1f%%', startangle=90, textprops={'fontsize':9}); ax2.set_title('支出分类')
        else: ax2.text(.5,.5,'本月暂无支出',ha='center',va='center'); ax2.axis('off')
        self.figure.tight_layout(); self.canvas.draw_idle()

    def csv_io(self, table, importing):
        columns = ('title','due_date','category','priority','done','note') if table == 'tasks' else ('date','type','category','amount','note')
        if importing:
            path = filedialog.askopenfilename(filetypes=[('CSV 文件','*.csv')])
            if not path: return
            try:
                with open(path, encoding='utf-8-sig', newline='') as f:
                    reader = csv.DictReader(f)
                    if not reader.fieldnames or not set(columns).issubset(reader.fieldnames): raise ValueError('CSV 表头不完整，所需字段：'+', '.join(columns))
                    data = []
                    for line, row in enumerate(reader, 2):
                        try: data.append((validate_task if table == 'tasks' else validate_transaction)([row[c] or '' for c in columns]))
                        except ValueError as e: raise ValueError(f'第 {line} 行：{e}') from e
                with self.store.db:
                    for values in data: self.store.insert(table, values)
                self.refresh_all(); messagebox.showinfo('导入完成', f'已新增 {len(data)} 条记录。')
            except (OSError, UnicodeError, csv.Error, ValueError, sqlite3.Error) as e: messagebox.showerror('导入失败', str(e))
        else:
            path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV 文件','*.csv')], initialfile='待办.csv' if table == 'tasks' else '收支.csv')
            if not path: return
            try:
                rows = self.store.db.execute(f'SELECT * FROM {table} ORDER BY id').fetchall()
                with open(path, 'w', encoding='utf-8-sig', newline='') as f:
                    writer=csv.writer(f); writer.writerow(columns)
                    for r in rows:
                        values=[r[c] for c in columns]
                        if table == 'transactions': values[3]=f'{values[3]/100:.2f}'
                        writer.writerow(values)
                messagebox.showinfo('导出完成', f'已导出 {len(rows)} 条记录。')
            except OSError as e: messagebox.showerror('导出失败', str(e))

    def excel_io(self, table, importing):
        columns = ('title','due_date','category','priority','done','note') if table == 'tasks' else ('date','type','category','amount','note')
        if importing:
            path = filedialog.askopenfilename(filetypes=[('Excel 工作簿','*.xlsx')])
            if not path: return
            try:
                raw = read_excel(path, columns)
                validated = []
                for index, values in enumerate(raw, 2):
                    try: validated.append((validate_task if table == 'tasks' else validate_transaction)(values))
                    except ValueError as e: raise ValueError(f'第 {index} 条数据：{e}') from e
                with self.store.db:
                    for values in validated: self.store.insert(table, values)
                self.refresh_all(); messagebox.showinfo('导入完成', f'成功新增 {len(validated)} 条记录。')
            except (OSError, ValueError, sqlite3.Error, zipfile.BadZipFile, ET.ParseError, KeyError, IndexError) as e:
                messagebox.showerror('导入失败', str(e))
        else:
            path = filedialog.asksaveasfilename(defaultextension='.xlsx', filetypes=[('Excel 工作簿','*.xlsx')], initialfile='待办.xlsx' if table == 'tasks' else '收支.xlsx')
            if not path: return
            try:
                rows = self.store.db.execute(f'SELECT * FROM {table} ORDER BY id').fetchall()
                data = []
                for row in rows:
                    values = [row[c] for c in columns]
                    if table == 'transactions': values[3] = f'{values[3]/100:.2f}'
                    data.append(values)
                write_excel(path, columns, data)
                messagebox.showinfo('导出完成', f'已导出 {len(data)} 条记录；空表也可作为导入模板。')
            except OSError as e: messagebox.showerror('导出失败', str(e))

    def export_month(self):
        month = self.month.get().strip()
        if not self.valid_month(month): messagebox.showerror('月份错误', '请使用 YYYY-MM 格式'); return
        path = filedialog.asksaveasfilename(defaultextension='.xlsx', filetypes=[('Excel 工作簿','*.xlsx')], initialfile=f'{month}收支月报.xlsx')
        if not path: return
        rows = self.store.db.execute('SELECT type,category,COUNT(*) count,SUM(amount) total FROM transactions WHERE substr(date,1,7)=? GROUP BY type,category ORDER BY type,category', (month,)).fetchall()
        data = [(month, r['type'], r['category'], r['count'], f"{r['total']/100:.2f}") for r in rows]
        try:
            write_excel(path, ('月份','类型','分类','笔数','金额（元）'), data)
            messagebox.showinfo('月报已导出', '已按类型和分类汇总。')
        except OSError as e: messagebox.showerror('导出失败', str(e))

    def backup(self):
        path = filedialog.asksaveasfilename(defaultextension='.db', filetypes=[('SQLite 数据库','*.db')], initialfile=f'个人数据备份_{date.today().isoformat()}.db')
        if not path: return
        if Path(path).resolve() == Path(user_db(self.username) if self.username != '本地用户' else DB).resolve():
            messagebox.showerror('备份失败', '请选择不同于当前数据库的备份路径'); return
        try:
            backup_database(self.store.db, path)
            messagebox.showinfo('备份完成', '当前账号的待办和收支已备份。')
        except (OSError, sqlite3.Error) as e: messagebox.showerror('备份失败', str(e))

    def check_reminders(self):
        today = date.today().isoformat()
        rows = self.store.db.execute('SELECT id,title,due_date FROM tasks WHERE done=0 AND due_date<=? ORDER BY due_date', (today,)).fetchall()
        fresh = [row for row in rows if (today, row['id']) not in self.reminded]
        if fresh:
            for row in fresh: self.reminded.add((today, row['id']))
            lines = [f"{row['due_date']}  {row['title']}" for row in fresh[:10]]
            if len(fresh)>10: lines.append(f'……共 {len(fresh)} 项')
            messagebox.showinfo('待办提醒', '以下事项已到期或逾期：\n\n' + '\n'.join(lines))
        self.after(60000, self.check_reminders)

    def refresh_all(self): self.refresh_tasks(); self.refresh_money(); self.refresh_dashboard()
    def close(self): self.store.db.close(); self.destroy()


def login():
    window = tk.Tk(); window.title('拾光 · 登录'); window.geometry('410x300'); window.resizable(False, False)
    window.configure(bg='#eaf0f6')
    frame = tk.Frame(window, bg='#ffffff', padx=34, pady=25); frame.pack(expand=True, fill='both', padx=25, pady=25)
    tk.Label(frame, text='拾光  /  个人管理', font=('Microsoft YaHei', 18, 'bold'), fg='#1b527b', bg='white').pack(anchor='w')
    tk.Label(frame, text='登录后进入你的个人空间', fg='#607a90', bg='white').pack(anchor='w', pady=(3, 15))
    name = tk.StringVar(); password = tk.StringVar(); result = []
    line = tk.Frame(frame, bg='white'); line.pack(fill='x', pady=5)
    tk.Label(line, text='用户名', width=8, anchor='w', bg='white').pack(side='left'); ttk.Entry(line, textvariable=name).pack(side='left', fill='x', expand=True)
    line = tk.Frame(frame, bg='white'); line.pack(fill='x', pady=5)
    tk.Label(line, text='密码', width=8, anchor='w', bg='white').pack(side='left'); ttk.Entry(line, textvariable=password, show='*').pack(side='left', fill='x', expand=True)
    def do_register():
        try: register(name.get().strip(), password.get()); messagebox.showinfo('注册成功', '账号已创建，请登录。', parent=window)
        except (ValueError, sqlite3.Error) as e: messagebox.showerror('注册失败', str(e), parent=window)
    def do_login():
        try:
            if authenticate(name.get().strip(), password.get()): result.append(name.get().strip()); window.destroy()
            else: messagebox.showerror('登录失败', '用户名或密码不正确', parent=window)
        except sqlite3.Error as e: messagebox.showerror('登录失败', str(e), parent=window)
    buttons = tk.Frame(frame, bg='white'); buttons.pack(fill='x', pady=(15,0))
    ttk.Button(buttons, text='登录', command=do_login).pack(side='left', padx=(0,10)); ttk.Button(buttons, text='注册新账号', command=do_register).pack(side='left')
    window.bind('<Return>', lambda event: do_login()); window.mainloop()
    return result[0] if result else None


if __name__ == '__main__':
    user = login()
    if user: App(user).mainloop()
