"""V2 界面骨架；数据功能接入前仅作为开发预览。"""
import os
import sys

os.environ['QT_API'] = 'pyqt6'

from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


class PreviewWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('拾光 V2 · 界面开发预览')
        self.resize(1280, 800)
        self.setMinimumSize(960, 640)
        self.pages = QStackedWidget()
        central = QWidget()
        layout = QHBoxLayout(central)
        navigation = QVBoxLayout()
        navigation.addWidget(QLabel('拾光  /  开发预览'))
        self.buttons = []
        for index, name in enumerate(('首页', '待办', '记账', '数据中心', '设置')):
            button = QPushButton(name)
            button.clicked.connect(lambda checked=False, i=index: self.pages.setCurrentIndex(i))
            navigation.addWidget(button)
            self.buttons.append(button)
            page = QWidget()
            content = QVBoxLayout(page)
            title = QLabel(name)
            title.setObjectName('title')
            content.addWidget(title)
            content.addWidget(QLabel('页面正在开发，当前预览不连接账号或业务数据。'))
            content.addStretch()
            self.pages.addWidget(page)
        navigation.addStretch()
        layout.addLayout(navigation, 1)
        layout.addWidget(self.pages, 5)
        self.setCentralWidget(central)
        self.setStyleSheet('''
            QWidget { background: #f4f7fb; color: #263d55; font: 14px "Microsoft YaHei"; }
            QPushButton { background: white; border: 1px solid #d9e4ef; border-radius: 8px;
                          text-align: left; padding: 12px; }
            QPushButton:hover, QPushButton:focus { background: #dcecf8; }
            QLabel#title { font-size: 26px; font-weight: bold; padding: 12px 0; }
        ''')


def main():
    app = QApplication(sys.argv)
    window = PreviewWindow()
    window.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
