from __future__ import annotations

from typing import TYPE_CHECKING

from ..regions.TechRegions import TechEntrance, TechEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from .Rules import Rules


class TechRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, TechEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: TechEntrance) -> Rule | None:
        if entrance.kind == TechEntranceKind.building:
            return self.logic.can_research_anywhere(entrance.tech)
        if entrance.kind == TechEntranceKind.scenario:
            return self.logic.for_scenario(entrance.via).obtains_tech(entrance.tech)
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")
