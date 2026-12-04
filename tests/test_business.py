import pytest

from shiguang.business import BusinessService, Repository


def test_legacy_database_can_be_opened_and_updated(tmp_path):
    import sqlite3

    path = tmp_path / 'legacy.db'
    with sqlite3.connect(path) as old:
        old.execute("CREATE TABLE transactions (id INTEGER PRIMARY KEY, date TEXT NOT NULL, "
                    "type TEXT NOT NULL, category TEXT NOT NULL, amount INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '')")
        old.execute('INSERT INTO transactions VALUES (1, ?, ?, ?, ?, ?)',
                    ('2026-12-04', '收入', '工作', 10, ''))
    repo = Repository(path)
    service = BusinessService(repo)
    assert repo.list('transactions')[0]['amount'] == 10
    service.add_many('transactions', [['2026-12-04', '收入', '工作', '0.20', '']])
    assert sum(row['amount'] for row in repo.list('transactions')) == 30
    repo.close()
    with sqlite3.connect(path) as old:
        assert old.execute('SELECT SUM(amount) FROM transactions').fetchone()[0] == 30


def test_invalid_batch_never_partially_writes(tmp_path):
    repo = Repository(tmp_path / 'test.db')
    service = BusinessService(repo)
    with pytest.raises(ValueError):
        service.add_many('tasks', [['one', '2026-12-04', '学习', '中', '0', ''],
                                   ['two', 'invalid', '学习', '中', '0', '']])
    assert repo.list('tasks') == []
    repo.close()


def test_reject_unknown_table(tmp_path):
    repo = Repository(tmp_path / 'test.db')
    with pytest.raises(ValueError):
        repo.list('accounts')
    repo.close()


def test_main_entry_dispatches_to_v2(monkeypatch):
    import runpy

    import pytest

    import shiguang.app

    called = []
    monkeypatch.setattr(shiguang.app, 'run', lambda: called.append(True) or 0)
    with pytest.raises(SystemExit) as result:
        runpy.run_path('main.py', run_name='__main__')
    assert result.value.code == 0
    assert called == [True]
