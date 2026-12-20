"""Операции с электронной очередью. Нумерация сквозная."""
import sqlite3
from pathlib import Path

SERVICES = ("Справки", "Документы", "Консультация")
WINDOWS = (1, 2)


class Queue:
    def __init__(self, path=None):
        if path is None:
            path = Path.home() / ".university-queue" / "office.sqlite"
            path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS tickets(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT NOT NULL,
                state TEXT DEFAULT 'waiting' NOT NULL
                  CHECK(state IN ('waiting','called','done','absent')),
                desk INTEGER CHECK(desk IN (1,2))
            );
            CREATE UNIQUE INDEX IF NOT EXISTS one_active
                ON tickets(desk) WHERE state='called';
            CREATE INDEX IF NOT EXISTS ordered ON tickets(state,id);
        """)

    def issue(self, service):
        if service not in SERVICES:
            raise ValueError("Неизвестная услуга")
        with self.db:
            return self.db.execute(
                "INSERT INTO tickets(service) VALUES(?)", (service,)
            ).lastrowid

    def active(self, desk):
        if desk not in WINDOWS:
            raise ValueError("Такого окна нет")
        return self.db.execute(
            "SELECT * FROM tickets WHERE state='called' AND desk=?", (desk,)
        ).fetchone()

    def call(self, desk):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.active(desk):
                raise ValueError("Сначала завершите текущий приём")
            row = self.db.execute(
                "SELECT id FROM tickets WHERE state='waiting' ORDER BY id LIMIT 1"
            ).fetchone()
            if row is None:
                raise ValueError("Нет ожидающих посетителей")
            self.db.execute(
                "UPDATE tickets SET state='called',desk=? WHERE id=?", (desk, row[0])
            )
            return row[0]

    def finish(self, desk, absent=False):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            ticket = self.active(desk)
            if ticket is None:
                raise ValueError("Окно свободно")
            self.db.execute(
                "UPDATE tickets SET state=? WHERE id=?",
                ("absent" if absent else "done", ticket["id"])
            )

    def waiting(self):
        return self.db.execute(
            "SELECT id, service FROM tickets WHERE state='waiting' ORDER BY id"
        ).fetchall()

    def counts(self):
        return dict(self.db.execute("SELECT state, COUNT(*) FROM tickets GROUP BY state"))

    def close(self):
        self.db.close()
