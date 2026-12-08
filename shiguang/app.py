"""拾光 PyQt6 桌面应用。"""
import csv
import os
import re
import sqlite3
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

os.environ['QT_API'] = 'pyqt6'

from PyQt6.QtCore import QDate, QEvent, QRectF, QSize, QTimer, Qt  # noqa: I001
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QDateEdit, QDialog, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
    QCheckBox, QFrame, QGridLayout, QScrollArea, QMenu, QInputDialog, QSizeGrip, QToolButton, QSizePolicy,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties

from shiguang import services
from shiguang.business import BusinessService, Repository


STYLE = """
QWidget { color:#26364c; font:14px "Microsoft YaHei UI"; background:#f7f8fb; }
QFrame#sidebar { background:#f0f3f8; border-right:1px solid #e3e8f0; }
QFrame#card { background:white; border:1px solid #e8edf4; border-radius:14px; }
QFrame#card QLabel, QFrame#card QFrame { background:transparent; border:0; }
QLabel#brand { color:#345889; font-size:24px; font-weight:700; }
QLabel#heading { font-size:26px; font-weight:700; color:#26364c; }
QLabel#section { font-size:16px; font-weight:700; color:#2d4057; }
QLabel#muted { color:#60748c; font-size:13px; }
QLabel#metric { font-size:25px; font-weight:700; color:#304f7c; }
QLabel#notice, QFrame#card QLabel#notice { background:#f1f5fb; color:#526b89; border-radius:8px; padding:14px; }
QPushButton { background:white; border:1px solid #dfe6f0; border-radius:8px; padding:9px 14px; color:#51657f; }
QPushButton:hover { background:#f1f5fb; }
QPushButton:disabled { background:#f1f3f6; color:#929eac; border-color:#e3e8ef; }
QPushButton:focus { border:2px solid #9dbce8; }
QPushButton#primary { background:#527fbd; color:white; border:1px solid #527fbd; }
QPushButton#primary:hover { background:#426eaa; }
QPushButton#danger { background:#c45b60; color:white; border:1px solid #c45b60; }
QPushButton#danger:hover { background:#a94a50; }
QLabel#dialogTitle { color:#26364c; font-size:20px; font-weight:700; }
QLabel#dialogBody { color:#52677e; font-size:14px; }
QFrame#dialogDetail { background:#f5f7fb; border:1px solid #e8edf4; border-radius:10px; }
QFrame#dialogDetail QLabel { background:transparent; border:0; color:#3c5069; }
QPushButton#nav { background:transparent; border:0; color:#667990; text-align:left; padding:13px; }
QPushButton#nav:checked { background:white; color:#345e9a; font-weight:700; }
QPushButton#link { color:#4c7dca; background:transparent; border:0; text-align:left; }
QPushButton#closeLogin { background:transparent; border:0; padding:0; font-size:16px; color:#718197; }
QPushButton#closeLogin:hover { background:#e8edf5; color:#304f7c; }
QPushButton#closeLogin:focus { border:1px solid #9dbce8; border-radius:6px; }
QDialog#loginWindow { background:transparent; }
QFrame#loginSurface { background:transparent; border:0; }
QFrame#loginCard { background:#f8faff; border:1px solid #e7edf7; border-radius:14px; }
QFrame#loginSurface QLabel { background:transparent; border:0; }
QFrame#loginSurface QLabel#heading { font-size:22px; }
QFrame#loginSurface QLabel#loginQuote { color:#7184a0; font-size:11px; font-style:italic; }
QFrame#loginSurface QLabel#fieldLabel { font-size:13px; }
QFrame#loginSurface QLineEdit { min-height:32px; padding:0 12px; border-radius:8px; font-size:13px; }
QFrame#loginSurface QPushButton#primary { background:#416FC4; border:1px solid #416FC4; border-radius:8px; padding:0; }
QFrame#loginSurface QPushButton#primary:hover { background:#345eaf; }
QFrame#loginSurface QToolButton { color:#60748c; background:transparent; border:0; padding:4px; }
QLineEdit, QComboBox, QDateEdit { background:white; border:1px solid #dce4ee; border-radius:8px; padding:9px; min-height:18px; }
QComboBox, QDateEdit { padding-right:28px; }
QComboBox::drop-down, QDateEdit::drop-down { subcontrol-origin:padding; subcontrol-position:top right; width:28px; border:0; background:transparent; }
QComboBox::down-arrow, QDateEdit::down-arrow { image:url(__CHEVRON__); width:12px; height:12px; }
QComboBox QAbstractItemView { background:white; color:#26364c; selection-background-color:#eaf2ff; selection-color:#345e9a; border:1px solid #dce4ee; outline:0; }
QTableWidget { background:white; border:0; gridline-color:#edf0f5; alternate-background-color:#fafbfd; }
QTableWidget::item { padding:8px; border-bottom:1px solid #edf0f5; }
QTableWidget::item:selected { background:#dceafe; color:#193d70; }
QHeaderView::section { background:white; color:#60748c; font-size:14px; border:0; padding:10px; }
QScrollArea { border:0; background:transparent; }
QScrollBar:vertical { background:#f1f4f8; width:9px; border-radius:4px; margin:0; }
QScrollBar::handle:vertical { background:#c5d1df; border-radius:4px; min-height:30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QScrollBar:horizontal { background:#f1f4f8; height:9px; border-radius:4px; margin:0; }
QScrollBar::handle:horizontal { background:#c5d1df; border-radius:4px; min-width:30px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width:0; }
QMainWindow#mainWindow { background:#eaf2fd; }
QMainWindow#mainWindow QFrame#sidebar { background:#e7f0fd; border-right:1px solid #cbdcf8; }
QMainWindow#mainWindow QFrame#sidebar QLabel { background:transparent; }
QMainWindow#mainWindow QPushButton#account { color:#153a73; background:#fff; border:1px solid #9dbcf3; text-align:left; }
QMainWindow#mainWindow QPushButton#nav { color:#1d3e74; }
QMainWindow#mainWindow QPushButton#nav:checked { color:#1f5ed5; background:#fff; }
QMainWindow#mainWindow QLabel#sideNote { color:#31517e; font-size:13px; font-style:italic; background:transparent; }
QMainWindow#mainWindow QLabel#brand { color:#163a74; }
QMainWindow#mainWindow QWidget#dawnContent { background:transparent; }
QMainWindow#mainWindow QWidget#mainHeader { background:transparent; }
QMainWindow#mainWindow QSizeGrip { background:transparent; }
QMainWindow#mainWindow QWidget#dawnContent > QLabel { background:transparent; }
QMainWindow#mainWindow QLabel#heading { color:#14356b; background:transparent; }
QMainWindow#mainWindow QLabel#pageSubtitle { color:#31517e; font-size:13px; background:transparent; }
QMainWindow#mainWindow QScrollArea#homeScroll, QMainWindow#mainWindow QWidget#homePage,
QMainWindow#mainWindow QWidget#homeViewport, QMainWindow#mainWindow QStackedWidget#pages,
QMainWindow#mainWindow QStackedWidget#homeChartStack, QMainWindow#mainWindow QWidget#homeEmpty,
QMainWindow#mainWindow QWidget#recentEmpty { background:transparent; border:0; }
QMainWindow#mainWindow QWidget#homeRow { background:transparent; }
QMainWindow#mainWindow QFrame#homeCard { background:#fbfcff; border:1px solid #cfdefb; border-radius:14px; }
QMainWindow#mainWindow QFrame#homeCard QLabel { background:transparent; color:#183b72; border:0; }
QMainWindow#mainWindow QFrame#homeCard QLabel#section { font-size:18px; font-weight:700; }
QMainWindow#mainWindow QFrame#homeCard QLabel#metric { font-size:25px; font-weight:700; }
QMainWindow#mainWindow QFrame#homeCard QLabel#notice { background:#e8f0fe; color:#284d83; border-radius:8px; padding:14px; }
QMainWindow#mainWindow QPushButton#homePrimary { background:#346bda; border:1px solid #346bda; color:white; }
QMainWindow#mainWindow QPushButton#homePrimary:hover { background:#285ac3; }
QMainWindow#mainWindow QPushButton#homeSecondary { background:#e4effd; border:1px solid #bdd2ed; color:#153a73; }
QMainWindow#mainWindow QPushButton#metricArrow { background:#e9f1ff; border:0; border-radius:14px; padding:0; color:#2160d9; font-size:18px; }
QMainWindow#mainWindow QPushButton#metricArrow:hover { background:#d5e5ff; }
QMainWindow#mainWindow QFrame#card { background:#fbfcff; border:1px solid #cedefa; border-radius:14px; }
QMainWindow#mainWindow QTableWidget { background:white; alternate-background-color:#f3f7fd; color:#173866; }
QMainWindow#mainWindow QHeaderView::section { background:#eef4fc; color:#244575; }
QMainWindow#mainWindow QPushButton#primary { background:#315f9b; border-color:#315f9b; }
QMainWindow#mainWindow QPushButton#primary:hover { background:#244c83; }
QMainWindow#mainWindow QFrame#homeCard QLabel#timelineGroup { background:#e1edfc; color:#163b72; border-radius:12px; padding:1px 13px; font-weight:700; }
QMainWindow#mainWindow QFrame#homeCard QLabel#balanceValue { color:#153c73; font-size:25px; font-weight:700; }
QMainWindow#mainWindow QFrame#balancePanel { background:#e8f1fc; border:0; border-bottom:1px solid #d9af68; border-radius:10px; }
QMainWindow#mainWindow QFrame#homeCard QLabel#incomeValue { color:#628d70; }
QMainWindow#mainWindow QFrame#homeCard QLabel#expenseValue { color:#d67d78; }
QMainWindow#mainWindow QCheckBox#homeTask { background:transparent; color:#183b72; spacing:8px; }
QMainWindow#mainWindow QCheckBox#homeTask::indicator { width:14px; height:14px; border:1px solid #92b0d5; border-radius:3px; background:white; }
QMainWindow#mainWindow QCheckBox#homeTask::indicator:checked { background:#315f9b; border-color:#315f9b; }
QMainWindow#mainWindow QPushButton#taskPrimary { background:#214a7c; color:white; border:1px solid #d9af68; border-radius:15px; padding:2px 16px; }
QMainWindow#mainWindow QPushButton#taskPrimary:hover { background:#173961; }
QMainWindow#mainWindow QFrame#timelineRule, QMainWindow#mainWindow QFrame#financeRule { background:#d2e1f3; border:0; }
QMainWindow#mainWindow QWidget#previewTaskRow { background:transparent; border-bottom:1px solid #d2e1f3; }
""".replace('__CHEVRON__', (Path(__file__).parent / 'assets' / 'chevron.svg').as_posix())

