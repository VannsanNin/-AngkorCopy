from clipmaster.clipboard_monitor import ClipboardMonitor


class DummySettings:
    exclude_sensitive = True


def make_monitor():
    return ClipboardMonitor(DummySettings())


def test_blocks_secrets():
    cm = make_monitor()
    cases = [
        "-----BEGIN RSA PRIVATE KEY-----\nMIIE...",
        "ghp_" + "a" * 36,
        "AKIAIOSFODNN7EXAMPLE",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0egW53Q",
        "password=hunter2",
        "secret: topsecret",
        "api_key = abc123",
        "token: abcdef",
        "DB_PASSWORD=abc123",
        "AWS_SECRET_ACCESS_KEY=abcd",
        '"password": "hunter2"',
        "postgres://u:pw@host/db",
    ]
    for case in cases:
        assert cm._is_sensitive(case), case


def test_allows_normal_text():
    cm = make_monitor()
    cases = [
        "author: VannSan",
        "secretary: Bob",
        "Token ring is a LAN topology",
        "https://example.com/path",
        "Authentication lab, step 1",
        "hello world",
    ]
    for case in cases:
        assert not cm._is_sensitive(case), case