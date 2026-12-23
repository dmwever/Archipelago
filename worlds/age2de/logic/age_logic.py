from __future__ import annotations
from typing import TYPE_CHECKING


from ..locations.Ages import Age2AgeData
from rule_builder.rules import Has, Rule, True_



if TYPE_CHECKING:
    from .. import Age2World
    from .Logic import Logic
    
class AgeLogic:
    
    def __init__(self, logic: 'Logic', world: Age2World):
        self.logic = logic
        self.world = world

    def has_age(self, age: Age2AgeData) -> Rule:
        if age not in self.world.pool.ages.shuffled:
            return True_()
        return Has(age.item.item_name)