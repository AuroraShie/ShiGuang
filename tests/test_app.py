from PyQt6.QtWidgets import QDialog

from shiguang import services
from shiguang.app import MainWindow, RecordDialog


def test_top_blank_area_toggles_window_size(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import QPoint, Qt

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('drag', services.user_db('drag'))
    qtbot.addWidget(window)
    window.show()
    qtbot.mouseDClick(window.centralWidget(), Qt.MouseButton.LeftButton, pos=QPoint(400, 12))
    assert window.isMaximized()
    qtbot.mouseDClick(window.centralWidget(), Qt.MouseButton.LeftButton, pos=QPoint(400, 12))
    assert not window.isMaximized()
    window.close()


def test_main_window_has_smooth_corners_and_opaque_maximized_edges(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import Qt

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('frame', services.user_db('frame'))
    qtbot.addWidget(window)
    window.show()
    qtbot.wait(100)
    image = window.grab().toImage()
    width, height = image.width(), image.height()
    corners = [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]
    assert all(image.pixelColor(x, y).alpha() == 0 for x, y in corners)
    for left, top in ((0, 0), (width - 25, 0), (0, height - 25), (width - 25, height - 25)):
        assert any(0 < image.pixelColor(x, y).alpha() < 255
                   for x in range(left, left + 25) for y in range(top, top + 25))
    assert window.window_outline.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    window.showMaximized()
    qtbot.wait(100)
    image = window.grab().toImage()
    width, height = image.width(), image.height()
    assert all(image.pixelColor(x, y).alpha() == 255
               for x, y in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)))
    window.close()


