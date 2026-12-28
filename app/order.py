"""Заказ: данные одного участника и его карты."""
from dataclasses import dataclass, field

from cards import CARD_NAMES, draw


@dataclass
class Participant:
    first_name: str
    last_name: str
    birth_date: str            # ДД.ММ.ГГГГ
    birth_place: str
    birth_time: str = ""       # пусто, если неизвестно
    relation: str = ""         # семья, друзья, пара, команда
    is_child: bool = False     # до 14 лет
    parent_consent: bool = False
    cards: list = field(default_factory=list)  # ключи карт по порядку

    def validate(self):
        errs = []
        if not self.first_name or not self.last_name:
            errs.append("нужны имя и фамилия")
        if not self.birth_date:
            errs.append("нужна дата рождения")
        if not self.birth_place:
            errs.append("нужно место рождения")
        if self.is_child and not self.parent_consent:
            errs.append("для ребёнка нужна отметка о согласии родителя")
        return errs

    def deal(self, count=4, used=()):
        """Вытягивает карты; карты из used (например, у других участников группы) не берутся."""
        self.cards = draw(count, exclude=used)
        return self.cards

    def card_names(self):
        return [CARD_NAMES[k] for k in self.cards]
