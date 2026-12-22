from __future__ import annotations

from typing import TYPE_CHECKING

from ..regions.scenarios.ScenarioBuildingRegions import (
    ScenarioBuildingEntrance,
    ScenarioBuildingEntranceKind,
)

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from .Rules import Rules


RULED = (
    ScenarioBuildingEntranceKind.standing,
    ScenarioBuildingEntranceKind.paid_for,
    ScenarioBuildingEntranceKind.seeded,
)


class BuildingRules:

    def __init__(self, rules: 'Rules'):
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self):
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, ScenarioBuildingEntrance) and entrance.kind in RULED:
                self.world.set_rule(entrance, self.rule_for(entrance))

    def rule_for(self, entrance: ScenarioBuildingEntrance) -> Rule:
        scenario = self.logic.for_scenario(entrance.scenario)
        if entrance.kind == ScenarioBuildingEntranceKind.standing:
            return scenario.starting_state.starts_with_building[entrance.building]
        if entrance.kind == ScenarioBuildingEntranceKind.paid_for:
            return scenario.buildings.can_build_paid_for(entrance.building)
        return scenario.buildings.can_build_seeded(entrance.building)