def chart_font():
    for name in ('msyh.ttc', 'simhei.ttf', 'simsun.ttc'):
        path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / name
        if path.is_file():
            return FontProperties(fname=str(path))
    return FontProperties(family=['Microsoft YaHei', 'SimHei', 'DejaVu Sans'])


def money(value):
    return f'{Decimal(value) / 100:.2f}'


def home_money(value):
    return f'{Decimal(value) / 100:,.2f}'


class LoginSurface(QFrame):
    def resizeEvent(self, event):
        super().resizeEvent(event)
        for button in self.findChildren(WindowControl, options=Qt.FindChildOption.FindDirectChildrenOnly):
            button.move(self.width() - (41 if button.close_control else 74), 5)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(bounds, 16, 16)
        painter.setClipPath(clip)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor('#e5eefc'))
        gradient.setColorAt(0.55, QColor('#f5f8ff'))
        gradient.setColorAt(1, QColor('#dce8fb'))
        painter.fillRect(bounds, gradient)
        upper_wave = QPainterPath()
        upper_wave.moveTo(self.width() * .48, 115)
        upper_wave.cubicTo(self.width() * .70, 105, self.width() * .77, 50, self.width(), 80)
        upper_wave.lineTo(self.width(), 145)
        upper_wave.closeSubpath()
        painter.fillPath(upper_wave, QColor(146, 180, 231, 56))
        second_wave = QPainterPath()
        second_wave.moveTo(self.width() * .62, 123)
        second_wave.cubicTo(self.width() * .82, 112, self.width() * .85, 75, self.width(), 86)
        second_wave.lineTo(self.width(), 145)
        second_wave.closeSubpath()
        painter.fillPath(second_wave, QColor(169, 196, 238, 65))
        wave = QPainterPath()
        h, w = self.height(), self.width()
        wave.moveTo(0, h - 30)
        wave.cubicTo(w * .23, h - 32, w * .29, h + 5, w * .58, h)
        wave.cubicTo(w * .78, h - 3, w * .87, h - 31, w, h - 20)
        wave.lineTo(w, h)
        wave.lineTo(0, h)
        wave.closeSubpath()
        painter.fillPath(wave, QColor(150, 183, 232, 65))


class WindowControl(QPushButton):
    def __init__(self, close=False):
        super().__init__()
        self.close_control = close
        self.setObjectName('closeLogin')
        self.setFixedSize(32, 32)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#60748c'), 1.2))
        if self.close_control:
            painter.drawLine(12, 12, 20, 20)
            painter.drawLine(20, 12, 12, 20)
        else:
            painter.drawLine(11, 16, 21, 16)


class LoginBrand(QLabel):
    def __init__(self):
        super().__init__('✦ 拾光 ShiGuang')
        self.setObjectName('loginBrand')

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        chinese = QFont('Microsoft YaHei UI')
        chinese.setPixelSize(24)
        chinese.setBold(True)
        english = QFont('Microsoft YaHei UI')
        english.setPixelSize(15)
        metrics = QFontMetrics(chinese)
        baseline = (self.height() - metrics.height()) // 2 + metrics.ascent()
        english_metrics = QFontMetrics(english)
        group_width = (metrics.horizontalAdvance('✦') + 5 + metrics.horizontalAdvance('拾光')
                       + 6 + english_metrics.horizontalAdvance('ShiGuang'))
        x = (self.width() - group_width) // 2
        painter.setFont(chinese)
        painter.setPen(QColor('#416fc4'))
        painter.drawText(x, baseline, '✦')
        x += metrics.horizontalAdvance('✦') + 5
        painter.setPen(QColor('#263c60'))
        painter.drawText(x, baseline, '拾光')
        x += metrics.horizontalAdvance('拾光') + 6
        painter.setFont(english)
        painter.setPen(QColor('#344a6a'))
        painter.drawText(x, baseline, 'ShiGuang')


class Login(QDialog):
    def __init__(self):
        super().__init__()
        self.username = None
        self.setWindowTitle('拾光 · 登录')
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setObjectName('loginWindow')
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(355, 510)
        self.setStyleSheet(STYLE)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        surface = LoginSurface()
        surface.setObjectName('loginSurface')
        outer.addWidget(surface)
        layout = QVBoxLayout(surface)
        layout.setContentsMargins(11, 38, 11, 10)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        controls = QHBoxLayout()
        controls.setSpacing(2)
        brand = LoginBrand()
        brand.setFixedWidth(190)
        brand.setFixedHeight(32)
        controls.addStretch()
        controls.addWidget(brand)
        controls.addStretch()
        minimize_button = WindowControl()
        minimize_button.setParent(surface)
        minimize_button.move(281, 5)
        minimize_button.setToolTip('最小化')
        minimize_button.setAccessibleName('最小化登录窗口')
        minimize_button.clicked.connect(self.showMinimized)
        close_button = WindowControl(close=True)
        close_button.setParent(surface)
        close_button.move(314, 5)
        close_button.setToolTip('关闭')
        close_button.setAccessibleName('关闭登录窗口')
        close_button.clicked.connect(self.reject)
        layout.addLayout(controls)
        layout.addSpacing(5)
        subtitle = QLabel('个人事务与记账管理系统')
        subtitle.setObjectName('muted')
        subtitle.setStyleSheet('font-size:12px;')
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setFixedHeight(18)
        layout.addWidget(subtitle)
        layout.addSpacing(18)
        card = QFrame()
        card.setObjectName('loginCard')
        form = QVBoxLayout(card)
        form.setContentsMargins(21, 18, 21, 18)
        form.setSpacing(0)
        card_row = QHBoxLayout()
        card_row.setContentsMargins(20, 0, 20, 0)
        card_row.addWidget(card)
        layout.addLayout(card_row)
        self.auth_title = QLabel('欢迎回来')
        self.auth_title.setObjectName('heading')
        self.auth_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form.addWidget(self.auth_title)
        form.addSpacing(6)
        self.auth_sub = QLabel('从容安排今天的生活')
        self.auth_sub.setObjectName('muted')
        self.auth_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form.addWidget(self.auth_sub)
        form.addSpacing(16)
        self.name = QLineEdit()
        self.name.setPlaceholderText('请输入用户名')
        self.password = QLineEdit()
        self.password.setPlaceholderText('请输入密码')
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setTextMargins(0, 0, 48, 0)
        password_controls = QHBoxLayout(self.password)
        password_controls.setContentsMargins(0, 0, 8, 0)
        password_controls.addStretch()
        self.password_toggle = QToolButton(self.password)
        self.password_toggle.setIcon(QIcon(str(Path(__file__).parent / 'assets' / 'eye-off.svg')))
        self.password_toggle.setIconSize(QSize(18, 18))
        self.password_toggle.setToolTip('显示密码')
        self.password_toggle.setAccessibleName('显示密码')
        self.password_toggle.setCheckable(True)
        self.password_toggle.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.password_toggle.toggled.connect(self.toggle_password)
        password_controls.addWidget(self.password_toggle)
        self.confirm = QLineEdit()
        self.confirm.setPlaceholderText('请再次输入密码')
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        for widget in (self.name, self.password, self.confirm):
            widget.setFixedHeight(34)
        form.addLayout(self.field_heading('用户名', 'login-user.svg'))
        form.addSpacing(4)
        form.addWidget(self.name)
        form.addSpacing(13)
        form.addLayout(self.field_heading('密码', 'login-lock.svg'))
        form.addSpacing(3)
        form.addWidget(self.password)
        self.confirm_label = QLabel('确认密码')
        self.confirm_label.setObjectName('fieldLabel')
        form.addWidget(self.confirm_label)
        form.addWidget(self.confirm)
        form.addSpacing(17)
        self.auth_button = QPushButton('登录')
        self.auth_button.setObjectName('primary')
        self.auth_button.setFixedHeight(34)
        form.addWidget(self.auth_button)
        form.addSpacing(12)
        switch_row = QHBoxLayout()
        switch_row.setSpacing(6)
        switch_row.addStretch()
        self.switch_prompt = QLabel('还没有账号？')
        self.switch_prompt.setStyleSheet('font-size:13px; color:#344158;')
        switch_row.addWidget(self.switch_prompt)
        self.switch_button = QPushButton('注册账号')
        self.switch_button.setObjectName('link')
        self.switch_button.setStyleSheet('text-align:center; padding:0; font-size:13px;')
        switch_row.addWidget(self.switch_button)
        switch_row.addStretch()
        form.addLayout(switch_row)
        layout.addSpacing(17)
        self.note = QLabel('Lost time is never found again.')
        self.note.setObjectName('loginQuote')
        self.note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.note.setWordWrap(False)
        layout.addWidget(self.note)
        self.registering = False
        self.auth_button.clicked.connect(self.submit)
        self.switch_button.clicked.connect(self.switch_auth)
        self.password.returnPressed.connect(self.submit)
        self.confirm.returnPressed.connect(self.submit)
        self.show_auth_mode()
        self.name.setFocus()

    @staticmethod
    def field_heading(text, icon):
        row = QHBoxLayout()
        row.setSpacing(6)
        symbol = QLabel()
        symbol.setFixedSize(14, 14)
        symbol.setPixmap(QIcon(str(Path(__file__).parent / 'assets' / icon)).pixmap(14, 14))
        row.addWidget(symbol)
        label = QLabel(text)
        label.setObjectName('fieldLabel')
        row.addWidget(label)
        row.addStretch()
        return row

    def toggle_password(self, visible):
        self.password.setEchoMode(QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password)
        icon = 'eye.svg' if visible else 'eye-off.svg'
        self.password_toggle.setIcon(QIcon(str(Path(__file__).parent / 'assets' / icon)))
        self.password_toggle.setToolTip('隐藏密码' if visible else '显示密码')
        self.password_toggle.setAccessibleName('隐藏密码' if visible else '显示密码')

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()
        super().mousePressEvent(event)

    def show_auth_mode(self):
        self.confirm.setVisible(self.registering)
        self.confirm_label.setVisible(self.registering)
        self.auth_title.setText('创建账号' if self.registering else '欢迎回来')
        self.auth_sub.setText('为你的个人空间设置本地账号' if self.registering else '从容安排今天的生活')
        self.auth_button.setText('注册' if self.registering else '登录')
        self.switch_prompt.setText('已有账号？' if self.registering else '还没有账号？')
        self.switch_button.setText('返回登录' if self.registering else '注册账号')
        self.setFixedSize(355, 575 if self.registering else 510)

    def switch_auth(self):
        self.registering = not self.registering
        self.password.clear()
        self.confirm.clear()
        self.password_toggle.setChecked(False)
        self.show_auth_mode()

    def submit(self):
        self.register() if self.registering else self.login()

    def login(self):
        name = self.name.text().strip()
        try:
            if not name or not self.password.text():
                raise ValueError('请输入用户名和密码')
            if not services.authenticate(name, self.password.text()):
                raise ValueError('用户名或密码不正确')
            self.username = name
            self.accept()
        except (ValueError, sqlite3.Error, OSError) as exc:
            QMessageBox.warning(self, '无法登录', str(exc))

    def register(self):
        try:
            if self.password.text() != self.confirm.text():
                raise ValueError('两次输入的密码不一致')
            services.register(self.name.text().strip(), self.password.text())
            self.password.clear()
            self.confirm.clear()
            self.password_toggle.setChecked(False)
            self.registering = False
            self.show_auth_mode()
            QMessageBox.information(self, '注册成功', '账号已创建，请登录。')
        except (ValueError, sqlite3.Error, OSError) as exc:
            QMessageBox.warning(self, '无法注册', str(exc))


