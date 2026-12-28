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
from hd_chart import TIMEZONES, summary_text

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
        row = 1
        for key, label in fields:
            ttk.Label(frame, text=label).grid(row=row, column=0, columnspan=2, sticky="w")
            var = tk.StringVar()
            ttk.Entry(frame, textvariable=var, width=36).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=(0, 6))
            self.vars[key] = var
            row += 2

        ttk.Label(frame, text="Часовой пояс места рождения").grid(row=row, column=0, columnspan=2, sticky="w")
        self.tz = tk.StringVar(value=TIMEZONES[0])
        ttk.Combobox(frame, textvariable=self.tz, values=TIMEZONES, width=34).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=(0, 6))
        row += 2

        ttk.Label(frame, text="Связь").grid(row=row, column=0, sticky="w")
        self.relation = tk.StringVar(value=RELATIONS[0])
        ttk.Combobox(frame, textvariable=self.relation, values=RELATIONS, state="readonly", width=34).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=(0, 6))
        row += 2

        self.is_child = tk.BooleanVar(value=False)
        self.consent = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="Участнику до 14 лет", variable=self.is_child).grid(row=row, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(frame, text="Согласие родителя или законного представителя есть", variable=self.consent).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=(0, 12))
        row += 2

        ttk.Button(frame, text="Вытянуть 4 карты", command=self.draw_cards).grid(row=row, column=0, columnspan=2, sticky="we", pady=4)
        ttk.Button(frame, text="Выбрать карты вручную", command=self.pick_cards).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=4)
        ttk.Button(frame, text="Бодиграф", command=self.show_chart).grid(row=row + 2, column=0, columnspan=2, sticky="we", pady=4)
        ttk.Button(frame, text="Сохранить заказ", command=self.save_order).grid(row=row + 3, column=0, columnspan=2, sticky="we", pady=4)
        self.status = tk.StringVar(value="Введите данные и вытяните карты.")
        ttk.Label(frame, textvariable=self.status, wraplength=300, foreground="#444").grid(row=row + 4, column=0, columnspan=2, sticky="w", pady=(12, 0))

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
            birth_tz=self.tz.get().strip(),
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

    def pick_cards(self):
        ManualPicker(self, self._on_picked)

    def _on_picked(self, keys):
        if self.participant is None:
            self.participant = self._read_form()
        self.participant.set_cards(keys)
        self._show_cards(keys)
        self.status.set("Карты выбраны вручную: " + ", ".join(CARD_NAMES[k] for k in keys))

    def _show_cards(self, keys):
        self.photos = []
        for (img_label, name_label), key in zip(self.labels, keys):
            path = card_image_path(file_name(key))
            im = Image.open(path).convert("RGB")
            im.thumbnail((THUMB_W, THUMB_H))
            photo = ImageTk.PhotoImage(im)
            self.photos.append(photo)
            img_label.configure(image=photo, text="", width=0, height=0)
            name_label.configure(text=CARD_NAMES[key])

    def show_chart(self):
        try:
            p = self._read_form()
            errs = p.validate()
            if errs:
                raise ValueError("; ".join(errs))
            ch = p.make_chart()
        except ValueError as e:
            messagebox.showwarning("Бодиграф", f"Не получилось посчитать:\n{e}")
            return
        win = tk.Toplevel(self)
        win.title("Бодиграф – для проверки, не для клиента")
        txt = tk.Text(win, width=80, height=18, wrap="word", padx=10, pady=10)
        txt.insert("1.0", summary_text(ch))
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True)
        self.status.set("Бодиграф рассчитан.")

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
        p.make_chart()
        os.makedirs(ORDERS_DIR, exist_ok=True)
        name = f"{safe_name(p.last_name)}_{safe_name(p.first_name)}_{datetime.now():%Y%m%d_%H%M%S}.json"
        path = os.path.join(ORDERS_DIR, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dataclasses.asdict(p), f, ensure_ascii=False, indent=2)
        self.participant = p
        self.status.set(f"Сохранено: {path}")


class ManualPicker(tk.Toplevel):
    """Все 78 карт. Клик выбирает карту по порядку, до четырёх; повторный клик снимает."""

    SIZE_W, SIZE_H = 84, 126
    COLS = 13

    def __init__(self, master, on_done):
        super().__init__(master)
        self.title("Выбор карт")
        self.on_done = on_done
        self.chosen = []
        self.buttons = {}
        self.thumbs = {}

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        self.info = tk.StringVar(value="Выберите 4 карты по порядку")
        ttk.Label(top, textvariable=self.info, font=("Segoe UI", 11, "bold")).pack(side="left")
        ttk.Button(top, text="Сбросить", command=self.reset).pack(side="right", padx=4)
        ttk.Button(top, text="Готово", command=self.done).pack(side="right")

        grid = ttk.Frame(self, padding=10)
        grid.pack(fill="both", expand=True)
        for i, key in enumerate(CARD_NAMES):
            r, c = divmod(i, self.COLS)
            cell = tk.Button(grid, text=CARD_NAMES[key], wraplength=self.SIZE_W, width=10, height=8,
                             relief="groove", compound="top", command=lambda k=key: self.toggle(k))
            cell.grid(row=r, column=c, padx=3, pady=3)
            if i == 0:
                self.default_bg = cell.cget("bg")
            self.buttons[key] = cell
            self.after(10 * i, lambda k=key: self._load_thumb(k))
        self.transient(master)
        self.geometry("1150x700")

    def _load_thumb(self, key):
        try:
            im = Image.open(card_image_path(file_name(key))).convert("RGB")
            im.thumbnail((self.SIZE_W, self.SIZE_H))
            photo = ImageTk.PhotoImage(im)
            self.thumbs[key] = photo
            self.buttons[key].configure(image=photo, text=CARD_NAMES[key], compound="top")
        except OSError as e:
            self.info.set(f"Не удалось загрузить {key}: {e}")

    def toggle(self, key):
        if key in self.chosen:
            self.chosen.remove(key)
        elif len(self.chosen) < 4:
            self.chosen.append(key)
        self._refresh()

    def reset(self):
        self.chosen = []
        self._refresh()

    def _refresh(self):
        for key, btn in self.buttons.items():
            if key in self.chosen:
                n = self.chosen.index(key) + 1
                btn.configure(relief="sunken", bg="#d9c58a", text=f"{n}. {CARD_NAMES[key]}")
            else:
                btn.configure(relief="groove", bg=self.default_bg, text=CARD_NAMES[key])
        left = 4 - len(self.chosen)
        self.info.set("Выбрано: " + (", ".join(CARD_NAMES[k] for k in self.chosen) or "ничего")
                      + (f". Осталось выбрать: {left}" if left else ""))

    def done(self):
        if len(self.chosen) != 4:
            self.info.set(f"Нужно выбрать 4 карты, сейчас {len(self.chosen)}")
            return
        self.on_done(list(self.chosen))
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
