"""Проверка колоды и заказа: python test_cards.py <папка с картами>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cards import CARD_NAMES, BACK_FILE, check_deck, draw  # noqa: E402
from order import Participant  # noqa: E402

deck = sys.argv[1]
assert len(CARD_NAMES) == 78
print("не хватает в папке:", check_deck(deck) or "ничего")
assert len(set(CARD_NAMES.values())) == 78, "русские названия не уникальны"

for _ in range(1000):
    assert len(set(draw(4))) == 4, "повтор внутри расклада"

p = Participant("Анна", "Иванова", "01.01.1990", "Москва", is_child=True)
print("без согласия родителя:", p.validate())
p.parent_consent = True
print("с согласием:", p.validate())
p.deal(4)
print("карты:", p.card_names())

p2 = Participant("Иван", "Иванов", "02.02.1985", "Казань")
p2.deal(4, used=p.cards)
print("в группе без повторов:", set(p.cards).isdisjoint(p2.cards))

p3 = Participant("Мария", "Петрова", "03.03.1970", "Самара")
p3.set_cards(["fool", "empress", "tower", "sun"])
print("вручную:", p3.card_names())
for bad in (["fool", "fool", "sun", "moon"], ["fool", "sun"], ["fool", "sun", "moon", "nope"]):
    try:
        p3.set_cards(bad)
        raise SystemExit("ошибка: неверный выбор принят " + str(bad))
    except ValueError as e:
        print("отклонено:", e)
print("OK")