class DeleteDialog(QDialog):
    """删除前展示具体对象，取消和关闭均不会删除。"""

    def __init__(self, table, row, parent=None):
        super().__init__(parent)
        self.setWindowTitle('确认删除')
        self.setMinimumWidth(440)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(14)
        title = QLabel('删除这项待办？' if table == 'tasks' else '删除这笔收支？')
        title.setObjectName('dialogTitle')
        layout.addWidget(title)
        body = QLabel('删除后将无法撤销，请确认要删除的内容。')
        body.setObjectName('dialogBody')
        body.setWordWrap(True)
        layout.addWidget(body)
        detail = QFrame()
        detail.setObjectName('dialogDetail')
        detail_layout = QVBoxLayout(detail)
        detail_layout.setContentsMargins(16, 14, 16, 14)
        if table == 'tasks':
            description = f"{row['title']}\n截止日期：{row['due_date']}  ·  {row['category']}"
        else:
            description = f"{row['date']}  ·  {row['type']}  ·  {row['category']}\n金额：¥ {money(row['amount'])}"
        item = QLabel(description)
        item.setTextFormat(Qt.TextFormat.PlainText)
        item.setWordWrap(True)
        item.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        detail_layout.addWidget(item)
        layout.addWidget(detail)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton('取消')
        cancel.setDefault(True)
        cancel.clicked.connect(self.reject)
        confirm = QPushButton('确认删除')
        confirm.setObjectName('danger')
        confirm.setAutoDefault(False)
        confirm.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)


class RecordDialog(QDialog):
    def __init__(self, table, row=None, parent=None):
        super().__init__(parent)
        self.table = table
        self.row = row
        self.setWindowTitle(('编辑' if row else '新建') + ('待办' if table == 'tasks' else '收支'))
        self.setMinimumWidth(430)
        form = QFormLayout(self)
        self.inputs = []
        fields = (['标题', '截止日期', '分类', '优先级', '状态', '备注'] if table == 'tasks'
                  else ['日期', '类型', '分类', '金额（元）', '备注'])
        if row:
            keys = (('title', 'due_date', 'category', 'priority', 'done', 'note') if table == 'tasks'
                    else ('date', 'type', 'category', 'amount', 'note'))
            values = [row[k] for k in keys]
            if table == 'transactions':
                values[3] = money(values[3])
        else:
            values = (['', date.today().isoformat(), '', '中', '0', ''] if table == 'tasks'
                      else [date.today().isoformat(), '支出', '', '', ''])
        for i, (label, value) in enumerate(zip(fields, values)):
            if label in ('截止日期', '日期'):
                widget = QDateEdit()
                widget.setCalendarPopup(True)
                widget.setDisplayFormat('yyyy-MM-dd')
                widget.setDate(QDate.fromString(str(value), 'yyyy-MM-dd'))
            elif label in ('优先级', '状态', '类型'):
                widget = QComboBox()
                options = {'优先级': ['高', '中', '低'], '状态': ['未完成', '已完成'], '类型': ['收入', '支出']}
                widget.addItems(options[label])
                widget.setCurrentText(('已完成' if str(value) == '1' else '未完成')
                                      if label == '状态' else str(value))
            else:
                widget = QLineEdit(str(value))
            required = label in ('标题', '截止日期', '日期', '分类', '优先级', '类型', '金额（元）')
            if label == '金额（元）':
                widget.setPlaceholderText('大于 0，最多保留两位小数')
            elif label in ('标题', '分类'):
                widget.setPlaceholderText('请输入' + label)
            form.addRow(label + (' *' if required else ''), widget)
            self.inputs.append(widget)
        buttons = QHBoxLayout()
        save = QPushButton('保存')
        save.setObjectName('primary')
        save.setDefault(True)
        cancel = QPushButton('取消')
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        form.addRow(buttons)
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)

    def values(self):
        result = []
        for index, widget in enumerate(self.inputs):
            if self.table == 'tasks' and index == 4:
                result.append('1' if widget.currentText() == '已完成' else '0')
            elif isinstance(widget, QDateEdit):
                result.append(widget.date().toString('yyyy-MM-dd'))
            elif isinstance(widget, QComboBox):
                result.append(widget.currentText())
            else:
                result.append(widget.text())
        return result


class DawnContent(QWidget):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor('#f2f7ff'))
        gradient.setColorAt(1, QColor('#e7f0fd'))
        painter.fillRect(self.rect(), gradient)
        for offset, color in ((0, QColor(167, 199, 246, 62)), (20, QColor(142, 182, 241, 46))):
            wave = QPainterPath()
            wave.moveTo(self.width() * .40, 110 + offset)
            wave.cubicTo(self.width() * .56, 110 + offset, self.width() * .67, 25 + offset,
                         self.width() * .78, 76 + offset)
            wave.cubicTo(self.width() * .88, 90 + offset, self.width() * .91, 25 + offset,
                         self.width(), 37 + offset)
            wave.lineTo(self.width(), 135 + offset)
            wave.lineTo(self.width() * .40, 135 + offset)
            wave.closeSubpath()
            fade = QLinearGradient(0, 25 + offset, 0, 135 + offset)
            fade.setColorAt(0, color)
            fade.setColorAt(.65, color)
            fade.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillPath(wave, fade)
        accent = QPainterPath()
        accent.moveTo(self.width() * .40, 130)
        accent.cubicTo(self.width() * .56, 130, self.width() * .67, 45, self.width() * .78, 96)
        accent.cubicTo(self.width() * .88, 110, self.width() * .91, 45, self.width(), 57)
        painter.setPen(QPen(QColor(205, 169, 105, 155), 1))
        painter.drawPath(accent)
        painter.setPen(Qt.PenStyle.NoPen)
        stars = ((.57, 46, 1.5, 125), (.67, 32, 2, 145), (.75, 49, 1.5, 130),
                 (.81, 27, 2.5, 155), (.86, 44, 3.5, 205), (.84, 16, 1.5, 145),
                 (.91, 43, 2, 150), (.94, 42, 1.5, 130)) if self.window().pages.currentIndex() == 0 else ()
        for x, y, size, opacity in stars:
            painter.setBrush(QColor(218, 190, 139, opacity))
            cx = self.width() * x
            star = QPainterPath()
            star.moveTo(cx, y - size)
            star.quadTo(cx + size * .2, y - size * .2, cx + size, y)
            star.quadTo(cx + size * .2, y + size * .2, cx, y + size)
            star.quadTo(cx - size * .2, y + size * .2, cx - size, y)
            star.quadTo(cx - size * .2, y - size * .2, cx, y - size)
            painter.drawPath(star)


