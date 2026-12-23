from __future__ import annotations

from typing import TYPE_CHECKING

from ...regions.scenarios.ScenarioBuildingRegions import (
    ScenarioBuildingEntrance,
    ScenarioBuildingEntranceKind,
)

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from ..Rules import Rules


class ScenarioBuildingRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, ScenarioBuildingEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: ScenarioBuildingEntrance) -> Rule | None:
        scenario = self.logic.for_scenario(entrance.scenario)
        if entrance.kind == ScenarioBuildingEntranceKind.standing:
            return scenario.starting_state.starts_with_building[entrance.building]
        if entrance.kind == ScenarioBuildingEntranceKind.paid_for:
            return scenario.buildings.can_build_paid_for(entrance.building)
        if entrance.kind == ScenarioBuildingEntranceKind.seeded:
            return scenario.buildings.can_build_seeded(entrance.building)
        if entrance.kind == ScenarioBuildingEntranceKind.global_built:
            return scenario.buildings.can_build(entrance.building)
        if entrance.kind == ScenarioBuildingEntranceKind.global_building:
            return None
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")