def test_home_dates_align_across_groups_and_window_sizes(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import QDate, QPoint, Qt
    from PyQt6.QtWidgets import QLabel

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('alignment', services.user_db('alignment'))
    qtbot.addWidget(window)
    today = QDate.currentDate()
    window.business.add_many('tasks', [
        [title, today.addDays(offset).toString('yyyy-MM-dd'), '学习', '中', '0', '']
        for title, offset in [('单条', -1), ('长标题' * 30, 0), ('第二条', 0), ('未来', 1)]
    ])
    window.resize(1140, 740)
    window.show()
    window.refresh_all()
    qtbot.wait(100)

    def date_edges():
        labels = [label for label in window.findChildren(QLabel, 'homeTaskDate') if label.isVisible()]
        assert all(label.width() == 72 and label.alignment() & Qt.AlignmentFlag.AlignRight for label in labels)
        return sorted(label.mapTo(window, QPoint(label.width(), 0)).x() for label in labels)

    wide = date_edges()
    assert len(wide) == 4 and wide[0] == wide[1] == wide[2] and wide[3] > wide[2]
    window.resize(960, 640)
    qtbot.wait(100)
    narrow = date_edges()
    assert len(narrow) == 4 and len(set(narrow)) == 1
    window.close()


def test_home_task_preview_resizes_and_opens_all(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import QDate
    from PyQt6.QtWidgets import QCheckBox, QPushButton

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('preview', services.user_db('preview'))
    qtbot.addWidget(window)
    window.resize(1140, 740)
    window.show()
    today = QDate.currentDate().toString('yyyy-MM-dd')
    title = '很长的待办标题' * 15
    window.business.add_many('tasks', [[f'{title}{i}', today, '学习', '中', '0', ''] for i in range(6)])
    window.refresh_all()
    qtbot.wait(100)
    boxes = [b for b in window.findChildren(QCheckBox, 'homeTask') if b.isVisible()]
    assert len(boxes) == 4
    assert boxes[0].text().endswith('…')
    assert boxes[0].toolTip().startswith(title)
    assert len({b.mapTo(window, b.rect().topLeft()).x() for b in boxes}) == 2
    window.resize(960, 640)
    qtbot.wait(100)
    boxes = [b for b in window.findChildren(QCheckBox, 'homeTask') if b.isVisible()]
    assert len(boxes) == 2
    more = next(b for b in window.findChildren(QPushButton, 'link')
                if b.isVisible() and b.text() == '还有 4 项')
    more.click()
    assert window.pages.currentIndex() == 1
    assert window.tables['tasks'].rowCount() == 6
    window.close()


def test_home_task_completion_updates_metrics(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import QDate, QPoint, Qt
    from PyQt6.QtWidgets import QCheckBox

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('timeline', services.user_db('timeline'))
    qtbot.addWidget(window)
    window.show()
    today = QDate.currentDate().toString('yyyy-MM-dd')
    window.business.add_many('tasks', [['测试待办', today, '学习', '中', '0', '']])
    window.refresh_all()
    qtbot.wait(50)
    checkbox = next(box for box in window.findChildren(QCheckBox, 'homeTask')
                    if box.text() == '测试待办' and box.isVisible())
    qtbot.mouseClick(checkbox, Qt.MouseButton.LeftButton, pos=QPoint(8, checkbox.height() // 2))
    qtbot.waitUntil(lambda: window.repo.list('tasks')[0]['done'] == 1)
    qtbot.waitUntil(lambda: window.metric_values[1].text() == '1 项')
    window.close()


def test_main_window_persistence_and_account_isolation(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(services, 'DATA', tmp_path)
    first = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(first)
    first.business.add_many('tasks', [['任务', '2026-12-04', '学习', '中', '0', '']])
    first.business.add_many('transactions', [['2026-12-04', '收入', '工资', '0.10', '']])
    first.refresh_all()
    assert first.tables['tasks'].rowCount() == 1
    assert first.tables['transactions'].rowCount() == 1
    first.close()
    second = MainWindow('b', services.user_db('b'))
    qtbot.addWidget(second)
    assert second.tables['tasks'].rowCount() == 0
    second.close()
    reopened = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(reopened)
    assert reopened.tables['tasks'].rowCount() == 1
    assert reopened.repo.list('transactions')[0]['amount'] == 10
    reopened.close()


def test_dialog_validation_preserves_input(qtbot):
    dialog = RecordDialog('tasks')
    qtbot.addWidget(dialog)
    dialog.inputs[0].setText('example')
    assert dialog.values()[0] == 'example'
    assert dialog.result() == QDialog.DialogCode.Rejected


def test_protected_paths(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(services, 'DATA', tmp_path / 'data')
    services.DATA.mkdir()
    window = MainWindow('test', services.user_db('test'))
    qtbot.addWidget(window)
    import pytest
    with pytest.raises(ValueError):
        window.safe_destination(services.DATA / 'accounts.db')
    existing = tmp_path / 'existing.csv'
    existing.write_text('safe', encoding='utf-8')
    with pytest.raises(ValueError):
        window.safe_destination(existing)
    assert existing.read_text(encoding='utf-8') == 'safe'
    window.close()


def test_csv_import_error_does_not_write(qtbot, tmp_path, monkeypatch):
    import csv

    from PyQt6.QtWidgets import QFileDialog, QMessageBox

    from shiguang.business import TASK_COLUMNS

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    filename = tmp_path / 'source.csv'
    with filename.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(TASK_COLUMNS)
        writer.writerow(['one', '2026-12-04', '学习', '中', '0', ''])
        writer.writerow(['bad', 'x', '学习', '中', '0', ''])
    errors = []
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *a: (str(filename), ''))
    monkeypatch.setattr(QMessageBox, 'warning', lambda *a: errors.append(a[2]))
    window.csv_import('tasks')
    assert '第 3 行' in errors[0]
    assert window.repo.list('tasks') == []
    window.close()


def test_navigation_and_login_view(qtbot, tmp_path, monkeypatch):
    from shiguang.app import Login

    monkeypatch.setattr(services, 'DATA', tmp_path)
    login = Login()
    qtbot.addWidget(login)
    assert not login.name.text()
    assert login.confirm.isHidden()
    login.switch_auth()
    assert not login.confirm.isHidden()
    assert login.auth_title.text() == '创建账号'
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    window.resize(960, 640)
    window.show()
    window.navigate(3)
    assert window.page_title.text() == '数据中心'
    assert window.nav_buttons[3].isChecked()
    assert not window.nav_buttons[0].isChecked()
    assert window.size().width() == 960
    window.close()


def test_empty_states_selection_and_date_range(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import QDate
    from PyQt6.QtWidgets import QMessageBox

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    assert window.balance_value.text() == '¥ 0.00'
    assert window.empty_states['tasks'][1].text() == '还没有待办事项'
    assert window.empty_states['transactions'][1].text() == '还没有收支记录'
    assert all(not button.isEnabled() for button in window.row_actions['tasks'])
    window.business.add_many('tasks', [
        ['a', '2026-12-01', '学习', '中', '0', ''],
        ['b', '2026-12-08', '学习', '中', '0', ''],
        ['c', '2026-12-31', '学习', '中', '0', ''],
    ])
    _, _, start, end = window.filters['tasks']
    start.setDate(QDate(2026, 12, 1))
    end.setDate(QDate(2026, 12, 8))
    window.refresh_table('tasks')
    assert window.tables['tasks'].rowCount() == 2
    window.tables['tasks'].selectRow(0)
    assert all(button.isEnabled() for button in window.row_actions['tasks'])
    errors = []
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: errors.append(args[2]))
    start.setDate(QDate(2026, 12, 10))
    window.refresh_table('tasks', show_errors=True)
    assert errors and window.tables['tasks'].rowCount() == 2
    window.reset_filters('tasks')
    assert window.tables['tasks'].rowCount() == 3
    assert all(not button.isEnabled() for button in window.row_actions['tasks'])
    window.close()


def test_home_balance_and_category_chart(qtbot, tmp_path, monkeypatch):
    from datetime import date

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    window.business.add_many('transactions', [[date.today().isoformat(), '支出', '餐饮', '1.20', '']])
    window.refresh_all()
    assert window.balance_value.text() == '−¥ 1.20'
    assert window.category_summary.text() == '餐饮    ¥ 1.20'
    assert len(window.pie_figure.axes) == 1
    window.close()


def test_settings_long_path_does_not_force_horizontal_scroll(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(services, 'DATA', tmp_path)
    long_path = tmp_path / ('x' * 120 + '.db')
    window = MainWindow('test', long_path)
    qtbot.addWidget(window)
    window.resize(960, 640)
    window.show()
    window.navigate(4)
    qtbot.wait(100)
    assert window.pages.currentWidget().horizontalScrollBar().maximum() == 0
    window.close()


def test_metric_navigation_and_category_filter(qtbot, tmp_path, monkeypatch):
    from datetime import date

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    today = date.today().isoformat()
    window.business.add_many('tasks', [['待办', today, '学习', '中', '0', ''],
                                       ['完成', today, '学习', '中', '1', '']])
    window.business.add_many('transactions', [[today, '支出', '餐饮', '10', ''],
                                              [today, '支出', '交通', '5', ''],
                                              [today, '收入', '工资', '20', '']])
    window.open_metric(1)
    assert window.pages.currentIndex() == 1
    assert window.tables['tasks'].rowCount() == 1
    window.open_metric(3)
    assert window.pages.currentIndex() == 2
    assert window.tables['transactions'].rowCount() == 2
    window.category_filter.setCurrentText('餐饮')
    assert window.tables['transactions'].rowCount() == 1
    assert window.money_metrics[1].text() == '¥ 10.00'
    assert '餐饮' in window.category_summary.text()
    window.close()


def test_month_report_uses_selected_month_and_all_categories(qtbot, tmp_path, monkeypatch):
    from openpyxl import load_workbook
    from PyQt6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

    monkeypatch.setattr(services, 'DATA', tmp_path / 'data')
    services.DATA.mkdir()
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    window.business.add_many('transactions', [['2026-01-02', '支出', '餐饮', '10', ''],
                                              ['2026-01-03', '收入', '工资', '20', ''],
                                              ['2026-02-03', '收入', '工资', '30', '']])
    window.filters['transactions'][2].setText('2026-01')
    window.filters['transactions'][1].setCurrentText('支出')
    target = tmp_path / 'report.xlsx'
    monkeypatch.setattr(QInputDialog, 'getText', lambda *a, **kw: (kw['text'], True))
    monkeypatch.setattr(QMessageBox, 'question', lambda *a: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, 'information', lambda *a: None)
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *a: (str(target), ''))
    window.month_report()
    book = load_workbook(target)
    rows = list(book.active.values)
    assert len(rows) == 3
    assert {row[1] for row in rows[1:]} == {'收入', '支出'}
    assert all(row[0] == '2026-01' for row in rows[1:])
    book.close()
    window.close()


def test_registration_login_and_validation(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    from shiguang.app import Login

    monkeypatch.setattr(services, 'DATA', tmp_path)
    warnings = []
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: warnings.append(args[2]))
    monkeypatch.setattr(QMessageBox, 'information', lambda *args: None)
    dialog = Login()
    qtbot.addWidget(dialog)
    dialog.switch_auth()
    dialog.name.setText('tester')
    dialog.password.setText('secret1')
    dialog.confirm.setText('different')
    dialog.register()
    assert warnings and not services.authenticate('tester', 'secret1')
    dialog.confirm.setText('secret1')
    dialog.register()
    assert services.authenticate('tester', 'secret1')
    dialog.password.setText('incorrect')
    dialog.login()
    assert dialog.result() != QDialog.DialogCode.Accepted
    dialog.password.setText('secret1')
    dialog.login()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.username == 'tester'


def test_task_status_labels_preserve_database_values(qtbot):
    dialog = RecordDialog('tasks')
    qtbot.addWidget(dialog)
    assert dialog.inputs[4].currentText() == '未完成'
    assert dialog.values()[4] == '0'
    dialog.inputs[4].setCurrentText('已完成')
    assert dialog.values()[4] == '1'


def test_csv_filtered_export_and_import_round_trip(qtbot, tmp_path, monkeypatch):
    import csv

    from PyQt6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

    monkeypatch.setattr(services, 'DATA', tmp_path / 'data')
    services.DATA.mkdir()
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    window.business.add_many('tasks', [['first', '2026-12-04', 'Study', '中', '0', ''],
                                       ['second', '2026-12-04', 'Study', '中', '1', '']])
    window.filters['tasks'][1].setCurrentText('已完成')
    filename = tmp_path / 'filtered.csv'
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *a: (str(filename), ''))
    monkeypatch.setattr(QInputDialog, 'getItem', lambda *a: ('当前筛选结果', True))
    monkeypatch.setattr(QMessageBox, 'information', lambda *a: None)
    window.csv_export('tasks')
    with filename.open(encoding='utf-8-sig', newline='') as source:
        rows = list(csv.DictReader(source))
    assert [row['title'] for row in rows] == ['second']
    second = MainWindow('b', services.user_db('b'))
    qtbot.addWidget(second)
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *a: (str(filename), ''))
    monkeypatch.setattr(second, 'confirm_import', lambda table, rows: True)
    second.csv_import('tasks')
    assert [(row['title'], row['done']) for row in second.repo.list('tasks')] == [('second', 1)]
    window.close()
    second.close()


def test_registration_layout_and_headers(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import Qt

    from shiguang.app import Login

    monkeypatch.setattr(services, 'DATA', tmp_path)
    login = Login()
    qtbot.addWidget(login)
    login.switch_auth()
    login.show()
    qtbot.wait(50)
    for widget in (login.auth_button, login.switch_button, login.note):
        rect = widget.rect()
        bottom = widget.mapTo(login, rect.bottomRight())
        assert bottom.y() <= login.height()
        assert widget.height() >= widget.sizeHint().height()
    window = MainWindow('a', services.user_db('a'))
    qtbot.addWidget(window)
    assert window.tables['tasks'].horizontalHeader().defaultAlignment() & Qt.AlignmentFlag.AlignLeft
    assert window.filters['tasks'][2].alignment() & Qt.AlignmentFlag.AlignLeft
    window.close()


def test_exchange_controls_and_record_form(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QComboBox, QPushButton

    from shiguang.app import RecordDialog

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('test', services.user_db('test'))
    qtbot.addWidget(window)
    window.navigate(3)
    combos = window.pages.currentWidget().findChildren(QComboBox)
    kind = next(c for c in combos if c.accessibleName() == '导入数据类型')
    fmt = next(c for c in combos if c.accessibleName() == '导入数据格式')
    calls = []
    monkeypatch.setattr(window, 'excel_import', lambda table: calls.append(table))
    kind.setCurrentIndex(1)
    fmt.setCurrentText('Excel')
    buttons = window.pages.currentWidget().findChildren(QPushButton)
    next(b for b in buttons if b.text() == '选择文件').click()
    assert calls == ['transactions']
    dialog = RecordDialog('transactions')
    qtbot.addWidget(dialog)
    assert '两位小数' in dialog.inputs[3].placeholderText()
    assert any(button.text() == '保存' and button.objectName() == 'primary'
               for button in dialog.findChildren(QPushButton))
    assert window.category_card.maximumHeight() == 220
    window.close()


def test_delete_confirmation_is_safe_and_shows_record(qtbot, tmp_path, monkeypatch):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel, QPushButton

    from shiguang.app import DeleteDialog

    monkeypatch.setattr(services, 'DATA', tmp_path)
    window = MainWindow('test', services.user_db('test'))
    qtbot.addWidget(window)
    window.business.add_many('tasks', [['确认目标', '2026-12-08', '学习', '中', '0', '']])
    row = window.repo.list('tasks')[0]
    dialog = DeleteDialog('tasks', row, window)
    qtbot.addWidget(dialog)
    assert any('确认目标' in label.text() for label in dialog.findChildren(QLabel))
    cancel = next(button for button in dialog.findChildren(QPushButton) if button.text() == '取消')
    assert cancel.isDefault()
    dialog.show()
    qtbot.keyClick(dialog, Qt.Key.Key_Escape)
    assert dialog.result() == QDialog.DialogCode.Rejected
    assert len(window.repo.list('tasks')) == 1
    window.close()
