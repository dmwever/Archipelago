from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Location
from rule_builder.rules import True_

from ..Options import Techsanity


if TYPE_CHECKING:
    from .Rules import Rules


class TechRules:

    def __init__(self, rules: 'Rules'):
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self):
        if self.world.options.techsanity == Techsanity.option_none:
            return
        for tech in self.world.pool.techs.shuffled:
            location = self.world.get_location(tech.location_name)
            if self.logic.hands_over_anywhere(tech):
                self.host_outside_its_building(location)
            rule = self.logic.can_research_anywhere(tech)
            if isinstance(rule, True_):
                continue
            self.world.set_rule(location, rule)

    def host_outside_its_building(self, location: Location):
        origin = self.world.get_region(self.world.origin_region_name)
        location.parent_region.locations.remove(location)
        location.parent_region = origin
        origin.locations.append(location)
