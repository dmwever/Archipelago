from __future__ import annotations

from typing import TYPE_CHECKING

from rule_builder.rules import True_

from ..regions.TechRegions import TechEntrance, TechEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from .Rules import Rules


class TechRules:

    def __init__(self, rules: 'Rules'):
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self):
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, TechEntrance):
                rule = self.rule_for(entrance)
                if not isinstance(rule, True_):
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: TechEntrance) -> Rule:
        if entrance.kind == TechEntranceKind.at_building:
            return self.logic.can_research_anywhere(entrance.tech)
        return self.logic.for_scenario(entrance.via).obtains_tech(entrance.tech)
