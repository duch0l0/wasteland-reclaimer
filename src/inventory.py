"""Инвентарь героя (крафт убран 06.12: расходники — у торговцев и в луте, улучшения — у мастеров)."""


class Inventory:
    def __init__(self):
        self.items = {}  # name -> count
        self.on_add = None  # колбэк (имя, сколько) — игра так узнаёт о новых вещах

    def add(self, name, count=1):
        self.items[name] = self.items.get(name, 0) + count
        if self.on_add:
            self.on_add(name, count)

    def has(self, name, count=1):
        return self.items.get(name, 0) >= count

    def remove(self, name, count=1):
        self.items[name] = max(0, self.items.get(name, 0) - count)

    def count(self, name):
        return self.items.get(name, 0)

    def nonzero(self):
        return {k: v for k, v in self.items.items() if v > 0}
