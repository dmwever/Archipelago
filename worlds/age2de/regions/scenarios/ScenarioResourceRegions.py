from __future__ import annotations

import enum
from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ...locations.Scenarios import Age2ScenarioData
from ...logic.custom_logic.EconomyRoute import YIELDS, Strength, Yield

if TYPE_CHECKING:
    from ...logic.custom_logic.EconomyRoute import EconomyRoute
    from ...logic.scenarios.ScenarioRoutesLogic import ScenarioRoutesLogic
    from ..Regions import Regions
    from ..ScenarioRegions import ScenarioRegion


class Economy(enum.Enum):
    WHOLE = ""
    NEEDING_NO_DEFENCE = ", needing no defence"

    def routes(self, routes: ScenarioRoutesLogic) -> list[EconomyRoute]:
        if self is Economy.WHOLE:
            return list(routes.every_route())
        return list(routes.ungated_routes())

    def runs_label(self, scenario: Age2ScenarioData, route: EconomyRoute) -> str:
        if self is Economy.WHOLE:
            return f"{scenario.scenario_name} runs {route.name}"
        return f"{scenario.scenario_name}, ungated runs {route.name}"


class ScenarioResourceRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData, made: Yield,
                 strength: Strength, economy: Economy) -> None:
        super().__init__(self.region_name(scenario, made, strength, economy), player, multiworld)
        self.scenario = scenario
        self.made = made
        self.strength = strength
        self.economy = economy

    @staticmethod
    def noun(made: Yield, strength: Strength) -> str:
        word = made.name.capitalize()
        if strength is Strength.AT_SCALE:
            return f"{word} at Scale"
        return f"Some {word}"

    @staticmethod
    def region_name(scenario: Age2ScenarioData, made: Yield, strength: Strength, economy: Economy) -> str:
        return f"{scenario.scenario_name}: {ScenarioResourceRegion.noun(made, strength)}{economy.value}"


class ScenarioResourceEntranceKind:
    route = "route"
    at_scale = "at scale"


class ScenarioResourceEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, target: ScenarioResourceRegion, kind: str,
                 route: EconomyRoute | None = None) -> None:
        super().__init__(player, name, parent)
        self.scenario = target.scenario
        self.made = target.made
        self.strength = target.strength
        self.economy = target.economy
        self.kind = kind
        self.route = route


class ScenarioResourceRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.resource_regions: dict[tuple[Age2ScenarioData, Yield, Strength, Economy], ScenarioResourceRegion] = {}

    def create(self) -> None:
        for scenario_region in self.regions.scenarios.scenario_regions.values():
            if scenario_region.scenario.fixed_force:
                continue
            for economy in Economy:
                for made in YIELDS:
                    at_scale = self.add_region(scenario_region, made, Strength.AT_SCALE, economy)
                    some = self.add_region(scenario_region, made, Strength.SOME, economy)
                    self.add_at_scale_entrance(at_scale, some)

    def add_region(self, scenario_region: ScenarioRegion, made: Yield, strength: Strength,
                   economy: Economy) -> ScenarioResourceRegion:
        region = self.regions.add_scenario_resource_region(scenario_region.scenario, made, strength, economy)
        self.resource_regions[(scenario_region.scenario, made, strength, economy)] = region
        return region

    def add_at_scale_entrance(self, at_scale: ScenarioResourceRegion, some: ScenarioResourceRegion) -> None:
        name = (f"{some.scenario.scenario_name}: {some.noun(some.made, Strength.SOME)} from "
                f"{at_scale.noun(at_scale.made, Strength.AT_SCALE)}{some.economy.value}")
        entrance = ScenarioResourceEntrance(self.world.player, name, at_scale, some,
                                            ScenarioResourceEntranceKind.at_scale)
        self.regions.add_entrance(entrance, some)

    def add_route_entrances(self, scenario_region: ScenarioRegion, route: EconomyRoute,
                            economy: Economy) -> list[ScenarioResourceEntrance]:
        entrances = []
        for made, strength in route.yields.items():
            target = self.resource_regions[(scenario_region.scenario, made, strength, economy)]
            name = (f"{target.scenario.scenario_name}: {target.noun(made, strength)} from "
                    f"{route.name}{economy.value}")
            entrance = ScenarioResourceEntrance(self.world.player, name, scenario_region, target,
                                                ScenarioResourceEntranceKind.route, route)
            entrances.append(self.regions.add_entrance(entrance, target))
        return entrances

