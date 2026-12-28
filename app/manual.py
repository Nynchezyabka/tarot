"""Ручной режим: собирает запросы из промптов и разбирает ответы нейросети.

Программа не отправляет ничего в интернет. Вы копируете текст в нейросеть,
а ответ вставляете обратно. Здесь только сборка и проверка.
"""
import os
import re

PROMPTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts")
PROMPT_1 = "Промпт_1_разбор_и_тексты.txt"
PROMPT_2 = "Промпт_2_портрет-карта.txt"

DATA_START = "=== ДАННЫЕ ЗАКАЗА (заполняю я) ==="
DATA_END = "=== ШАГ 1. ПРОВЕРКА ДАННЫХ ==="

# Границы знаков из ТЗ, раздел 7: блоки участника и карточка
TEXT_LIMITS = {
    "Личность": (1000, 1350),
    "Скрытая сторона": (1100, 1550),
    "Прогноз": (1300, 1600),
    "Послание": (1150, 1500),
}
TALISMAN_LIMITS = {
    "главная фраза": (1, 50),
    "совет": (230, 350),
    "пожелание": (1, 90),
}
TEXT_LABELS = {
    "Личность": r"^Личность\s*·",
    "Скрытая сторона": r"^Скрытая сторона\s*·",
    "Прогноз": r"^Прогноз на .+ год\s*·",
    "Послание": r"^Послание на год\s*·",
}


def read_prompt(name):
    path = os.path.join(PROMPTS_DIR, name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"нет файла промпта: {path}")
    with open(path, encoding="utf-8") as f:
        return f.read()


def chart_lines(ch):
    """Бодиграф для промпта: тип, профиль, центры, каналы, все ворота с линиями."""
    def gates(d):
        return ", ".join(f"{name} {g}.{line}" for name, (g, line) in d.items())
    return [
        f"Тип: {ch['type']}; авторитет: {ch['authority']}; профиль: {ch['profile']}; "
        f"определение: {ch['definition']}; крест: {ch['cross_gates']}",
        f"Определённые центры: {', '.join(ch['centers_defined']) or 'нет'}",
        f"Открытые центры: {', '.join(ch['centers_open']) or 'нет'}",
        f"Каналы: {', '.join(ch['channels']) or 'нет'}",
        f"Личность: {gates(ch['gates_personality'])}",
        f"Дизайн: {gates(ch['gates_design'])}",
        f"Время рождения: {'точное' if ch['time_known'] else 'неизвестно (расчёт на 12:00)'}",
    ]


def age_years(birth_date, today=None):
    """Возраст по дате ДД.ММ.ГГГГ; пусто, если дата не разобрана."""
    from datetime import date
    m = re.fullmatch(r"\s*(\d{1,2})\.(\d{1,2})\.(\d{4})\s*", birth_date or "")
    if not m:
        return "?"
    d, mo, y = map(int, m.groups())
    today = today or date.today()
    return today.year - y - ((today.month, today.day) < (mo, d))


def data_block(p, card_names, year=2027):
    """Блок «ДАННЫЕ ЗАКАЗА» для одного участника. p – order.Participant с ch = p.chart."""
    chart = p.chart
    lines = [
        f"Год: {year}",
        f"Вид заказа (один человек / пара / семья / друзья / команда): {p.relation or 'один человек'}",
        f"Для кого (строка на титул): {p.first_name} {p.last_name}",
        f"О чём писать (жизнь в целом / отношения / отдых / творчество / работа): {p.theme}",
        "Что объединяет людей: не группа",
        "Общая карта группы: не нужна",
        "",
        "УЧАСТНИК 1",
        f"Имя и фамилия: {p.first_name} {p.last_name}",
        f"Как обращаться в тексте: {p.first_name}",
        "Род в тексте (женский / мужской), для ребёнка указать возраст: "
        + (f"ребёнок, {age_years(p.birth_date)} лет" if p.is_child else "не указан, спросить"),
    ]
    labels = ["Карта 1, «Личность»", "Карта 2, «Скрытая сторона»", "Карта 3, «Прогноз на год»", "Карта 4, «Послание на год»"]
    for label, name in zip(labels, card_names):
        lines.append(f"{label}: {name}")
    lines.append("Бодиграф целиком:")
    lines += chart_lines(chart)
    lines.append("Транзиты года: не посчитаны, не используй их")
    lines.append(f"Что важно знать: {p.notes or 'не указано'}")
    return "\n".join(lines)


