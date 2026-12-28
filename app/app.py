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
import manual as M
from hd_chart import TIMEZONES, summary_text

APP_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "TarotApp")
CACHE_DIR = os.path.join(APP_DIR, "cache")
ORDERS_DIR = os.path.join(APP_DIR, "orders")
# Для проверки можно указать локальную папку колоды переменной TAROT_DECK_DIR
LOCAL_DECK = os.environ.get("TAROT_DECK_DIR", "")

THUMB_W, THUMB_H = 170, 255
RELATIONS = ["один человек", "семья", "друзья", "пара", "команда"]
THEMES = ["жизнь и отношения", "жизнь в целом", "отношения", "отдых", "творчество", "работа"]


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

        ttk.Label(frame, text="О чём писать").grid(row=row, column=0, columnspan=2, sticky="w")
        self.theme = tk.StringVar(value=THEMES[0])
        ttk.Combobox(frame, textvariable=self.theme, values=THEMES, state="readonly", width=34).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=(0, 6))
        row += 2
        ttk.Label(frame, text="Приметы для портрета (одной строкой)").grid(row=row, column=0, columnspan=2, sticky="w")
        self.features = tk.StringVar()
        ttk.Entry(frame, textvariable=self.features, width=36).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=(0, 6))
        row += 2
        ttk.Label(frame, text="Что важно знать (факты от человека)").grid(row=row, column=0, columnspan=2, sticky="w")
        self.notes = tk.StringVar()
        ttk.Entry(frame, textvariable=self.notes, width=36).grid(row=row + 1, column=0, columnspan=2, sticky="we", pady=(0, 6))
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
        ttk.Button(frame, text="Ручной режим (запросы)", command=self.open_manual).grid(row=row + 3, column=0, columnspan=2, sticky="we", pady=4)
        ttk.Button(frame, text="Сохранить заказ", command=self.save_order).grid(row=row + 4, column=0, columnspan=2, sticky="we", pady=4)
        self.status = tk.StringVar(value="Введите данные и вытяните карты.")
        ttk.Label(frame, textvariable=self.status, wraplength=300, foreground="#444").grid(row=row + 5, column=0, columnspan=2, sticky="w", pady=(12, 0))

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
            theme=self.theme.get(),
            features=self.features.get().strip(),
            notes=self.notes.get().strip(),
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

    def open_manual(self):
        if self.participant is None or not self.participant.cards:
            messagebox.showwarning("Ручной режим", "Сначала вытяните или выберите карты.")
            return
        p = self._read_form()
        errs = p.validate()
        if errs:
            messagebox.showwarning("Ручной режим", "Не хватает данных:\n- " + "\n- ".join(errs))
            return
        try:
            p.make_chart()
        except ValueError as e:
            messagebox.showwarning("Ручной режим", f"Бодиграф не считается:\n{e}")
            return
        p.cards = self.participant.cards
        p.texts = self.participant.texts
        p.talisman = self.participant.talisman
        p.portrait_scene = self.participant.portrait_scene
        p.rune = self.participant.rune
        self.participant = p
        ManualWindow(self, p)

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
        if self.participant is not None:  # тексты и портрет из ручного режима
            for f in ("texts", "talisman", "portrait_scene", "rune"):
                setattr(p, f, getattr(self.participant, f))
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


