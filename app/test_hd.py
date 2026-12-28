"""Проверка бодиграфа на карте, сверенной раньше: 05.06.1988, 10:15, Москва.

Запуск: python test_hd.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hd_chart as H  # noqa: E402

ch = H.calculate("05.06.1988", "10:15", "Europe/Moscow")
print(H.summary_text(ch))
assert ch["birth_utc"] == "1988-06-05 06:15", ch["birth_utc"]
assert ch["type"] == "Манифестор"
assert ch["authority"] == "Эмоциональный"
assert ch["profile"] == "4/6"
assert ch["definition"] == "разделённое"
assert ch["channels"] == ["12-22", "35-36", "47-64"], ch["channels"]
assert ch["cross_gates"] == "35/5 | 63/64", ch["cross_gates"]
assert sorted(ch["centers_defined"]) == ["Аджна", "Голова", "Горло", "Эмоциональный"]

# неизвестное время: та же дата, пометка и предупреждение
u = H.calculate("05.06.1988", "", "Europe/Moscow")
assert u["time_known"] is False
assert "ВНИМАНИЕ" in H.summary_text(u)

# ошибки ввода
for bad in [("5/6/1988", "10:15"), ("05.06.1988", "25:00"), ("05.06.1988", "10-15")]:
    try:
        H.calculate(bad[0], bad[1], "Europe/Moscow")
        raise SystemExit(f"ошибка: принято {bad}")
    except ValueError as e:
        print("отклонено:", e)

# пояс с историей: в июне 1988 в Москве было летнее время (UTC+4),
# в Новосибирске – UTC+8, поэтому 10:15 там – это 02:15 UTC
n = H.calculate("05.06.1988", "10:15", "Asia/Novosibirsk")
assert n["birth_utc"] == "1988-06-05 02:15", n["birth_utc"]
print("OK")
