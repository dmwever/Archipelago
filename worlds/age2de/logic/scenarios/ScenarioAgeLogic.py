from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Callable

from rule_builder.rules import CanReachRegion, False_, Has, Rule, True_

from ...items.Items import Resource
from ...locations.Ages import Age2AgeData
from ...locations.Buildings import Age2BuildingData
from ...regions.scenarios.ScenarioAgeRegions import ScenarioAgeRegion
from ..built_once import built_once
from ..custom_logic.Named import Named
from ..custom_logic.AgeUpRequirement import AGE_UP_BUILDINGS, AgeUpRequirement

if TYPE_CHECKING:
    from ..ScenarioLogic import ScenarioLogic


class ScenarioAgeLogic:
    def __init__(self, scenario: 'ScenarioLogic'):
        self.scenario = scenario
        self.logic = scenario.logic
        self.world = scenario.logic.world

    @built_once
    def can_reach(self, age: Age2AgeData) -> Rule:
        """Advance to it here and pay for it: what a victory or an army asks of an age."""
        label = f"can reach the {age.age_name}"
        if self.scenario.scenario.fixed_force or age > self.scenario.scenario.max_age:
            return self.scenario.named(label, False_())
        ages = self.world.pool.ages
        if age < ages.starts_in(self.scenario.scenario) and not ages.dark_start:
            return self.scenario.named(label, False_())
        return self.scenario.named(label, self.can_advance(age))

    @functools.cached_property
    def start_age(self) -> Age2AgeData:
        """The age the scenario starts paying its advance from: the Dark Age when every scenario
        starts there."""
        return self.world.pool.ages.start_age(self.scenario.scenario)

    def has_started_in(self, age: Age2AgeData) -> Rule:
        if self.scenario.scenario.fixed_force or age > self.start_age:
            return False_()
        return True_()

    def has_age_up_buildings(self, age: Age2AgeData, has: Callable[[Age2BuildingData], Rule]) -> Rule:
        return AgeUpRequirement.from_buildings(
            has,
            age,
            list(AGE_UP_BUILDINGS[age]),
        )

    def has_seed_item(self, age: Age2AgeData) -> Rule:
        if age.seed_item not in self.world.pool.resources.seeds:
            return False_()
        return Has(age.seed_item.item_name)

    @built_once
    def can_advance(self, age: Age2AgeData) -> Rule:
        if self.scenario.scenario.fixed_force or age > self.scenario.scenario.max_age:
            return False_()
        if age <= self.start_age:
            return True_()
        label = f"{self.scenario.scenario.scenario_name} reached {age.age_name}"
        return Named(CanReachRegion(ScenarioAgeRegion.region_name(self.scenario.scenario, age)), label=label)

    @built_once
    def can_advance_in_run(self, age: Age2AgeData) -> Rule:
        castle = Age2BuildingData.CASTLE if age is Age2AgeData.IMPERIAL else None
        age_up = AgeUpRequirement.from_buildings(
            self.scenario.has_building,
            age,
            list(AGE_UP_BUILDINGS[age]),
            castle,
        )
        before = Age2AgeData(age.value - 1)
        return (
            self.logic.ages.has_age(age)
            & self._advance_price(age)
            & self.scenario.has_building(Age2BuildingData.TOWN_CENTER)
            & age_up
            & self.can_advance(before)
        )

    def _advance_price(self, age: Age2AgeData) -> Rule:
        economy = self.scenario.economy
        if age is Age2AgeData.FEUDAL:
            return economy.can_pay_some([Resource.FOOD]) | self.has_seed_item(age)
        if age is Age2AgeData.CASTLE:
            return economy.can_sustain([Resource.FOOD]) & economy.can_pay_some([Resource.GOLD])
        return economy.can_pay(age.cost)

    def can_research(self, age: Age2AgeData) -> Rule:
        ages = self.world.pool.ages
        if age <= ages.starts_in(self.scenario.scenario) and not ages.dark_start:
            return False_()
        return self.can_advance(age)
