from __future__ import annotations

from typing import TYPE_CHECKING

from ...regions.scenarios.ScenarioAgeRegions import ScenarioAgeEntrance, ScenarioAgeEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from ..Rules import Rules


class ScenarioAgeRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, ScenarioAgeEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: ScenarioAgeEntrance) -> Rule | None:
        if entrance.kind == ScenarioAgeEntranceKind.advance:
            return self.logic.for_scenario(entrance.scenario).ages.can_advance_in_run(entrance.age)
        if entrance.kind in (ScenarioAgeEntranceKind.started_in, ScenarioAgeEntranceKind.reached,
                             ScenarioAgeEntranceKind.global_age, ScenarioAgeEntranceKind.global_advanced):
            return None
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")
