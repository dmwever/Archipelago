from __future__ import annotations

from typing import TYPE_CHECKING

from ...regions.scenarios.ScenarioUnitRegions import ScenarioUnitEntrance, ScenarioUnitEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from ..Rules import Rules


class ScenarioUnitRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, ScenarioUnitEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: ScenarioUnitEntrance) -> Rule | None:
        units = self.logic.for_scenario(entrance.scenario).units
        if entrance.kind == ScenarioUnitEntranceKind.trained:
            if self.world.pool.units.is_villager(entrance.unit):
                return units.can_train_villager_where_it_stands()
            return units.can_train_where_it_stands(entrance.unit)
        if entrance.kind == ScenarioUnitEntranceKind.at_the_start:
            return units.survives_caveman(entrance.unit)
        if entrance.kind == ScenarioUnitEntranceKind.granted:
            return units.is_handed_over(entrance.unit)
        if entrance.kind == ScenarioUnitEntranceKind.first_town_center:
            return units.comes_with_first_town_center(entrance.unit)
        if entrance.kind == ScenarioUnitEntranceKind.global_unit:
            return None
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")
