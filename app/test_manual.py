"""Проверка ручного режима: сборка промптов и разбор ответа. python test_manual.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import manual as M  # noqa: E402
from cards import CARD_NAMES  # noqa: E402
from hd_chart import calculate  # noqa: E402
from order import Participant  # noqa: E402

p = Participant("Наталия", "Филиппова", "05.06.1988", "Москва", birth_time="10:15",
                birth_tz="Europe/Moscow", features="голова чуть запрокинута, косой пробор, веснушки")
p.chart = calculate(p.birth_date, p.birth_time, p.birth_tz)
cards = ["empress", "ten_of_pentacles", "nine_of_wands", "six_of_wands"]
names = [CARD_NAMES[k] for k in cards]

a = M.analysis_prompt(p, names)
assert "=== ДАННЫЕ ЗАКАЗА (заполняю я) ===" in a and "=== ШАГ 1. ПРОВЕРКА ДАННЫХ ===" in a
assert "Наталия Филиппова" in a and "Манифестор" in a
assert "Карта 1, «Личность»: Императрица" in a and "Карта 4, «Послание на год»: Шестёрка жезлов" in a
assert "Личность: Солнце 35.4" in a and "Дизайн: Солнце 63.6" in a
assert "12-22" in a and "Транзиты года: не посчитаны" in a
assert "Род в тексте (женский / мужской), для ребёнка указать возраст: не указан, спросить" in a
print("разбор, данные вставлены: OK")

pt = M.portrait_prompt(p, "Императрица", scene="")
assert "[НАЗВАНИЕ КАРТЫ]" not in pt and "Императрица" in pt
assert "Приметы: голова чуть запрокинута" in pt
assert "[Если есть готовая сцена" not in pt and "[Если есть, изображение 3" not in pt
print("портрет без сцены: OK, оставшиеся скобки:", M.leftover_brackets(pt))
pt2 = M.portrait_prompt(p, "Императрица", scene="Женщина у трона, гранат в руке.")
assert "Женщина у трона, гранат в руке." in pt2
print("портрет со сценой: OK")

# ответ нейросети в формате промпта 1
def filler(n):
    s = "Это тестовый текст для проверки длины. "
    out = (s * (n // len(s) + 2))[:n]
    return out.rstrip() + "."

resp = f"""[Наталия Филиппова]
Личность · Императрица
{filler(1100)}
Скрытая сторона · Десятка пентаклей
{filler(1200)}
Прогноз на 2027 год · Девятка жезлов
{filler(1400)}
Послание на год · Шестёрка жезлов
{filler(1200)}
Карточка
Сначала тишина внутри.
{filler(260)}
Пусть в новом году у вас будет тёплый дом.
Портрет
Женщина у трона, гранат в руке.
Руна: Беркана
"""
parsed = M.parse_response(resp)
print("проблемы разбора:", parsed["problems"] or "нет")
assert not parsed["problems"], parsed["problems"]
assert parsed["texts"]["Личность"].startswith("Это тестовый текст")
assert parsed["rune"] == "Беркана"
assert parsed["scene"] == "Женщина у трона, гранат в руке."
for row in M.check_lengths(parsed):
    print(row)
assert all(len(parsed["texts"][k]) > 0 for k in M.TEXT_LIMITS)
assert parsed["talisman"]["главная фраза"] == "Сначала тишина внутри."
print("OK")
