from __future__ import annotations

from typing import TYPE_CHECKING

from ..regions.BuildingRegions import BuildingEntrance, BuildingEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from .Rules import Rules


class BuildingRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, BuildingEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: BuildingEntrance) -> Rule | None:
        if entrance.kind == BuildingEntranceKind.built:
            return None
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")
