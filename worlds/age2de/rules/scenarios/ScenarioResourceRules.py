from __future__ import annotations

from typing import TYPE_CHECKING

from rule_builder.rules import And, CanReachRegion, Rule

from ...regions.scenarios.ScenarioResourceRegions import (
    Economy,
    ScenarioResourceEntrance,
    ScenarioResourceRegion,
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
        self.route_entrances: dict[tuple[Age2ScenarioData, Economy, str], list[ScenarioResourceEntrance]] = {}

    def set_rules(self) -> None:
        resources = self.world.regions.scenarios.resources
        for scenario, scenario_region in self.world.regions.scenarios.scenario_regions.items():
            if scenario.fixed_force:
                continue
            for economy, routes in self.routes_by_economy(scenario):
                for route in routes:
                    self.route_entrances[(scenario, economy, route.name)] = resources.add_route_entrances(
                        scenario_region, route, economy)
            self.set_scenario_rules(scenario)

    def set_scenario_rules(self, scenario: Age2ScenarioData) -> None:
        for economy, routes in self.routes_by_economy(scenario):
            for route in routes:
                rule = self.running(scenario, route, economy)
                for entrance in self.route_entrances[(scenario, economy, route.name)]:
                    self.world.set_rule(entrance, rule)

    def routes_by_economy(self, scenario: Age2ScenarioData) -> tuple[tuple[Economy, tuple[EconomyRoute, ...]], ...]:
        routes = self.logic.for_scenario(scenario).routes
        return (
            (Economy.WHOLE, routes.every_route()),
            (Economy.NEEDING_NO_DEFENCE, tuple(routes.ungated_routes())),
        )

    def running(self, scenario: Age2ScenarioData, route: EconomyRoute, economy: Economy) -> Rule:
        needs = [
            CanReachRegion(ScenarioResourceRegion.region_name(scenario, made, strength, economy))
            for made, strength in route.needs.items()
        ]
        if not needs:
            return route.leaf
        return And(route.leaf, *needs)
