"""针对旧账号规则与旧数据格式的隔离兼容性测试。"""
import hashlib
import sqlite3

import pytest

from shiguang import services
from shiguang.business import BusinessService, Repository, cents


def test_legacy_account_hash_and_database_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(services, 'DATA', tmp_path)
    salt = b'legacy-test-salt'
    old_hash = hashlib.pbkdf2_hmac('sha256', b'password', salt, 200000)
    with sqlite3.connect(tmp_path / 'accounts.db') as db:
        db.execute('CREATE TABLE users (name TEXT PRIMARY KEY, salt BLOB NOT NULL, password BLOB NOT NULL)')
        db.execute('INSERT INTO users VALUES (?, ?, ?)', ('alice', salt, old_hash))
    assert services.authenticate('alice', 'password')
    assert not services.authenticate('alice', 'wrong')
    services.register('bob', 'password')
    a = Repository(services.user_db('alice'))
    b = Repository(services.user_db('bob'))
    BusinessService(a).add_many('tasks', [['test', '2026-12-04', 'study', '中', '0', '']])
    assert not b.list('tasks')
    a.close()
    b.close()
    reopened = Repository(services.user_db('alice'))
    assert reopened.list('tasks')[0]['title'] == 'test'
    reopened.close()


def test_transaction_rollback(tmp_path):
    repo = Repository(tmp_path / 'business.db')
    with pytest.raises(sqlite3.IntegrityError):
        repo.add_many('tasks', [('valid', '2026-12-04', 'a', '中', 0, ''),
                                (None, '2026-12-04', 'a', '中', 0, '')])
    assert not repo.list('tasks')
    repo.close()


def test_amount_rules():
    assert cents('0.10') + cents('0.20') == 30
    for invalid in ('0.001', '0', '-1', 'NaN', '100000000.01'):
        with pytest.raises(ValueError):
            cents(invalid)
