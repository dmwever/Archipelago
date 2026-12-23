from __future__ import annotations

from typing import TYPE_CHECKING

from rule_builder.rules import And, Rule

from ...logic.custom_logic.Named import RouteRuns
from ...regions.scenarios.ScenarioResourceRegions import (
    Economy,
    ScenarioResourceEntrance,
)

if TYPE_CHECKING:
    from ...logic.custom_logic.EconomyRoute import EconomyRoute
    from ...locations.Scenarios import Age2ScenarioData
    from ..Rules import Rules


class ScenarioResourceRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic
        self.route_entrances: dict[
            tuple[Age2ScenarioData, Economy, str],
            list[ScenarioResourceEntrance],
        ] = {}

    def set_rules(self) -> None:
        resources = self.world.regions.scenarios.resources
        for scenario, scenario_region in self.world.regions.scenarios.scenario_regions.items():
            if scenario.fixed_force:
                continue
            routes = self.logic.for_scenario(scenario).routes
            for economy in Economy:
                for route in economy.routes(routes):
                    self.route_entrances[(scenario, economy, route.name)] = (
                        resources.add_route_entrances(scenario_region, route, economy)
                    )
            self.set_scenario_rules(scenario)

    def set_scenario_rules(self, scenario: Age2ScenarioData) -> None:
        routes = self.logic.for_scenario(scenario).routes
        for economy in Economy:
            for route in economy.routes(routes):
                rule = self.running(scenario, route, economy)
                for entrance in self.route_entrances[(scenario, economy, route.name)]:
                    self.world.set_rule(entrance, rule)

    def running(self, scenario: Age2ScenarioData, route: EconomyRoute, economy: Economy) -> Rule:
        resources = self.logic.for_scenario(scenario).economy
        needs = [
            resources.region(made, strength, economy)
            for made, strength in route.needs.items()
        ]
        return RouteRuns(
            And(route.leaf, *needs) if needs else route.leaf,
            label=economy.runs_label(scenario, route),
            leaf=route.leaf,
        )
