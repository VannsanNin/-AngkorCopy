import os
import sqlite3
import time
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class Database:
    LIKE_ESCAPE = '\\'

    def __init__(self, db_path=None):
        if db_path is None:
            db_dir = Path.home() / '.angkorcopy'
            db_dir.mkdir(parents=True, exist_ok=True)
            try:
                db_dir.chmod(0o700)
            except OSError:
                pass
            db_path = str(db_dir / 'clipboard.db')
        self.db_path = db_path

        db_dir = Path(db_path).parent
        if db_path not in (':memory:', '') and not db_path.startswith('file:'):
            try:
                db_dir.mkdir(parents=True, exist_ok=True)
                db_dir.chmod(0o700)
            except OSError:
                pass

        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA secure_delete=ON")
        self._create_tables()
        self._secure_permissions()

    @classmethod
    def _escape_like(cls, value):
        return (
            value.replace(cls.LIKE_ESCAPE, cls.LIKE_ESCAPE * 2)
            .replace('%', cls.LIKE_ESCAPE + '%')
            .replace('_', cls.LIKE_ESCAPE + '_')
        )

    def _create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clipboard_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                content_type TEXT DEFAULT 'text',
                is_pinned INTEGER DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_clipboard_created_at
            ON clipboard_entries(created_at DESC)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_clipboard_pinned_created
            ON clipboard_entries(is_pinned DESC, created_at DESC)
        ''')
        self.conn.commit()

    def add_entry(self, content, content_type='text'):
        if not isinstance(content, str):
            content = str(content)
        content = content.strip('\x00')
        if not content:
            return None

        now = time.time()
        cursor = self.conn.cursor()

        cursor.execute(
            'SELECT id, is_pinned FROM clipboard_entries WHERE content = ? LIMIT 1',
            (content,)
        )
        row = cursor.fetchone()
        if row:
            cursor.execute(
                'UPDATE clipboard_entries SET created_at = ?, updated_at = ? WHERE id = ?',
                (now, now, row['id'])
            )
            self.conn.commit()
            return row['id']

        cursor.execute(
            '''INSERT INTO clipboard_entries (content, content_type, created_at, updated_at)
               VALUES (?, ?, ?, ?)''',
            (content, content_type, now, now)
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_history(self, limit=100, offset=0, search=None):
        cursor = self.conn.cursor()
        if search:
            escaped_search = self._escape_like(search)
            cursor.execute(
                '''SELECT * FROM clipboard_entries
                   WHERE content LIKE ? ESCAPE ?
                   ORDER BY is_pinned DESC, created_at DESC
                   LIMIT ? OFFSET ?''',
                (f'%{escaped_search}%', self.LIKE_ESCAPE, limit, offset)
            )
        else:
            cursor.execute(
                '''SELECT * FROM clipboard_entries
                   ORDER BY is_pinned DESC, created_at DESC
                   LIMIT ? OFFSET ?''',
                (limit, offset)
            )
        return cursor.fetchall()

    def search_entries(self, query, limit=50):
        return self.get_history(limit=limit, search=query)

    def delete_entry(self, entry_id):
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM clipboard_entries WHERE id = ?', (entry_id,))
        self.conn.commit()

    def clear_all(self):
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM clipboard_entries WHERE is_pinned = 0')
        self.conn.commit()

    def pin_entry(self, entry_id, is_pinned=True):
        cursor = self.conn.cursor()
        cursor.execute(
            'UPDATE clipboard_entries SET is_pinned = ?, updated_at = ? WHERE id = ?',
            (1 if is_pinned else 0, time.time(), entry_id)
        )
        self.conn.commit()

    def get_pinned_entries(self):
        cursor = self.conn.cursor()
        cursor.execute(
            '''SELECT * FROM clipboard_entries WHERE is_pinned = 1
               ORDER BY created_at DESC'''
        )
        return cursor.fetchall()

    def get_entry_count(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM clipboard_entries')
        return cursor.fetchone()['count']

    def cleanup_old_entries(self, max_entries=1000):
        cursor = self.conn.cursor()
        cursor.execute(
            '''DELETE FROM clipboard_entries WHERE id NOT IN (
                SELECT id FROM clipboard_entries
                ORDER BY is_pinned DESC, created_at DESC LIMIT ?
            )''',
            (max_entries,)
        )
        self.conn.commit()
        deleted = cursor.rowcount
        if deleted:
            logger.info("Cleaned up %d old clipboard entries", deleted)

    def export_to_file(self, filepath):
        entries = self.get_history(limit=100000)
        def opener(path, flags):
            return os.open(path, flags, 0o600)

        with open(filepath, 'w', encoding='utf-8', opener=opener) as f:
            for entry in entries:
                ts = datetime.fromtimestamp(entry['created_at']).strftime('%Y-%m-%d %H:%M:%S')
                pin_mark = '[PINNED] ' if entry['is_pinned'] else ''
                f.write(f'[{ts}] {pin_mark}{entry["content"]}\n')
                f.write('-' * 80 + '\n')
        return len(entries)

    def _secure_permissions(self):
        if self.db_path in (':memory:', '') or self.db_path.startswith('file:'):
            return
        for suffix in ('', '-wal', '-shm', '-journal'):
            path = Path(self.db_path + suffix)
            if path.exists():
                try:
                    path.chmod(0o600)
                except OSError:
                    pass

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
