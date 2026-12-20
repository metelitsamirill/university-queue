"""Диспетчер очереди и табло на отдельном экране."""
import sys
import sqlite3
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QFrame,
                             QHBoxLayout, QVBoxLayout, QListWidget, QMessageBox)
from service import SERVICES, WINDOWS, Queue

CSS = """
QWidget {background:#f1f5fa;color:#172e4b;font:16px 'Segoe UI',sans-serif;}
QFrame#card, QListWidget {background:white;border:1px solid #d5e0ec;border-radius:12px;}
QLabel {background:transparent;}
QLabel#title {font-size:26px;font-weight:bold;}
QLabel#number {font-size:29px;font-weight:bold;color:#086b64;}
QLabel#big {font-size:72px;font-weight:bold;color:#086b64;}
QLabel#hint {color:#465f7e;}
QPushButton {background:#174f9d;color:white;padding:10px 15px;border:none;border-radius:7px;}
QPushButton:hover {background:#10356b;}
QPushButton#ok {background:#087769;}
QPushButton#plain {background:#dbe6f5;color:#10356b;}
QPushButton:disabled {background:#e8edf3;color:#8191a4;}
QListWidget::item {padding:7px 12px;}
"""


def label(box, text, style="hint"):
    element = QLabel(text)
    element.setObjectName(style)
    box.addWidget(element)
    return element


def button(box, text, action, style="blue"):
    element = QPushButton(text)
    element.setObjectName(style)
    element.clicked.connect(lambda checked=False: action())
    box.addWidget(element)
    return element


def row(box):
    layout = QHBoxLayout()
    box.addLayout(layout)
    return layout


def card(layout):
    frame = QFrame()
    frame.setObjectName("card")
    layout.addWidget(frame, 1)
    box = QVBoxLayout(frame)
    box.setContentsMargins(18, 15, 18, 15)
    return box


def number(index):
    return f"А{index:03d}"


class Office(QWidget):
    def __init__(self, queue):
        super().__init__()
        self.queue = queue
        self.setWindowTitle("Студенческий офис — управление очередью")
        self.setStyleSheet(CSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(13)
        title = row(layout)
        label(title, "Студенческий офис", "title")
        title.addStretch()
        self.board = QWidget(self, Qt.Window)
        self.board.setWindowTitle("Табло очереди")
        self.board.resize(690, 300)
        display = QVBoxLayout(self.board)
        display.setContentsMargins(22, 18, 22, 18)
        label(display, "Приглашаем к окнам", "title")
        signs = row(display)
        self.total = label(display, "")
        button(title, "Открыть табло", self.show_board, "plain")
        services = row(layout)
        label(services, "Выдать талон")
        for service in SERVICES:
            button(services, service, lambda s=service: self.issue(s))
        desks = row(layout)
        self.controls = {}
        for desk in WINDOWS:
            box = card(desks)
            label(box, f"Окно {desk}")
            current = label(box, "", "number")
            actions = row(box)
            call = button(actions, "Вызвать", lambda d=desk: self.change(queue.call, d))
            done = button(actions, "Завершить", lambda d=desk: self.change(queue.finish, d), "ok")
            absent = button(actions, "Неявка", lambda d=desk: self.change(queue.finish, d, True), "plain")
            sign = card(signs)
            label(sign, f"Окно {desk}", "title")
            ticket = label(sign, "", "big")
            self.controls[desk] = current, call, done, absent, ticket
        self.stats = label(layout, "")
        self.listing = QListWidget()
        layout.addWidget(self.listing, 1)
        self.note = label(layout, "Выберите услугу для выдачи талона")
        self.resize(880, 480)
        self.refresh()

    def show_board(self):
        self.board.show()
        self.board.raise_()

    def issue(self, service):
        self.change(self.queue.issue, service)

    def change(self, action, *args):
        try:
            result = action(*args)
            if action == self.queue.issue:
                text = f"Выдан талон {number(result)}   ·   {args[0]}"
            elif action == self.queue.call:
                text = f"Талон {number(result)} вызван к окну {args[0]}"
            else:
                text = "Отмечена неявка" if len(args) > 1 else "Приём завершён"
            self.note.setText(text)
        except (ValueError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Операция отменена", str(error))
        self.refresh()

    def refresh(self):
        waiting = self.queue.waiting()
        self.listing.clear()
        for item in waiting:
            self.listing.addItem(f"{number(item['id'])}     {item['service']}")
        self.total.setText(f"Ожидают вызова     {len(waiting)}")
        stats = self.queue.counts()
        self.stats.setText(f"Ожидают   {len(waiting)}       Вызваны   {stats.get('called',0)}"
                           f"       Завершено   {stats.get('done',0)}       Неявки   {stats.get('absent',0)}")
        for desk, (current, call, done, absent, ticket) in self.controls.items():
            active = self.queue.active(desk)
            ticket.setText(number(active['id']) if active else "—")
            current.setText(ticket.text() + "   " + active['service'] if active else "Свободно")
            call.setEnabled(not active and bool(waiting))
            done.setEnabled(bool(active))
            absent.setEnabled(bool(active))

    def closeEvent(self, event):
        self.board.close()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    storage = Queue()
    window = Office(storage)
    window.show()
    code = app.exec_()
    storage.close()
    sys.exit(code)
