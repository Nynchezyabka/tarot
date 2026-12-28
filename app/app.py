"""Окно программы: ввод данных участника, расклад из четырёх карт, сохранение заказа.

Запуск на Windows: python app.py
Нужно: Python 3.10+ и Pillow (pip install -r requirements.txt).
"""
import dataclasses
import json
import os
import re
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
import urllib.request

from PIL import Image, ImageTk

from cards import CARD_NAMES, REPO_RAW, file_name
from order import Participant

APP_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "TarotApp")
CACHE_DIR = os.path.join(APP_DIR, "cache")
ORDERS_DIR = os.path.join(APP_DIR, "orders")
# Для проверки можно указать локальную папку колоды переменной TAROT_DECK_DIR
LOCAL_DECK = os.environ.get("TAROT_DECK_DIR", "")

THUMB_W, THUMB_H = 170, 255
RELATIONS = ["семья", "друзья", "пара", "команда"]


def card_image_path(filename):
    """Картинка карты: локальная папка, кэш или скачивание из репозитория."""
    if LOCAL_DECK:
        return os.path.join(LOCAL_DECK, filename)
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, filename)
    if not os.path.exists(path):
        urllib.request.urlretrieve(f"{REPO_RAW}/{filename}", path)
    return path


def safe_name(text):
    return re.sub(r"[^\w]+", "_", text, flags=re.UNICODE).strip("_")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Таро-презентации 2027")
        self.geometry("1000x720")
        self.minsize(900, 640)
        self.photos = []  # держим ссылки, иначе картинки пропадают
        self.participant = None
        self._build_form()
        self._build_cards()

    # --- форма ---
    def _build_form(self):
        frame = ttk.Frame(self, padding=14)
        frame.pack(side="left", fill="y")
        ttk.Label(frame, text="Участник", font=("Segoe UI", 13, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.vars = {}
        fields = [
            ("first_name", "Имя"), ("last_name", "Фамилия"),
            ("birth_date", "Дата рождения (ДД.ММ.ГГГГ)"), ("birth_place", "Место рождения"),
            ("birth_time", "Время рождения (ЧЧ:ММ, можно пусто)"),
        ]
        for i, (key, label) in enumerate(fields, start=1):
            ttk.Label(frame, text=label).grid(row=2 * i - 1, column=0, columnspan=2, sticky="w")
            var = tk.StringVar()
            ttk.Entry(frame, textvariable=var, width=36).grid(row=2 * i, column=0, columnspan=2, sticky="we", pady=(0, 6))
            self.vars[key] = var

        ttk.Label(frame, text="Связь").grid(row=11, column=0, sticky="w")
        self.relation = tk.StringVar(value=RELATIONS[0])
        ttk.Combobox(frame, textvariable=self.relation, values=RELATIONS, state="readonly", width=34).grid(row=12, column=0, columnspan=2, sticky="we", pady=(0, 6))

        self.is_child = tk.BooleanVar(value=False)
        self.consent = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="Участнику до 14 лет", variable=self.is_child).grid(row=13, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(frame, text="Согласие родителя или законного представителя есть", variable=self.consent).grid(row=14, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Button(frame, text="Вытянуть 4 карты", command=self.draw_cards).grid(row=15, column=0, columnspan=2, sticky="we", pady=4)
        ttk.Button(frame, text="Сохранить заказ", command=self.save_order).grid(row=16, column=0, columnspan=2, sticky="we", pady=4)
        self.status = tk.StringVar(value="Введите данные и вытяните карты.")
        ttk.Label(frame, textvariable=self.status, wraplength=300, foreground="#444").grid(row=17, column=0, columnspan=2, sticky="w", pady=(12, 0))

    # --- карты ---
    def _build_cards(self):
        self.cards_frame = ttk.Frame(self, padding=14)
        self.cards_frame.pack(side="left", fill="both", expand=True)
        ttk.Label(self.cards_frame, text="Карты участника", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.row = ttk.Frame(self.cards_frame)
        self.row.pack(anchor="nw", pady=12)
        self.labels = []
        for _ in range(4):
            col = ttk.Frame(self.row, padding=6)
            col.pack(side="left", anchor="n")
            img = tk.Label(col, text="—", width=24, height=13, relief="groove")
            img.pack()
            name = ttk.Label(col, text="", wraplength=THUMB_W, justify="center")
            name.pack(pady=4)
            self.labels.append((img, name))

    def _read_form(self):
        p = Participant(
            first_name=self.vars["first_name"].get().strip(),
            last_name=self.vars["last_name"].get().strip(),
            birth_date=self.vars["birth_date"].get().strip(),
            birth_place=self.vars["birth_place"].get().strip(),
            birth_time=self.vars["birth_time"].get().strip(),
            relation=self.relation.get(),
            is_child=self.is_child.get(),
            parent_consent=self.consent.get(),
        )
        return p

    def draw_cards(self):
        if self.participant is None:
            self.participant = self._read_form()
        keys = self.participant.deal(4)
        self.photos = []
        try:
            for (img_label, name_label), key in zip(self.labels, keys):
                path = card_image_path(file_name(key))
                im = Image.open(path).convert("RGB")
                im.thumbnail((THUMB_W, THUMB_H))
                photo = ImageTk.PhotoImage(im)
                self.photos.append(photo)
                img_label.configure(image=photo, text="", width=0, height=0)
                name_label.configure(text=CARD_NAMES[key])
        except OSError as e:
            messagebox.showerror("Колода", f"Не удалось загрузить карту: {e}")
            return
        self.status.set("Карты вытянуты: " + ", ".join(CARD_NAMES[k] for k in keys))

    def save_order(self):
        if self.participant is None or not self.participant.cards:
            messagebox.showwarning("Заказ", "Сначала вытяните карты.")
            return
        p = self._read_form()
        p.cards = self.participant.cards
        errors = p.validate()
        if errors:
            messagebox.showwarning("Заказ", "Не сохранено:\n- " + "\n- ".join(errors))
            return
        os.makedirs(ORDERS_DIR, exist_ok=True)
        name = f"{safe_name(p.last_name)}_{safe_name(p.first_name)}_{datetime.now():%Y%m%d_%H%M%S}.json"
        path = os.path.join(ORDERS_DIR, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dataclasses.asdict(p), f, ensure_ascii=False, indent=2)
        self.participant = p
        self.status.set(f"Сохранено: {path}")


if __name__ == "__main__":
    App().mainloop()
