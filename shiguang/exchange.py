"""Excel 交换格式；校验在写入数据库前完成。"""
from datetime import date, datetime

from openpyxl import Workbook, load_workbook

from shiguang.business import validate_task, validate_transaction


def read_workbook(path, columns, table):
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        sheet = book.worksheets[0]
        iterator = sheet.iter_rows(values_only=True)
        header = next(iterator, ())
        if not all(column in header for column in columns):
            raise ValueError('表头不完整：' + ', '.join(columns))
        indexes = [header.index(column) for column in columns]
        output = []
        validate = validate_task if table == 'tasks' else validate_transaction
        for line, row in enumerate(iterator, 2):
            values = [row[i] if i < len(row) and row[i] is not None else '' for i in indexes]
            if not any(value != '' for value in values):
                continue
            if any(isinstance(value, str) and value.startswith('=') for value in values):
                raise ValueError(f'第 {line} 行：不支持公式单元格')
            date_index = 1 if table == 'tasks' else 0
            if isinstance(values[date_index], (date, datetime)):
                values[date_index] = values[date_index].strftime('%Y-%m-%d')
            try:
                validate(values)
            except ValueError as exc:
                raise ValueError(f'第 {line} 行：{exc}') from exc
            output.append(values)
        return output
    finally:
        book.close()


def write_workbook(path, columns, rows):
    book = Workbook()
    sheet = book.active
    sheet.append(list(columns))
    for row in rows:
        sheet.append(list(row))
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str) and cell.value.startswith('='):
                cell.data_type = 's'
    with open(path, 'xb') as target:
        book.save(target)
    book.close()