def analysis_prompt(p, card_names):
    """Промпт 1 для одного участника: данные подставлены, остальной текст без изменений."""
    text = read_prompt(PROMPT_1)
    if DATA_START not in text or DATA_END not in text:
        raise ValueError("в промпте 1 не нашлись границы блока данных")
    head, rest = text.split(DATA_START, 1)
    _, tail = rest.split(DATA_END, 1)
    return head + DATA_START + "\n" + data_block(p, card_names) + "\n\n\n" + DATA_END + tail


def portrait_prompt(p, personality_card, scene=""):
    """Промпт 2: название карты, приметы и сцена подставлены. Фото и картинки прикрепляете сами."""
    text = read_prompt(PROMPT_2)
    text = text.replace("[НАЗВАНИЕ КАРТЫ]", personality_card)
    features = p.features.strip() or "не указаны, опишите по фото"
    text = re.sub(r"^\[Приметы человека[^\n]*\]$", "Приметы: " + features, text, flags=re.M)
    text = re.sub(r"^\[Если есть, изображение 3[^\n]*\]\n?", "", text, flags=re.M)
    if scene.strip():
        text = re.sub(r"^\[Если есть готовая сцена[^\n]*\]$", scene.strip(), text, flags=re.M)
    else:
        text = re.sub(r"^\[Если есть готовая сцена[^\n]*\]\n?", "", text, flags=re.M)
    return text


def leftover_brackets(text):
    """Что осталось в квадратных скобках – значит, поле не заполнено."""
    return re.findall(r"^\[[^\]\n]+\]$", text, flags=re.M)


def _block_after(lines, start, stop_words):
    """Текст между строкой start и первой строкой из stop_words (без пустых краёв)."""
    out = []
    for line in lines[start:]:
        s = line.strip()
        if any(s.startswith(w) for w in stop_words):
            break
        if s:
            out.append(s)
    return " ".join(out)


def parse_response(raw):
    """Разбирает ответ по формату промпта 1 (шаг 3). Возвращает тексты, карточку и сцену с руной."""
    lines = raw.replace("\r\n", "\n").split("\n")
    result = {"texts": {}, "talisman": {}, "scene": "", "rune": "", "problems": []}
    stops = list(["Карточка", "Портрет", "Руна:"]) + ["Личность ·", "Скрытая сторона ·", "Послание на год ·", "Прогноз на "]
    for key, pattern in TEXT_LABELS.items():
        idx = next((i for i, l in enumerate(lines) if re.search(pattern, l.strip())), None)
        if idx is None:
            result["problems"].append(f"нет блока «{key}»")
            continue
        body = _block_after(lines, idx + 1, stops)
        result["texts"][key] = body
    # карточка: три строки после строки «Карточка»
    try:
        c = next(i for i, l in enumerate(lines) if l.strip() == "Карточка")
        vals = [l.strip() for l in lines[c + 1:] if l.strip()][:3]
        names = ["главная фраза", "совет", "пожелание"]
        for n, v in zip(names, vals):
            result["talisman"][n] = v
        if len(vals) < 3:
            result["problems"].append("в карточке не хватает строк")
    except StopIteration:
        result["problems"].append("нет блока «Карточка»")
    try:
        pidx = next(i for i, l in enumerate(lines) if l.strip() == "Портрет")
        result["scene"] = _block_after(lines, pidx + 1, ["Руна:"])
        rune = next((l.strip()[len("Руна:"):].strip() for l in lines if l.strip().startswith("Руна:")), "")
        result["rune"] = rune
    except StopIteration:
        result["problems"].append("нет блока «Портрет»")
    return result


def check_lengths(parsed):
    """Список блоков с ошибкой длины. Пустой список – всё в границах ТЗ."""
    report = []
    for key, (lo, hi) in TEXT_LIMITS.items():
        t = parsed["texts"].get(key, "")
        n = len(t)
        ok = lo <= n <= hi
        report.append((key, n, f"{lo}–{hi}", ok))
    for key, (lo, hi) in TALISMAN_LIMITS.items():
        t = parsed["talisman"].get(key, "")
        n = len(t)
        ok = lo <= n <= hi
        report.append(("карточка: " + key, n, f"{lo}–{hi}", ok))
    return report
