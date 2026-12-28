"""Колода: соответствие файла карты русскому названию и выбор карт.

Имена файлов английские, как в папке tarot_cards_upload репозитория.
Картинки берутся по ссылке из репозитория и кэшируются локально.
"""
import os
import secrets
import urllib.request

REPO_RAW = "https://raw.githubusercontent.com/Nynchezyabka/tarot/main/tarot_cards_upload"
BACK_FILE = "tarot_back.jpg"

SUITS = {  # ключ файла -> родительный падеж для названия младших арканов
    "wands": "жезлов",
    "cups": "кубков",
    "swords": "мечей",
    "pentacles": "пентаклей",
}
RANKS = [
    ("ace", "Туз"), ("two", "Двойка"), ("three", "Тройка"), ("four", "Четвёрка"),
    ("five", "Пятёрка"), ("six", "Шестёрка"), ("seven", "Семёрка"), ("eight", "Восьмёрка"),
    ("nine", "Девятка"), ("ten", "Десятка"), ("page", "Паж"), ("knight", "Рыцарь"),
    ("queen", "Королева"), ("king", "Король"),
]
MAJORS = [
    ("fool", "Шут"), ("magician", "Маг"), ("high_priestess", "Верховная Жрица"),
    ("empress", "Императрица"), ("emperor", "Император"), ("hierophant", "Иерофант"),
    ("lovers", "Влюблённые"), ("chariot", "Колесница"), ("strength", "Сила"),
    ("hermit", "Отшельник"), ("wheel_of_fortune", "Колесо Фортуны"), ("justice", "Справедливость"),
    ("hanged_man", "Повешенный"), ("death", "Смерть"), ("temperance", "Умеренность"),
    ("devil", "Дьявол"), ("tower", "Башня"), ("star", "Звезда"), ("moon", "Луна"),
    ("sun", "Солнце"), ("judgement", "Суд"), ("world", "Мир"),
]


def build_table():
    table = {}
    for key, name in MAJORS:
        table[key] = name
    for suit, gen in SUITS.items():
        for key, name in RANKS:
            table[f"{key}_of_{suit}"] = f"{name} {gen}"
    return table


CARD_NAMES = build_table()  # 78 записей: ключ файла (без .jpg) -> русское название
assert len(CARD_NAMES) == 78


def file_name(key):
    return f"{key}.jpg"


def check_deck(folder):
    """Список файлов, которых нет в локальной папке колоды."""
    missing = [file_name(k) for k in CARD_NAMES
               if not os.path.exists(os.path.join(folder, file_name(k)))]
    if not os.path.exists(os.path.join(folder, BACK_FILE)):
        missing.append(BACK_FILE)
    return missing


def fetch_card(key, cache_dir):
    """Картинка из кэша; если её нет, скачивает из репозитория."""
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, file_name(key))
    if not os.path.exists(path):
        urllib.request.urlretrieve(f"{REPO_RAW}/{file_name(key)}", path)
    return path


def draw(count=4, exclude=()):
    """Случайные карты без повторов. exclude – уже вытянутые в этом заказе."""
    pool = [k for k in CARD_NAMES if k not in set(exclude)]
    picked = []
    for _ in range(count):
        k = secrets.choice(pool)
        pool.remove(k)
        picked.append(k)
    return picked
