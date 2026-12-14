from clipmaster.database import Database


def test_duplicate_moves_to_top(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    db.add_entry("first")
    db.add_entry("second")
    db.add_entry("first")

    history = [r["content"] for r in db.get_history()]
    assert history[0] == "first"
    assert db.get_entry_count() == 2


def test_duplicate_keeps_pinned_state(tmp_path):
    db = Database(str(tmp_path / "test2.db"))
    db.add_entry("x")
    entry_id = db.get_history()[0]["id"]
    db.pin_entry(entry_id, True)

    db.add_entry("x")

    row = db.get_history()[0]
    assert row["content"] == "x"
    assert row["is_pinned"] == 1