class ManualWindow(tk.Toplevel):
    """Три вкладки: разбор и тексты (промпт 1), портрет (промпт 2). Ответы вставляете сами."""

    def __init__(self, master, participant):
        super().__init__(master)
        self.title("Ручной режим – для проверки и для себя")
        self.geometry("920x720")
        self.p = participant
        self.names = [CARD_NAMES[k] for k in participant.cards]
        self.parsed = None
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.status = tk.StringVar()
        ttk.Label(self, textvariable=self.status, foreground="#444").pack(anchor="w", padx=10)

        t1 = ttk.Frame(nb, padding=8)
        nb.add(t1, text="1. Разбор")
        ttk.Label(t1, text="Скопируйте запрос в нейросеть. Когда разбор придёт, проверьте его и напишите «дальше» в том же чате.", wraplength=860).pack(anchor="w")
        self.prompt1 = tk.Text(t1, wrap="word", height=26)
        self.prompt1.pack(fill="both", expand=True, pady=6)
        ttk.Button(t1, text="Скопировать запрос", command=lambda: self.copy(self.prompt1)).pack(anchor="e")
        try:
            self._set(self.prompt1, M.analysis_prompt(participant, self.names))
        except (OSError, ValueError) as e:
            self._set(self.prompt1, f"Не удалось собрать запрос: {e}")

        t2 = ttk.Frame(nb, padding=8)
        nb.add(t2, text="2. Тексты")
        ttk.Label(t2, text="Вставьте ответ с текстами (после «дальше»). Программа проверит длину блоков по ТЗ.", wraplength=860).pack(anchor="w")
        self.answer = tk.Text(t2, wrap="word", height=16)
        self.answer.pack(fill="both", expand=True, pady=6)
        row = ttk.Frame(t2)
        row.pack(fill="x")
        ttk.Button(row, text="Проверить", command=self.check).pack(side="left")
        ttk.Button(row, text="Сохранить в заказ", command=self.save).pack(side="left", padx=6)
        self.report = tk.Text(t2, height=9, state="disabled")
        self.report.pack(fill="x", pady=6)

        t3 = ttk.Frame(nb, padding=8)
        nb.add(t3, text="3. Портрет")
        ttk.Label(t3, text="В нейросеть прикрепите: фото участника, картинку карты «Личность», по желанию образец стиля.", wraplength=860).pack(anchor="w")
        self.files = tk.Text(t3, height=3)
        self.files.pack(fill="x", pady=4)
        ttk.Label(t3, text="Сцена (берётся из вкладки 2 после проверки; можно поправить):").pack(anchor="w")
        self.scene = tk.Text(t3, height=3, wrap="word")
        self.scene.pack(fill="x", pady=4)
        if participant.portrait_scene:
            self._set(self.scene, participant.portrait_scene)
        self.prompt2 = tk.Text(t3, wrap="word", height=14)
        self.prompt2.pack(fill="both", expand=True, pady=4)
        row3 = ttk.Frame(t3)
        row3.pack(fill="x")
        ttk.Button(row3, text="Обновить запрос", command=self.build_prompt2).pack(side="left")
        ttk.Button(row3, text="Скопировать запрос", command=lambda: self.copy(self.prompt2)).pack(side="left", padx=6)
        self.build_prompt2()

    def _set(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)

    def copy(self, widget):
        text = widget.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status.set("Скопировано в буфер обмена. Вставьте (Ctrl+V) в нейросеть.")

    def build_prompt2(self):
        scene = self.scene.get("1.0", "end").strip()
        text = M.portrait_prompt(self.p, self.names[0], scene)
        left = M.leftover_brackets(text)
        card_file = file_name(self.p.cards[0])
        self._set(self.files, f"Фото участника: выберите файл в проводнике\nКартинка карты «Личность»: {card_image_path(card_file)}")
        self._set(self.prompt2, text + ("\n\n[Не заполнено, проверьте: " + "; ".join(left) + "]" if left else ""))

    def check(self):
        raw = self.answer.get("1.0", "end")
        self.parsed = M.parse_response(raw)
        lines = []
        for prob in self.parsed["problems"]:
            lines.append("ОШИБКА: " + prob)
        for key, n, rng, ok in M.check_lengths(self.parsed):
            lines.append(f"{'OK     ' if ok else 'ДЛИНА  '} {key}: {n} знаков, нужно {rng}")
        lines.append(f"Руна: {self.parsed['rune'] or 'не найдена'}")
        self._set_report("\n".join(lines))
        if self.parsed["scene"]:
            self._set(self.scene, self.parsed["scene"])
            self.build_prompt2()
        ok_all = not self.parsed["problems"] and all(r[3] for r in M.check_lengths(self.parsed))
        self.status.set("Всё в границах ТЗ." if ok_all else "Есть ошибки – исправьте текст в нейросети и вставьте ответ заново.")

    def _set_report(self, text):
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("1.0", text)
        self.report.configure(state="disabled")

    def save(self):
        if self.parsed is None:
            self.check()
        if self.parsed["problems"]:
            messagebox.showwarning("Тексты", "Не сохранено:\n- " + "\n- ".join(self.parsed["problems"]))
            return
        self.p.texts = self.parsed["texts"]
        self.p.talisman = self.parsed["talisman"]
        self.p.portrait_scene = self.scene.get("1.0", "end").strip()
        self.p.rune = self.parsed["rune"]
        self.status.set("Тексты сохранены в заказ. Нажмите «Сохранить заказ» в главном окне, чтобы записать на диск.")


if __name__ == "__main__":
    App().mainloop()
