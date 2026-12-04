from datetime import datetime

import pytest
from openpyxl import Workbook, load_workbook

from shiguang.business import TASK_COLUMNS
from shiguang.exchange import read_workbook, write_workbook


def test_excel_dates_errors_and_safe_formula_text(tmp_path):
    path = tmp_path / 'tasks.xlsx'
    book = Workbook()
    sheet = book.active
    sheet.append(TASK_COLUMNS)
    sheet.append(['test', datetime(2026, 12, 4), '学习', '中', 0, ''])
    sheet.append(['bad', 'not a date', '学习', '中', 0, ''])
    book.save(path)
    with pytest.raises(ValueError, match='第 3 行'):
        read_workbook(path, TASK_COLUMNS, 'tasks')
    sheet.delete_rows(3)
    book.save(path)
    assert read_workbook(path, TASK_COLUMNS, 'tasks')[0][1] == '2026-12-04'
    target = tmp_path / 'out.xlsx'
    write_workbook(target, TASK_COLUMNS, [['=1+1', '2026-12-04', '学习', '中', 0, '']])
    assert load_workbook(target).active['A2'].data_type == 's'
    with pytest.raises(FileExistsError):
        write_workbook(target, TASK_COLUMNS, [])
