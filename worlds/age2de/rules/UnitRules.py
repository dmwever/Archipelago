from __future__ import annotations

from typing import TYPE_CHECKING

from rule_builder.rules import False_, True_

from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.Heroes import Age2HeroData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.Units import Age2UnitData
from ..locations.VillagerJobs import Age2VillagerJobData
from ..regions.UnitRegions import UnitEntrance, UnitEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from ..logic.ScenarioLogic import ScenarioLogic
    from .Rules import Rules


class UnitRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, UnitEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)
        for region in self.world.regions.units.unit_regions.values():
            for location in region.unit_locations:
                rule = self.location_rule(location)
                if isinstance(rule, True_):
                    continue
                self.world.set_rule(self.world.get_location(location.location_name), rule)

    def rule_for(self, entrance: UnitEntrance) -> Rule | None:
        if entrance.kind in (UnitEntranceKind.train, UnitEntranceKind.startup, UnitEntranceKind.town_center):
            return None
        if entrance.kind == UnitEntranceKind.trigger:
            return self.trigger_rule(entrance.via, entrance.target)
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")

    def scenario_logic(self, scenario) -> ScenarioLogic:
        try:
            return self.logic.for_scenario(scenario)
        except KeyError:
            raise KeyError(f"{scenario.scenario_name} is not in this playthrough") from None

    def trigger_rule(self, scenario, target) -> Rule:
        logic = self.scenario_logic(scenario)
        if isinstance(target, (Age2HeroData, Age2EscortUnitData)):
            # No line to gather tiers from - the grant is the thing itself.
            return logic.obtains_unit(target)
        rule: Rule | None = None
        for grant in scenario.trigger_units:
            if not isinstance(grant, Age2UnitData) or grant.line is not target:
                continue
            obtained = logic.obtains_unit(grant)
            rule = obtained if rule is None else rule | obtained
        return rule if rule is not None else False_()

    def location_rule(self, location) -> Rule:
        units = self.logic.units
        if isinstance(location, Age2VillagerJobData):
            return units.can_do_job_anywhere(location)
        if isinstance(location, (Age2HeroData, Age2EscortUnitData)):
            return units.is_granted_anywhere(location)
        if self.world.pool.units.is_villager_location(location):
            return units.can_get_villager_anywhere()
        if isinstance(location, Age2UnitLineData):
            return units.can_own_line_anywhere(location)
        return units.can_own_anywhere(location)
