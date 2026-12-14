import os

from clipmaster.database import Database
from clipmaster.main import setup_logging


def test_database_permissions(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    data_dir = home / ".angkorcopy"
    data_dir.mkdir(mode=0o777)
    db_file = data_dir / "clipboard.db"
    db_file.write_text("")
    os.chmod(db_file, 0o644)

    Database()

    assert (data_dir.stat().st_mode & 0o777) == 0o700
    assert (db_file.stat().st_mode & 0o777) == 0o600


def test_log_permissions(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    setup_logging()

    log_dir = home / ".angkorcopy"
    log_file = log_dir / "angkorcopy.log"
    assert (log_dir.stat().st_mode & 0o777) == 0o700
    assert (log_file.stat().st_mode & 0o777) == 0o600