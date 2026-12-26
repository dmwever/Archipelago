from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, override

from rule_builder.rules import Rule

from .EconomyRoute import Strength, Yield
from ...locations.Scenarios import Age2ScenarioData

if TYPE_CHECKING:
    from ... import Age2World


@dataclass
class YieldRead(Rule["Age2World"], game="Age Of Empires II: Definitive Edition"):
    scenario: Age2ScenarioData
    made: Yield
    strength: Strength

    @override
    def _instantiate(self, world: "Age2World") -> Rule.Resolved:
        logic = world.rules.logic
        economy = logic.for_scenario(self.scenario).economy
        key = (self.scenario, self.made, self.strength)
        if key in logic.yields_open:
            return economy.region(self.made, self.strength).resolve(world)
        logic.yields_open.add(key)
        try:
            return economy.yields(self.made, self.strength).resolve(world)
        finally:
            logic.yields_open.discard(key)
