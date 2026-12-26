from __future__ import annotations

from typing import TYPE_CHECKING

from rule_builder.rules import False_, Has, Or, Rule, True_

from ...locations.Techs import Age2TechData

if TYPE_CHECKING:
    from ..ScenarioLogic import ScenarioLogic


class ScenarioTechLogic:
    def __init__(self, scenario: 'ScenarioLogic'):
        self.scenario = scenario
        self.logic = scenario.logic
        self.world = scenario.logic.world

    def can_research(self, tech: Age2TechData) -> Rule:
        return self.scenario.obtains_tech(tech) | self.researches(tech)

    def researches(self, tech: Age2TechData) -> Rule:
        if not self._researchable(tech):
            return False_()
        return self.can_pay_for(tech)

    def _researchable(self, tech: Age2TechData) -> bool:
        if not self.scenario.civilization.researches(tech):
            return False
        if tech in self.scenario.scenario.excluded_techs:
            return False
        pool = self.world.pool
        if pool.techs.is_bonus_tech(self.scenario.scenario, tech):
            return pool.ages.starts_before(self.scenario.scenario, tech.age)
        return pool.techs.withheld_at_start(tech) or tech.age >= self.scenario.scenario.vanilla_age

    def can_pay_for(self, tech: Age2TechData) -> Rule:
        if self.world.pool.techs.is_bonus_tech(self.scenario.scenario, tech):
            return self.scenario.ages.can_research(tech.age)
        rule = self.scenario.economy.can_pay(tech.cost) & self.scenario.ages.can_advance(tech.age)
        if tech.buildings:
            rule = rule & Or(*[self.scenario.has_building(building)
                               for building in tech.buildings])
        return rule

    def has_researched(self, tech: Age2TechData) -> Rule:
        if not self.scenario.civilization.researches(tech):
            return False_()
        if tech in self.scenario.scenario.excluded_techs:
            return False_()   # the scenario forbids it
        if self.world.pool.techs.researched_at_start(self.scenario.scenario, tech):
            return True_()
        rule = self.can_research(tech)
        if self.world.pool.techs.includes(tech):
            rule = rule & Has(tech.item.item_name)
        return rule
