import logging
from typing import TYPE_CHECKING

from BaseClasses import Location
from rule_builder.rules import Rule
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Locations import SCENARIO_TO_SCENARIO_LOCATIONS, Age2ScenarioLocationData
from ..locations.Players import TRADE_BUILDINGS
from ..logic.ScenarioLogic import ScenarioLogic
from ..regions.ScenarioRegions import ScenarioEntrance, ScenarioEntranceKind

if TYPE_CHECKING:
    from .. import Age2World
    from .Rules import Rules

logger = logging.getLogger("Age2")


class ScenarioRules:
    scenario_logic: ScenarioLogic
    locations: dict[Age2ScenarioLocationData, Location]

    def __init__(self, rules: 'Rules', scenario: Age2ScenarioData):
        # Per instance, not per class: as a class attribute every scenario's rule
        # object shared one location dict, across slots as well as scenarios.
        self.locations = {}
        self.rules = rules
        self.logic = rules.logic
        self.world = rules.world
        self.scenario = scenario
        self.scenario_logic = rules.logic.for_scenario(scenario)
        for location in SCENARIO_TO_SCENARIO_LOCATIONS[scenario]:
            if not self.world.pool.scenarios.includes_location(location):
                continue
            try:
                self.locations[location] = self.world.get_location(location.global_name())
            except KeyError:
                logger.debug("%s is not in this playthrough.", location.global_name())
    
    def set_defeat_event_rules(self):
        for player in self.scenario.players:
            if not player.defeatable:
                continue
            event_name = player.defeat_event(self.scenario.scenario_name)
            event = self.world.get_location(event_name)
            self.world.set_rule(event, self.scenario_logic.player_logic.defeats(player))

    def set_guard_event_rules(self):
        for player in self.scenario.players:
            for building in TRADE_BUILDINGS:
                if not self.world.options.partner_trade.needs_guard_event(player, building):
                    continue
                event_name = player.guard_event(self.scenario.scenario_name, building)
                event = self.world.get_location(event_name)
                self.world.set_rule(
                    event, self.scenario_logic.player_logic.guards(player, building))

    def set_entrance_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, ScenarioEntrance) and entrance.scenario is self.scenario:
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)

    def rule_for(self, entrance: ScenarioEntrance) -> Rule | None:
        if entrance.kind in (ScenarioEntranceKind.unlock_campaign, ScenarioEntranceKind.complete):
            return self.scenario_logic.is_unlocked()
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")

    def set_rules(self):
        self.has_navy: Rule = self.scenario_logic.military.has_navy()
        self.has_military: Rule = self.scenario_logic.military.has_military()