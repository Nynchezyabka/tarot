"""Бодиграф для заказа: дата, время и часовой пояс рождения -> карта.

Расчёт делает hd_core (Swiss Ephemeris, режим Moshier, без файлов эфемерид).
Программа только считает карту. Толкование пишет ИИ по тексту промпта.
"""
import re

import hd_core as hd

DEFINITION_NAMES = {0: "нет определения", 1: "одиночное", 2: "разделённое", 3: "тройное"}
TIMEZONES = [
    "Europe/Moscow", "Europe/Kaliningrad", "Europe/Samara", "Asia/Yekaterinburg",
    "Asia/Omsk", "Asia/Novosibirsk", "Asia/Krasnoyarsk", "Asia/Irkutsk",
    "Asia/Yakutsk", "Asia/Vladivostok", "Asia/Kamchatka", "Europe/Minsk",
    "Europe/Kyiv", "Asia/Almaty", "Europe/Berlin", "America/New_York", "UTC",
]


def parse_date(text):
    m = re.fullmatch(r"\s*(\d{1,2})\.(\d{1,2})\.(\d{4})\s*", text or "")
    if not m:
        raise ValueError("дата рождения: ДД.ММ.ГГГГ")
    d, mo, y = map(int, m.groups())
    return y, mo, d


def parse_time(text):
    """Возвращает (часы, минуты, известно). Пустое время – полдень и отметка «неизвестно»."""
    if not (text or "").strip():
        return 12, 0, False
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", text)
    if not m:
        raise ValueError("время рождения: ЧЧ:ММ или пусто")
    h, mi = map(int, m.groups())
    if h > 23 or mi > 59:
        raise ValueError("время рождения: такого времени не бывает")
    return h, mi, True


def calculate(birth_date, birth_time, tz_name):
    """Карта: тип, профиль, определение, центры, каналы, ворота. Всё по-русски."""
    y, mo, d = parse_date(birth_date)
    h, mi, time_known = parse_time(birth_time)
    utc = hd.loc(y, mo, d, h, mi, tz_name)  # naive UTC
    c = hd.chart(utc)
    design_dt = c["dj"]  # (год, месяц, день, часы дробью)
    return {
        "type": c["type"],
        "authority": c["auth"],
        "profile": c["prof"],
        "definition": DEFINITION_NAMES.get(c["defn"], str(c["defn"])),
        "centers_defined": sorted(c["centers"]),
        "centers_open": list(c["open"]),
        "channels": [f"{a}-{b}" for a, b in c["ch"]],
        "gates_personality": {n: list(v) for n, v in c["P"].items()},
        "gates_design": {n: list(v) for n, v in c["D"].items()},
        "cross_gates": "/".join(map(str, c["cross"][:2])) + " | " + "/".join(map(str, c["cross"][2:])),
        "design_moment_utc": f"{design_dt[0]:04d}-{design_dt[1]:02d}-{design_dt[2]:02d} "
                             f"{int(design_dt[3])}:{int(round((design_dt[3] % 1) * 60)):02d}",
        "birth_utc": utc.strftime("%Y-%m-%d %H:%M"),
        "time_known": time_known,
    }


def summary_text(ch):
    """Текст для проверки в окне программы, не для клиента."""
    lines = [
        f"Тип: {ch['type']}",
        f"Авторитет: {ch['authority']}",
        f"Профиль: {ch['profile']}",
        f"Определение: {ch['definition']}",
        f"Крест: {ch['cross_gates']}",
        f"Определённые центры: {', '.join(ch['centers_defined']) or 'нет'}",
        f"Открытые центры: {', '.join(ch['centers_open']) or 'нет'}",
        f"Каналы: {', '.join(ch['channels']) or 'нет'}",
        f"Рождение (UTC): {ch['birth_utc']}",
        f"Дизайн (UTC): {ch['design_moment_utc']}",
    ]
    if not ch["time_known"]:
        lines.insert(0, "ВНИМАНИЕ: время рождения не указано, расчёт на 12:00 и может быть неверным")
    return "\n".join(lines)
