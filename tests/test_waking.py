"""A paused database can take longer to wake than a request may last (finding F5, issue #93)."""
from dataclasses import replace

import pytest

from app import db, migrate


@pytest.fixture()
def clock(monkeypatch):
    """Time passes only in sleep() and in a connect that hangs."""
    class Clock:
        now = 0.0

        def monotonic(self):
            return self.now

        def sleep(self, s):
            self.now += s
    c = Clock()
    monkeypatch.setattr(db, "time", c)
    monkeypatch.setattr(db, "settings", replace(db.settings, db_wake_s=22))
    return c


def asleep_until(monkeypatch, engine, clock, ready_at, hangs):
    """Connecting fails until `ready_at`: at once, or after hanging for the whole connect_timeout."""
    real, waits = engine.dialect.connect, []

    def connect(*args, **kw):
        waits.append(kw["connect_timeout"])
        if clock.now < ready_at:
            if hangs:
                clock.now = min(ready_at, clock.now + kw["connect_timeout"])
            if clock.now < ready_at:
                raise engine.dialect.loaded_dbapi.OperationalError("the database system is starting up")
        return real(*args, **kw)
    monkeypatch.setattr(engine.dialect, "connect", connect)
    return waits


@pytest.mark.parametrize("hangs", [True, False])
def test_waits_for_a_database_that_wakes_in_time(monkeypatch, clock, hangs):
    engine = db.build_engine()
    asleep_until(monkeypatch, engine, clock, 15, hangs)
    with engine.connect() as c:
        assert c.exec_driver_sql("SELECT 1").scalar() == 1
    assert 15 <= clock.now < 22
    engine.dispose()


@pytest.mark.parametrize("hangs", [True, False])
def test_answers_before_lambda_gives_up(monkeypatch, clock, client, hangs):
    asleep_until(monkeypatch, db.engine, clock, 60, hangs)
    db.engine.dispose()     # no connection from an earlier test
    r = client.get("/api/v1/bootstrap")
    assert r.status_code == 503 and r.headers["retry-after"] == "3"
    assert r.json()["detail"] == "The database is waking up. Try again in a few seconds."
    assert clock.now <= 22
    assert client.get("/readyz").status_code == 503


@pytest.fixture()
def migrating(monkeypatch, clock):
    """The engine of the migration, with the same clock. Everything after connecting is left out: other tests run it."""
    monkeypatch.setattr(migrate, "time", clock)
    engine = migrate.create_engine(db.settings.database_url, connect_args={"connect_timeout": 20})
    yield engine
    engine.dispose()


@pytest.mark.parametrize("hangs", [True, False])
def test_a_deploy_waits_for_the_database(monkeypatch, clock, migrating, hangs):
    waits = asleep_until(monkeypatch, migrating, clock, 70, hangs)
    migrate._wait_until_awake(migrating)
    assert 70 <= clock.now < 80 and len(waits) > 2


@pytest.mark.parametrize("hangs", [True, False])
def test_a_deploy_gives_up_before_its_lambda_does(monkeypatch, clock, migrating, hangs):
    asleep_until(monkeypatch, migrating, clock, 10_000, hangs)
    with pytest.raises(migrate.OperationalError):
        migrate._wait_until_awake(migrating)
    assert 110 <= clock.now <= 145


def test_a_wrong_password_fails_at_once(monkeypatch, clock, migrating):
    def refuse(*_args, **_kw):
        raise migrating.dialect.loaded_dbapi.OperationalError('FATAL:  password authentication failed for user "klift"')
    monkeypatch.setattr(migrating.dialect, "connect", refuse)
    with pytest.raises(migrate.OperationalError):
        migrate._wait_until_awake(migrating)
    assert clock.now == 0


def test_the_migration_waits_before_it_starts(monkeypatch):
    """`run` calls it first, so nothing is half done when the database doesn't answer."""
    def asleep(_engine):
        raise TimeoutError
    monkeypatch.setattr(migrate, "_wait_until_awake", asleep)
    with pytest.raises(TimeoutError):
        migrate.run()