class MainHeader(QWidget):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.window().windowHandle():
            self.window().windowHandle().startSystemMove()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class MainWindowControl(QPushButton):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.setObjectName('closeLogin')
        self.setFixedSize(32, 32)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#1a3e86"), 1.2))
        if self.kind == 'minimize':
            painter.drawLine(11, 16, 21, 16)
        elif self.kind == 'maximize':
            painter.drawRect(11, 11, 10, 10)
        else:
            painter.drawLine(12, 12, 20, 20)
            painter.drawLine(20, 12, 12, 20)


class TimelineMarker(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedWidth(16)
        self.setMinimumHeight(20)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#b8cfe9'), 1))
        painter.drawLine(8, 0, 8, self.height())
        painter.setPen(QPen(QColor('#c99c58'), 2))
        painter.setBrush(QColor('#fafbfd'))
        painter.drawEllipse(4, 6, 8, 8)


class PreviewCheckBox(QCheckBox):
    def __init__(self, title):
        super().__init__()
        self.full_title = title
        self.setToolTip(title)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setText(title)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setText(self.fontMetrics().elidedText(
            self.full_title, Qt.TextElideMode.ElideRight, max(0, self.width() - 25)))


class FinanceIcon(QWidget):
    def __init__(self, income):
        super().__init__()
        self.income = income
        self.setFixedSize(34, 34)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#edf4eb' if self.income else '#f8f1e8'))
        painter.drawRoundedRect(self.rect(), 8, 8)
        painter.setPen(QPen(QColor('#628d70' if self.income else '#c18b42'), 1.6))
        if self.income:
            painter.drawRoundedRect(8, 10, 19, 15, 3, 3)
            painter.drawLine(10, 10, 23, 7)
            painter.drawLine(21, 17, 27, 17)
        else:
            painter.drawLine(11, 8, 11, 26)
            painter.drawLine(8, 8, 8, 14)
            painter.drawLine(14, 8, 14, 14)
            painter.drawLine(8, 14, 14, 14)
            painter.drawRoundedRect(19, 8, 6, 11, 3, 3)
            painter.drawLine(22, 19, 22, 26)


class WindowOutline(QWidget):
    """Composite the rounded edge over the window contents without intercepting input."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        if not self.window().isMaximized():
            outside = QPainterPath()
            outside.addRect(rect)
            rounded = QPainterPath()
            rounded.addRoundedRect(rect, 14, 14)
            outside = outside.subtracted(rounded)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            painter.fillPath(outside, Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.setPen(QPen(QColor('#c9dcf5'), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect.adjusted(.5, .5, -.5, -.5), 13.5, 13.5)


class MainWindow(QMainWindow):
    def __init__(self, username, path):
        super().__init__()
        self.setObjectName('mainWindow')
        self._closing = False
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.username = username
        self.repo = Repository(path)
        self.business = BusinessService(self.repo)
        self.setWindowTitle('拾光 · 个人事务与记账')
        self.resize(1280, 800)
        self.setMinimumSize(960, 640)
        self.pages = QStackedWidget()
        self.pages.setObjectName('pages')
        self.tables = {}
        self.filters = {}
        self.empty_states = {}
        self.row_actions = {}
        root = QWidget()
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        side = QFrame()
        self.sidebar = side
        side.setObjectName('sidebar')
        side.setFixedWidth(210)
        nav = QVBoxLayout(side)
        nav.setContentsMargins(18, 32, 18, 24)
        account = QPushButton()
        account.setObjectName('account')
        account.setText(account.fontMetrics().elidedText(username, Qt.TextElideMode.ElideRight, 125) + '  ▾')
        account.setToolTip(username)
        menu = QMenu(account)
        menu.addAction('账户设置', lambda: self.navigate(4))
        menu.addAction('退出登录', self.logout)
        account.setMenu(menu)
        nav.addWidget(account)
        nav.addSpacing(25)
        self.nav_buttons = []
        for i, name in enumerate(('首页', '待办', '记账', '数据中心', '设置')):
            button = QPushButton(name)
            button.setObjectName('nav')
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, index=i: self.navigate(index))
            nav.addWidget(button)
            self.nav_buttons.append(button)
        note = QLabel('专注当下\n让每一天更有条理')
        note.setObjectName('sideNote')
        nav.addSpacing(35)
        nav.addWidget(note)
        nav.addStretch()
        brand = QLabel('<span style="color:#c69a57">✦</span> 拾光')
        brand.setObjectName('brand')
        nav.addWidget(brand)
        sub = QLabel('SHIGUANG · 个人管理')
        sub.setObjectName('muted')
        nav.addWidget(sub)
        outer.addWidget(side)
        content = DawnContent()
        self.dawn_content = content
        content.setObjectName('dawnContent')
        content_layout = QVBoxLayout(content)
        self.content_layout = content_layout
        content_layout.setContentsMargins(24, 30, 24, 22)
        content_layout.setSpacing(18)
        header = MainHeader()
        header.setObjectName('mainHeader')
        top = QHBoxLayout(header)
        top.setContentsMargins(0, 0, 0, 0)
        top_text = QVBoxLayout()
        self.page_title = QLabel('首页')
        self.page_title.setObjectName('heading')
        self.page_subtitle = QLabel(self.home_subtitle())
        self.page_subtitle.setObjectName('pageSubtitle')
        top_text.addWidget(self.page_title)
        top_text.addWidget(self.page_subtitle)
        top.addLayout(top_text)
        top.addStretch()
        content_layout.addWidget(header)
        content_layout.addWidget(self.pages, 1)
        outer.addWidget(content, 1)
        self.setCentralWidget(root)
        self.window_buttons = []
        for kind, label, action in (
            ('minimize', '最小化', self.showMinimized),
            ('maximize', '最大化或还原', self.toggle_maximized),
            ('close', '关闭', self.close),
        ):
            button = MainWindowControl(kind)
            button.setParent(root)
            button.setAccessibleName(label)
            button.setToolTip(label)
            button.clicked.connect(action)
            button.show()
            self.window_buttons.append(button)
        self.resize_grip = QSizeGrip(root)
        self.resize_grip.setToolTip('拖动以调整窗口大小')
        self.resize_grip.resize(self.resize_grip.sizeHint())
        self.resize_grip.move(self.width() - self.resize_grip.width(),
                              self.height() - self.resize_grip.height())
        self.window_outline = WindowOutline(root)
        self.window_outline.show()
        self.window_outline.raise_()
        self.update_window_frame()
        self.make_home()
        self.make_list('tasks')
        self.make_list('transactions')
        self.make_data()
        self.make_settings(path)
        self.setStyleSheet(STYLE)
        self.nav_buttons[0].setChecked(True)
        self.refresh_all()
        self.reminded = set()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.reminders)
        self.timer.start(60000)
        QTimer.singleShot(1500, self.reminders)

    def toggle_maximized(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def mousePressEvent(self, event):
        if (event.button() == Qt.MouseButton.LeftButton and event.position().y() < 30
                and self.windowHandle()):
            self.windowHandle().startSystemMove()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < 30:
            self.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'sidebar'):
            self.sidebar.setFixedWidth(round(self.width() * .167))
        if hasattr(self, 'timeline_groups'):
            columns = 2 if self.width() >= 1100 else 1
            if columns != getattr(self, '_timeline_columns', None):
                self._timeline_columns = columns
                QTimer.singleShot(0, self.refresh_resized_home_timeline)
        self.update_window_frame()

    def refresh_resized_home_timeline(self):
        if not self._closing:
            self.refresh_home_timeline(self.repo.list('tasks'), date.today().isoformat())

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.update_window_frame()

    def update_window_frame(self):
        if hasattr(self, 'window_buttons'):
            for index, button in enumerate(self.window_buttons):
                button.move(self.width() - 108 + index * 34, 5)
        if hasattr(self, 'window_outline'):
            self.window_outline.setGeometry(0, 0, self.width(), self.height())
            self.window_outline.update()
        if hasattr(self, 'resize_grip'):
            self.resize_grip.move(self.width() - self.resize_grip.width(),
                                  self.height() - self.resize_grip.height())

    def new_page(self, title):
        page = QWidget()
        if title == '首页':
            page.setObjectName('homePage')
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 13 if title == '首页' else 0, 0, 8 if title == '首页' else 0)
        layout.setSpacing(14)
        scroll = QScrollArea()
        if title == '首页':
            scroll.setObjectName('homeScroll')
            scroll.viewport().setObjectName('homeViewport')
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        self.pages.addWidget(scroll)
        return layout

    @staticmethod
    def card(title=None):
        frame = QFrame()
        frame.setObjectName('card')
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        if title:
            label = QLabel(title)
            label.setObjectName('section')
            layout.addWidget(label)
        return frame, layout

    @staticmethod
    def home_card(title=None):
        frame, layout = MainWindow.card(title)
        frame.setObjectName('homeCard')
        return frame, layout

    @staticmethod
    def empty_icon(filename):
        icon = QLabel()
        icon.setPixmap(QIcon(str(Path(__file__).parent / 'assets' / filename)).pixmap(60, 60))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return icon

    def make_home(self):
        layout = self.new_page('首页')
        metrics = QHBoxLayout()
        metrics.setSpacing(14)
        self.metric_values = []
        for index, title in enumerate(('今日待办', '今日已完成', '本月收入', '本月支出')):
            frame, box = self.home_card()
            label = QLabel(title)
            label.setObjectName('muted')
            value = QLabel('0')
            value.setObjectName('metric')
            if index == 2:
                value.setStyleSheet('color:#668e74;')
            elif index == 3:
                value.setStyleSheet('color:#d98279;')
            box.addWidget(label)
            values = QHBoxLayout()
            values.addWidget(value, 1)
            action = QPushButton('→')
            action.setObjectName('metricArrow')
            action.setFixedSize(28, 28)
            action.setAccessibleName('查看' + title)
            action.setToolTip('查看' + title)
            action.clicked.connect(lambda checked=False, i=index: self.open_metric(i))
            values.addWidget(action, 0, Qt.AlignmentFlag.AlignBottom)
            box.addLayout(values)
            metrics.addWidget(frame, 1)
            self.metric_values.append(value)
        layout.addLayout(metrics)

        tasks_card, tasks_layout = self.home_card()
        tasks_layout.setContentsMargins(20, 10, 20, 10)
        tasks_layout.setSpacing(6)
        task_header = QHBoxLayout()
        title = QLabel('待办')
        title.setObjectName('section')
        task_header.addWidget(title)
        add_task = QPushButton('＋ 新建待办')
        add_task.setObjectName('taskPrimary')
        add_task.setFixedHeight(30)
        add_task.clicked.connect(lambda: self.edit('tasks'))
        task_header.addWidget(add_task)
        task_header.addStretch()
        view_tasks = QPushButton('查看全部 →')
        view_tasks.setObjectName('link')
        view_tasks.clicked.connect(lambda: self.navigate(1))
        task_header.addWidget(view_tasks)
        tasks_layout.addLayout(task_header)
        self.timeline_groups = {}
        timeline = QVBoxLayout()
        timeline.setSpacing(0)
        for group in ('逾期', '今天', '接下来'):
            row = QHBoxLayout()
            row.setSpacing(12)
            marker = TimelineMarker()
            row.addWidget(marker)
            column = QVBoxLayout()
            column.setSpacing(1)
            badge = QLabel(group)
            badge.setObjectName('timelineGroup')
            badge.setFixedHeight(24)
            column.addWidget(badge, 0, Qt.AlignmentFlag.AlignLeft)
            entries = QVBoxLayout()
            entries.setSpacing(2)
            column.addLayout(entries, 1)
            if group != '接下来':
                separator = QFrame()
                separator.setObjectName('timelineRule')
                separator.setFixedHeight(1)
                column.addWidget(separator)
                column.addSpacing(6)
            row.addLayout(column, 1)
            timeline.addLayout(row, 1)
            self.timeline_groups[group] = entries
        tasks_layout.addLayout(timeline, 1)
        layout.addWidget(tasks_card, 1)

        finance, finance_layout = self.home_card()
        finance_row = QHBoxLayout()
        finance_row.setSpacing(18)
        balance_panel = QFrame()
        balance_panel.setObjectName('balancePanel')
        balance_box = QVBoxLayout(balance_panel)
        balance_box.setContentsMargins(14, 10, 14, 10)
        balance_title = QLabel('本月结余')
        balance_title.setObjectName('section')
        self.balance_value = QLabel('¥ 0.00')
        self.balance_value.setObjectName('balanceValue')
        balance_box.addWidget(balance_title)
        balance_box.addWidget(self.balance_value)
        finance_row.addWidget(balance_panel, 3)
        rule = QFrame()
        rule.setObjectName('financeRule')
        rule.setFixedWidth(1)
        finance_row.addWidget(rule)
        self.recent_transactions = QVBoxLayout()
        self.recent_transactions.setSpacing(5)
        finance_row.addLayout(self.recent_transactions, 5)
        rule = QFrame()
        rule.setObjectName('financeRule')
        rule.setFixedWidth(1)
        finance_row.addWidget(rule)
        add_transaction = QPushButton('＋ 记一笔')
        add_transaction.setObjectName('homeSecondary')
        add_transaction.clicked.connect(lambda: self.edit('transactions'))
        action_column = QHBoxLayout()
        action_column.setContentsMargins(6, 0, 6, 0)
        action_column.addWidget(add_transaction)
        finance_row.addLayout(action_column, 2)
        finance_layout.addLayout(finance_row)
        layout.addWidget(finance)

    @staticmethod
    def clear_home_rows(layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()

    def set_home_task_done(self, row_id, checked):
        row = next((r for r in self.repo.list('tasks') if r['id'] == row_id), None)
        if row is None:
            self.refresh_all()
            return
        values = [row[k] for k in ('title', 'due_date', 'category', 'priority', 'done', 'note')]
        values[4] = int(checked)
        try:
            self.business.update('tasks', row_id, values)
            QTimer.singleShot(0, self.refresh_all)
        except (ValueError, sqlite3.Error) as exc:
            QMessageBox.warning(self, '无法更新待办', str(exc))
            QTimer.singleShot(0, self.refresh_all)

    def refresh_home_timeline(self, tasks, today):
        pending = sorted((r for r in tasks if not r['done']), key=lambda r: (r['due_date'], r['id']))
        groups = {
            '逾期': [r for r in pending if r['due_date'] < today],
            '今天': [r for r in pending if r['due_date'] == today],
            '接下来': [r for r in pending if r['due_date'] > today],
        }
        for group, rows in groups.items():
            layout = self.timeline_groups[group]
            self.clear_home_rows(layout)
            columns = 2 if self.width() >= 1100 else 1
            limit = 2 * columns
            grid_holder = QWidget()
            grid_holder.setObjectName('homeRow')
            grid_holder.setMinimumHeight(42)
            grid_holder.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
            grid = QGridLayout(grid_holder)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(18)
            grid.setVerticalSpacing(2)
            for column in range(columns):
                grid.setColumnStretch(column, 1)
                grid.setColumnMinimumWidth(column, 120)
            grid.setRowMinimumHeight(0, 20)
            grid.setRowStretch(0, 1)
            if len(rows) > columns:
                grid.setRowMinimumHeight(1, 20)
                grid.setRowStretch(1, 1)
            if columns == 2 and len(rows) < 2:
                placeholder = QWidget()
                placeholder.setObjectName('homeRow')
                grid.addWidget(placeholder, 0, 1)
            if not rows:
                empty = QLabel({'逾期': '暂无逾期待办', '今天': '今天暂无待办', '接下来': '暂无后续待办'}[group])
                empty.setObjectName('muted')
                grid.addWidget(empty, 0, 0)
            for index, row in enumerate(rows[:limit]):
                holder = QWidget()
                holder.setObjectName('previewTaskRow' if index + columns < min(len(rows), limit) else 'homeRow')
                line = QHBoxLayout(holder)
                line.setContentsMargins(0, 0, 0, 0)
                checkbox = PreviewCheckBox(row['title'])
                checkbox.setObjectName('homeTask')
                checkbox.setProperty('task_id', row['id'])
                checkbox.toggled.connect(lambda checked, task_id=row['id']: self.set_home_task_done(task_id, checked))
                line.addWidget(checkbox, 1)
                due = QLabel(row['due_date'][5:].replace('-', '月') + '日')
                due.setObjectName('homeTaskDate')
                due.setFixedWidth(72)
                due.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                line.addWidget(due)
                grid.addWidget(holder, index // columns, index % columns)
            layout.addWidget(grid_holder, 1)
            if len(rows) > limit:
                more = QPushButton(f'还有 {len(rows) - limit} 项')
                more.setObjectName('link')
                more.setStyleSheet('padding: 0;')
                more.clicked.connect(self.show_all_home_tasks)
            else:
                more = QLabel('暂无更多')
                more.setObjectName('muted')
            more.setFixedHeight(20)
            layout.addWidget(more, 0, Qt.AlignmentFlag.AlignLeft)

    def show_all_home_tasks(self):
        search, state, start, end = self.filters['tasks']
        search.clear()
        state.setCurrentIndex(0)
        start.setDate(start.minimumDate())
        end.setDate(end.minimumDate())
        self.navigate(1)

    def refresh_home_finance(self, rows, income, expense):
        difference = income - expense
        self.balance_value.setText(('−¥ ' if difference < 0 else '¥ ') + home_money(abs(difference)))
        self.clear_home_rows(self.recent_transactions)
        if not rows:
            empty = QLabel('暂无收支记录')
            empty.setObjectName('muted')
            self.recent_transactions.addWidget(empty)
            return
        for index, row in enumerate(rows[:2]):
            if index:
                separator = QFrame()
                separator.setObjectName('timelineRule')
                separator.setFixedHeight(1)
                self.recent_transactions.addWidget(separator)
            holder = QWidget()
            holder.setObjectName('homeRow')
            line = QHBoxLayout(holder)
            line.setContentsMargins(0, 0, 0, 0)
            line.addWidget(FinanceIcon(row['type'] == '收入'))
            details = QVBoxLayout()
            details.setSpacing(0)
            description = QLabel(row['note'] or row['category'])
            description.setToolTip(description.text())
            details.addWidget(description)
            date_label = QLabel(row['date'][5:].replace('-', '月') + '日')
            date_label.setObjectName('muted')
            details.addWidget(date_label)
            line.addLayout(details, 1)
            amount = QLabel(('＋¥ ' if row['type'] == '收入' else '−¥ ') + home_money(row['amount']))
            amount.setObjectName('incomeValue' if row['type'] == '收入' else 'expenseValue')
            line.addWidget(amount)
            self.recent_transactions.addWidget(holder)

    def make_list(self, table):
        tasks = table == 'tasks'
        layout = self.new_page('待办日程' if tasks else '收支记录')
        controls = QHBoxLayout()
        search = QLineEdit()
        search.setPlaceholderText('搜索标题' if tasks else '搜索分类或备注')
        controls.addWidget(search)
        state = QComboBox()
        state.addItems(['全部', '未完成', '已完成'] if tasks else ['全部', '收入', '支出'])
        state.setFixedWidth(105)
        controls.addWidget(state)
        if tasks:
            def optional_date(label):
                field = QDateEdit()
                field.setCalendarPopup(True)
                field.setAlignment(Qt.AlignmentFlag.AlignLeft)
                field.setDisplayFormat('yyyy-MM-dd')
                field.setMinimumDate(QDate(1752, 9, 14))
                field.setSpecialValueText(('开始' if label == '起始日期' else '结束') + '：不限')
                field.setDate(field.minimumDate())
                field.setAccessibleName(label)
                field.setFixedWidth(155)
                return field
            start_date = optional_date('起始日期')
            end_date = optional_date('结束日期')
            controls.addWidget(start_date)
            controls.addWidget(end_date)
            self.filters[table] = (search, state, start_date, end_date)
        else:
            period = QLineEdit()
            period.setPlaceholderText('月份 YYYY-MM（可空）')
            period.setFixedWidth(165)
            period.setText(date.today().strftime('%Y-%m'))
            controls.addWidget(period)
            self.category_filter = QComboBox()
            self.category_filter.addItem('全部分类')
            self.category_filter.setAccessibleName('收支分类')
            controls.addWidget(self.category_filter)
            self.category_filter.currentIndexChanged.connect(lambda: self.refresh_table('transactions'))
            self.filters[table] = (search, state, period)
        query = QPushButton('筛选')
        query.clicked.connect(lambda: self.refresh_table(table, show_errors=True))
        controls.addWidget(query)
        reset = QPushButton('重置')
        reset.clicked.connect(lambda: self.reset_filters(table))
        controls.addWidget(reset)
        layout.addLayout(controls)
        if not tasks:
            metric_row = QHBoxLayout()
            self.money_metrics = []
            for title in ('当前筛选 · 收入', '当前筛选 · 支出', '当前筛选 · 结余', '当前筛选 · 笔数'):
                metric, box = self.card()
                caption = QLabel(title)
                caption.setObjectName('muted')
                value = QLabel('0')
                value.setObjectName('metric')
                box.addWidget(caption)
                box.addWidget(value)
                self.money_metrics.append(value)
                metric_row.addWidget(metric)
            layout.addLayout(metric_row)
        list_card, list_layout = self.card('待办列表' if tasks else '收支记录')
        actions = QHBoxLayout()
        self.row_actions[table] = []
        for text, action in [('新建', lambda: self.edit(table)), ('编辑', lambda: self.edit(table, True)),
                             ('删除', lambda: self.delete(table))]:
            button = QPushButton(text)
            if text == '新建':
                button.setObjectName('primary')
            button.clicked.connect(action)
            if text in ('编辑', '删除'):
                button.setEnabled(False)
                self.row_actions[table].append(button)
            actions.addWidget(button)
        if tasks:
            toggle = QPushButton('完成 / 撤销')
            toggle.clicked.connect(self.toggle)
            toggle.setEnabled(False)
            self.row_actions[table].append(toggle)
            actions.addWidget(toggle)
        actions.addStretch()
        list_layout.addLayout(actions)
        grid = QTableWidget(0, 6 if tasks else 5)
        grid.setHorizontalHeaderLabels(['标题', '截止日期', '分类', '优先级', '状态', '备注'] if tasks else
                                       ['日期', '类型', '分类', '金额（元）', '备注'])
        grid.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        grid.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        grid.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        grid.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.horizontalHeader().setStretchLastSection(True)
        grid.cellDoubleClicked.connect(lambda r, c: self.edit(table, True))
        grid.verticalHeader().setVisible(False)
        grid.verticalHeader().setDefaultSectionSize(42)
        grid.setAlternatingRowColors(True)
        grid.itemSelectionChanged.connect(lambda t=table: self.update_row_actions(t))
        stack = QStackedWidget()
        blank = QWidget()
        blank_layout = QVBoxLayout(blank)
        blank_layout.addStretch()
        blank_label = QLabel('')
        blank_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        blank_layout.addWidget(blank_label)
        blank_button = QPushButton('＋ 新建待办' if tasks else '＋ 记一笔')
        blank_button.setObjectName('primary')
        blank_button.clicked.connect(lambda checked=False, t=table: self.edit(t))
        blank_layout.addWidget(blank_button, 0, Qt.AlignmentFlag.AlignHCenter)
        blank_layout.addStretch()
        stack.addWidget(blank)
        stack.addWidget(grid)
        list_layout.addWidget(stack)
        self.empty_states[table] = (stack, blank_label, blank_button)
        if tasks:
            layout.addWidget(list_card, 1)
        else:
            panel = QHBoxLayout()
            panel.addWidget(list_card, 3)
            chart, chart_layout = self.card('支出分类 · 当前筛选')
            self.category_card = chart
            self.category_summary = QLabel('当前筛选无支出')
            self.category_summary.setWordWrap(True)
            chart_layout.addWidget(self.category_summary)
            self.pie_figure = Figure(figsize=(3, 2.5), layout='tight', facecolor='white')
            self.pie_canvas = FigureCanvasQTAgg(self.pie_figure)
            self.pie_canvas.setMinimumHeight(180)
            chart_layout.addWidget(self.pie_canvas)
            chart_layout.addStretch()
            report = QPushButton('导出所选月份月报')
            report.clicked.connect(self.month_report)
            chart_layout.addWidget(report)
            panel.addWidget(chart, 2, Qt.AlignmentFlag.AlignTop)
            layout.addLayout(panel, 1)
        self.tables[table] = grid

    def make_data(self):
        layout = self.new_page('数据中心')
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        tiles = QGridLayout(container)
        tiles.setContentsMargins(0, 0, 0, 0)
        tiles.setSpacing(14)
        groups = [
            ('导入数据', '选择数据类型和格式，预览后确认导入；无效记录不会部分写入。', 'import'),
            ('导出数据', '选择数据类型和格式，可导出全部或当前筛选记录。', 'export'),
            ('备份当前账号', '创建业务数据快照；备份不包含账号和密码。', self.backup),
            ('收支月报', '按类型和分类汇总所选月份全部收支。', self.month_report),
            ('恢复数据', '恢复功能正在开发，暂未开放。', None),
        ]
        for index, (title, description, action) in enumerate(groups):
            frame, box = self.card(title)
            desc = QLabel(description)
            desc.setObjectName('muted')
            desc.setWordWrap(True)
            box.addWidget(desc)
            if action in ('import', 'export'):
                choices = QHBoxLayout()
                kind = QComboBox()
                kind.addItem('待办', 'tasks')
                kind.addItem('收支', 'transactions')
                kind.setAccessibleName(title + '类型')
                fmt = QComboBox()
                fmt.addItems(['CSV', 'Excel'])
                fmt.setAccessibleName(title + '格式')
                choices.addWidget(kind)
                choices.addWidget(fmt)
                box.addLayout(choices)
                button = QPushButton('选择文件' if action == 'import' else '选择导出范围')
                button.clicked.connect(lambda checked=False, a=action, k=kind, f=fmt:
                                       self.exchange_action(a, k.currentData(), f.currentText()))
                box.addWidget(button)
            elif action:
                button = QPushButton('创建备份' if title == '备份当前账号' else '选择月份并导出')
                button.clicked.connect(action)
                box.addWidget(button)
            box.addStretch()
            tiles.addWidget(frame, index // 2, index % 2)
        scroll.setWidget(container)
        layout.addWidget(scroll)

    def exchange_action(self, action, table, fmt):
        handlers = {
            ('import', 'CSV'): self.csv_import,
            ('import', 'Excel'): self.excel_import,
            ('export', 'CSV'): self.csv_export,
            ('export', 'Excel'): self.excel_export,
        }
        handlers[(action, fmt)](table)

    def make_settings(self, path):
        layout = self.new_page('设置')
        columns = QHBoxLayout()
        left = QVBoxLayout()
        account, box = self.card('当前账号')
        box.addWidget(QLabel(self.username + '　·　本地账号'))
        location = QLabel('业务数据库保存在本机')
        location.setObjectName('muted')
        location.setToolTip(str(path))
        box.addWidget(location)
        show_path = QPushButton('查看数据库位置')
        show_path.clicked.connect(lambda: QMessageBox.information(self, '数据库位置', str(path)))
        box.addWidget(show_path)
        logout = QPushButton('退出登录')
        logout.clicked.connect(self.logout)
        box.addWidget(logout)
        left.addWidget(account)
        reminder, box = self.card('提醒说明')
        notice = QLabel('程序运行期间检查到期和逾期待办；关闭程序后不进行后台提醒，重新启动后可能再次提醒。')
        notice.setObjectName('notice')
        notice.setWordWrap(True)
        box.addWidget(notice)
        left.addWidget(reminder)
        left.addStretch()
        columns.addLayout(left, 1)
        right = QVBoxLayout()
        privacy, box = self.card('数据与隐私')
        text = QLabel('账号和业务数据保存在本机。数据库文件未加密。')
        text.setWordWrap(True)
        box.addWidget(text)
        button = QPushButton('前往数据中心')
        button.clicked.connect(lambda: self.navigate(3))
        box.addWidget(button)
        right.addWidget(privacy)
        about, box = self.card('关于拾光')
        box.addWidget(QLabel('拾光 ShiGuang V2 · 开发版'))
        info = QLabel('Python 3.13 / PyQt6 / SQLite')
        info.setObjectName('muted')
        box.addWidget(info)
        right.addWidget(about)
        right.addStretch()
        columns.addLayout(right, 1)
        layout.addLayout(columns)
        layout.addStretch()

    def navigate(self, index):
        self.refresh_all()
        self.content_layout.setContentsMargins(24 if index == 0 else 36, 30, 24 if index == 0 else 36, 22)
        self.pages.setCurrentIndex(index)
        self.dawn_content.update()
        titles = ('首页', '待办', '记账', '数据中心', '设置')
        subtitles = (self.home_subtitle(), '记录要做的事，按自己的节奏完成',
                     '看见收支，让每一笔都有迹可循', '导入、导出与安全备份', '管理账号和使用偏好')
        self.page_title.setText(titles[index])
        self.page_subtitle.setText(subtitles[index])
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)

    @staticmethod
    def home_subtitle():
        today = date.today()
        return f'<b>{today.year}年{today.month}月{today.day}日</b>　 |　 不用一次做完，先做好眼前这一件。'

    def open_metric(self, index):
        today = QDate.currentDate()
        if index < 2:
            search, state, start, end = self.filters['tasks']
            search.clear()
            state.setCurrentText('已完成' if index == 1 else '全部')
            start.setDate(today)
            end.setDate(today)
            self.navigate(1)
        else:
            search, state, period = self.filters['transactions']
            search.clear()
            state.setCurrentText('收入' if index == 2 else '支出')
            period.setText(today.toString('yyyy-MM'))
            self.category_filter.setCurrentIndex(0)
            self.navigate(2)

    def selected(self, table):
        grid = self.tables[table]
        index = grid.currentRow()
        if index < 0:
            QMessageBox.information(self, '提示', '请先选择一条记录。')
            return None
        row_id = grid.item(index, 0).data(Qt.ItemDataRole.UserRole)
        return next((r for r in self.repo.list(table) if r['id'] == row_id), None)

    def edit(self, table, editing=False):
        row = self.selected(table) if editing else None
        if editing and row is None:
            return
        dialog = RecordDialog(table, row, self)
        while dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                if row:
                    self.business.update(table, row['id'], dialog.values())
                else:
                    self.business.add_many(table, [dialog.values()])
                self.refresh_all()
                self.statusBar().showMessage(('修改' if row else '新增') + ('待办' if table == 'tasks' else '收支') + '成功', 4000)
                break
            except (ValueError, sqlite3.Error) as exc:
                QMessageBox.warning(self, '无法保存', str(exc))

    def delete(self, table):
        row = self.selected(table)
        if row and DeleteDialog(table, row, self).exec() == QDialog.DialogCode.Accepted:
            try:
                self.repo.delete(table, row['id'])
                self.refresh_all()
            except (ValueError, sqlite3.Error) as exc:
                QMessageBox.warning(self, '删除失败', str(exc))

    def toggle(self):
        row = self.selected('tasks')
        if row:
            values = [row[k] for k in ('title', 'due_date', 'category', 'priority', 'done', 'note')]
            values[4] = 1 - values[4]
            try:
                self.business.update('tasks', row['id'], values)
                self.refresh_all()
            except (ValueError, sqlite3.Error) as exc:
                QMessageBox.warning(self, '操作失败', str(exc))

    def reset_filters(self, table):
        search, state, *period = self.filters[table]
        search.clear()
        state.setCurrentIndex(0)
        if table == 'tasks':
            for field in period:
                field.setDate(field.minimumDate())
        else:
            period[0].setText(date.today().strftime('%Y-%m'))
            self.category_filter.setCurrentIndex(0)
        self.refresh_table(table)

    def update_row_actions(self, table):
        grid = self.tables.get(table)
        selected = bool(grid and grid.selectionModel().hasSelection())
        for button in self.row_actions[table]:
            button.setEnabled(selected)

    def refresh_table(self, table, show_errors=False):
        search, state, *period = self.filters[table]
        term, status = search.text().strip(), state.currentText()
        all_rows = self.repo.list(table)
        rows = all_rows
        if table == 'tasks':
            start, end = (field.date().toString('yyyy-MM-dd') if field.date() != field.minimumDate() else ''
                          for field in period)
            if start and end and start > end:
                if show_errors:
                    QMessageBox.warning(self, '日期范围错误', '起始日期不能晚于结束日期。')
                return False
            rows = [r for r in rows if term in r['title'] and (not start or r['due_date'] >= start)
                    and (not end or r['due_date'] <= end)
                    and (status == '全部' or r['done'] == (status == '已完成'))]
            keys = ('title', 'due_date', 'category', 'priority', 'done', 'note')
        else:
            time = period[0].text().strip()
            if time and not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', time):
                if show_errors:
                    QMessageBox.warning(self, '月份格式错误', '请输入 YYYY-MM 格式的有效月份，或留空查看全部。')
                return False
            selected_category = self.category_filter.currentText()
            categories = sorted({r['category'] for r in all_rows})
            self.category_filter.blockSignals(True)
            self.category_filter.clear()
            self.category_filter.addItems(['全部分类'] + categories)
            self.category_filter.setCurrentText(selected_category if selected_category in categories else '全部分类')
            self.category_filter.blockSignals(False)
            category = self.category_filter.currentText()
            rows = [r for r in rows if (term in r['category'] or term in r['note'])
                    and (not time or r['date'].startswith(time)) and (status == '全部' or r['type'] == status)
                    and (category == '全部分类' or r['category'] == category)]
            keys = ('date', 'type', 'category', 'amount', 'note')
        if table == 'transactions':
            income = sum(r['amount'] for r in rows if r['type'] == '收入')
            expense = sum(r['amount'] for r in rows if r['type'] == '支出')
            values = (f'¥ {money(income)}', f'¥ {money(expense)}',
                      f'¥ {money(income - expense)}', f'{len(rows)} 笔')
            for label, value in zip(self.money_metrics, values):
                label.setText(value)
            groups = {}
            for row in rows:
                if row['type'] == '支出':
                    groups[row['category']] = groups.get(row['category'], 0) + row['amount']
            self.category_summary.setText('\n'.join(
                f'{category}    ¥ {money(amount)}' for category, amount in sorted(groups.items())
            ) or '当前筛选无支出')
            self.pie_canvas.setVisible(bool(groups))
            self.category_card.setMaximumHeight(16777215 if groups else 220)
            self.pie_figure.clear()
            if groups:
                ax = self.pie_figure.add_subplot(111)
                ax.pie(list(groups.values()), labels=list(groups), autopct='%1.0f%%',
                       textprops={'fontproperties': chart_font(), 'fontsize': 10})
                self.pie_canvas.draw()
        if not hasattr(self, 'filtered_rows'):
            self.filtered_rows = {}
        self.filtered_rows[table] = rows
        stack, label, blank_button = self.empty_states[table]
        stack.setCurrentIndex(1 if rows else 0)
        label.setText('没有符合条件的记录' if all_rows else
                       ('还没有待办事项' if table == 'tasks' else '还没有收支记录'))
        blank_button.setText('重置筛选' if all_rows else ('＋ 新建待办' if table == 'tasks' else '＋ 记一笔'))
        try:
            blank_button.clicked.disconnect()
        except TypeError:
            pass
        blank_button.clicked.connect(lambda checked=False, t=table, reset=bool(all_rows):
                                     self.reset_filters(t) if reset else self.edit(t))
        grid = self.tables[table]
        grid.clearSelection()
        grid.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, key in enumerate(keys):
                value = row[key]
                if key == 'done':
                    value = '已完成' if value else '未完成'
                if key == 'amount':
                    value = money(value)
                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, row['id'])
                grid.setItem(i, j, item)
        grid.resizeColumnsToContents()
        self.update_row_actions(table)
        return True

    def refresh_all(self):
        self.refresh_table('tasks')
        self.refresh_table('transactions')
        today = date.today().isoformat()
        tasks = self.repo.list('tasks')
        monthly = [r for r in self.repo.list('transactions') if r['date'].startswith(today[:7])]
        income = sum(r['amount'] for r in monthly if r['type'] == '收入')
        expense = sum(r['amount'] for r in monthly if r['type'] == '支出')
        metric_data = (f"{sum(r['due_date'] == today for r in tasks)} 项",
                       f"{sum(r['due_date'] == today and r['done'] for r in tasks)} 项",
                       f'¥ {home_money(income)}', f'¥ {home_money(expense)}')
        for label, value in zip(self.metric_values, metric_data):
            label.setText(value)
        self.refresh_home_timeline(tasks, today)
        self.refresh_home_finance(self.repo.list('transactions'), income, expense)

    def reminders(self):
        if not self.isVisible():
            return
        today = date.today().isoformat()
        rows = [r for r in self.repo.list('tasks') if not r['done'] and r['due_date'] <= today
                and (today, r['id']) not in self.reminded]
        if rows:
            self.reminded.update((today, r['id']) for r in rows)
            QMessageBox.information(self, '待办提醒', '\n'.join(f"{r['due_date']}  {r['title']}" for r in rows[:10]))

    def safe_destination(self, filename):
        path = Path(filename).resolve()
        data_dir = services.DATA.resolve()
        if path == data_dir or data_dir in path.parents:
            raise ValueError('不能写入程序数据目录，请选择其他位置。')
        if path.exists():
            raise ValueError('目标文件已存在，请选择新的文件名。')
        return path

    def confirm_import(self, table, rows):
        columns = self.repo.columns(table)
        preview = '\n'.join(' | '.join(str(value) for value in row) for row in rows[:10])
        message = QMessageBox(self)
        message.setWindowTitle('导入预览')
        message.setText(f'校验通过 {len(rows)} 条，将追加到当前账号。重复导入会产生重复记录。')
        message.setInformativeText('预览前 10 条：\n' + ' | '.join(columns) + '\n' + (preview or '无记录'))
        message.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        message.setDefaultButton(QMessageBox.StandardButton.No)
        return bool(rows) and message.exec() == QMessageBox.StandardButton.Yes

    def export_rows(self, table):
        scope, ok = QInputDialog.getItem(self, '选择导出范围', '导出当前账号的数据：',
                                         ['全部记录', '当前筛选结果'], 0, False)
        if not ok:
            return None
        if scope == '当前筛选结果':
            if not self.refresh_table(table, show_errors=True):
                return None
            return self.filtered_rows.get(table, [])
        return self.repo.list(table)

    def csv_import(self, table):
        filename, _ = QFileDialog.getOpenFileName(self, '选择 CSV 文件', '', 'CSV 文件 (*.csv)')
        if not filename:
            return
        try:
            columns = self.repo.columns(table)
            rows = []
            with open(filename, encoding='utf-8-sig', newline='') as source:
                reader = csv.DictReader(source)
                if not reader.fieldnames or not set(columns).issubset(reader.fieldnames):
                    raise ValueError('表头不完整：' + ', '.join(columns))
                for line, row in enumerate(reader, 2):
                    values = [row.get(c) or '' for c in columns]
                    if not any(values):
                        continue
                    from shiguang.business import validate_task, validate_transaction
                    try:
                        (validate_task if table == 'tasks' else validate_transaction)(values)
                    except ValueError as exc:
                        raise ValueError(f'第 {line} 行：{exc}') from exc
                    rows.append(values)
            if not self.confirm_import(table, rows):
                return
            self.business.add_many(table, rows)
            self.refresh_all()
            QMessageBox.information(self, '导入完成', f'已新增 {len(rows)} 条。')
        except (OSError, UnicodeError, csv.Error, ValueError, sqlite3.Error) as exc:
            QMessageBox.warning(self, '导入失败', str(exc))

    def csv_export(self, table):
        filename, _ = QFileDialog.getSaveFileName(self, '导出 CSV', '', 'CSV 文件 (*.csv)')
        if not filename:
            return
        try:
            path = self.safe_destination(filename)
            columns = self.repo.columns(table)
            rows = self.export_rows(table)
            if rows is None:
                return
            with path.open('x', encoding='utf-8-sig', newline='') as target:
                writer = csv.writer(target)
                writer.writerow(columns)
                for row in rows:
                    values = [row[c] for c in columns]
                    if table == 'transactions':
                        values[3] = money(values[3])
                    writer.writerow(values)
            QMessageBox.information(self, '导出完成', f'已导出 {len(rows)} 条。')
        except (OSError, ValueError, sqlite3.Error) as exc:
            QMessageBox.warning(self, '导出失败', str(exc))

    def excel_import(self, table):
        from shiguang.exchange import read_workbook
        filename, _ = QFileDialog.getOpenFileName(self, '选择 Excel 文件', '', 'Excel 工作簿 (*.xlsx)')
        if not filename:
            return
        try:
            rows = read_workbook(filename, self.repo.columns(table), table)
            if not self.confirm_import(table, rows):
                return
            self.business.add_many(table, rows)
            self.refresh_all()
            QMessageBox.information(self, '导入完成', f'已新增 {len(rows)} 条。')
        except Exception as exc:  # noqa: BLE001 - file boundary reports parser and filesystem errors
            QMessageBox.warning(self, '导入失败', str(exc))

    def excel_export(self, table):
        from shiguang.exchange import write_workbook
        filename, _ = QFileDialog.getSaveFileName(self, '导出 Excel', '', 'Excel 工作簿 (*.xlsx)')
        if not filename:
            return
        try:
            path = self.safe_destination(filename)
            columns = self.repo.columns(table)
            source_rows = self.export_rows(table)
            if source_rows is None:
                return
            rows = []
            for row in source_rows:
                values = [row[c] for c in columns]
                if table == 'transactions':
                    values[3] = money(values[3])
                rows.append(values)
            write_workbook(path, columns, rows)
            QMessageBox.information(self, '导出完成', f'已导出 {len(rows)} 条。')
        except Exception as exc:  # noqa: BLE001 - file boundary reports parser and filesystem errors
            QMessageBox.warning(self, '导出失败', str(exc))

    def month_report(self):
        from shiguang.exchange import write_workbook
        initial = self.filters['transactions'][2].text().strip() or date.today().strftime('%Y-%m')
        month, ok = QInputDialog.getText(self, '选择月报月份', '请输入月份（YYYY-MM）：', text=initial)
        if not ok:
            return
        month = month.strip()
        if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', month):
            QMessageBox.warning(self, '月份格式错误', '请输入 YYYY-MM 格式的有效月份。')
            return
        if QMessageBox.question(self, '确认月报', f'导出 {month} 全部分类的收支汇总？') != QMessageBox.StandardButton.Yes:
            return
        filename, _ = QFileDialog.getSaveFileName(self, '导出月报', '', 'Excel 工作簿 (*.xlsx)')
        if not filename:
            return
        try:
            path = self.safe_destination(filename)
            totals = {}
            for row in self.repo.list('transactions'):
                if row['date'].startswith(month):
                    key = (row['type'], row['category'])
                    count, amount = totals.get(key, (0, 0))
                    totals[key] = (count + 1, amount + row['amount'])
            rows = [(month, kind, category, count, money(amount))
                    for (kind, category), (count, amount) in sorted(totals.items())]
            write_workbook(path, ('月份', '类型', '分类', '笔数', '金额（元）'), rows)
            QMessageBox.information(self, '导出完成', '月报已导出。')
        except Exception as exc:  # noqa: BLE001 - file boundary reports parser and filesystem errors
            QMessageBox.warning(self, '导出失败', str(exc))

    def backup(self):
        filename, _ = QFileDialog.getSaveFileName(self, '备份当前账号', '', 'SQLite 数据库 (*.db)')
        if not filename:
            return
        try:
            path = self.safe_destination(filename)
            # Exclusive creation prevents replacing an existing file.
            with path.open('xb'):
                pass
            try:
                services.backup_database(self.repo.db, path)
                with sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True) as check:
                    if check.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                        raise ValueError('备份完整性检查失败')
            except Exception:
                path.unlink(missing_ok=True)
                raise
            QMessageBox.information(self, '备份完成', '业务数据已备份；账号和密码不包含在备份中。')
        except (OSError, ValueError, sqlite3.Error) as exc:
            QMessageBox.warning(self, '备份失败', str(exc))

    def logout(self):
        self.close()
        self.setProperty('logout', True)

    def closeEvent(self, event):
        self._closing = True
        self.timer.stop()
        self.repo.close()
        super().closeEvent(event)


def run():
    app = QApplication(sys.argv)
    while True:
        login = Login()
        if login.exec() != QDialog.DialogCode.Accepted:
            break
        window = MainWindow(login.username, services.user_db(login.username))
        window.show()
        app.exec()
        if not window.property('logout'):
            break
    return 0


if __name__ == '__main__':
    sys.exit(run())
