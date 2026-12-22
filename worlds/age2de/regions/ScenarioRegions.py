from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, Region

from ..locations import Locations
from ..locations.Buildings import Age2BuildingData
from ..locations.Players import TRADE_BUILDINGS
from ..locations.Scenarios import Age2ScenarioData
from .scenarios.ScenarioBuildingRegions import ScenarioBuildingRegions

if TYPE_CHECKING:
    from ..logic.Logic import Logic
    from .Regions import Regions


class ScenarioEntranceKind:
    start = "start"


class ScenarioEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, scenario: Age2ScenarioData,
                 kind: str) -> None:
        super().__init__(player, name, parent)
        self.scenario = scenario
        self.kind = kind


class ScenarioRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.scenario_regions: dict[Age2ScenarioData, Region] = {}
        self.buildings = ScenarioBuildingRegions(regions)

    def add_scenario_region(self, scenario: Age2ScenarioData, source: Region) -> Region:
        region = self.regions.add_region(scenario.scenario_name)
        self.add_scenario_start_entrance(scenario, source, region)
        self.scenario_regions[scenario] = region

        self._add_scenario_locations(scenario, region)
        self._add_victory_event(scenario, region)
        self._add_player_events(scenario, region)
        return region

    def add_scenario_start_entrance(self, scenario: Age2ScenarioData, source: Region,
                                    region: Region) -> None:
        name = scenario.scenario_name
        entrance = ScenarioEntrance(self.world.player, name, source, scenario,
                                    ScenarioEntranceKind.start)
        self.regions.add_entrance(entrance, region)

    def set_rules(self, scenario: Age2ScenarioData, logic: Logic) -> None:
        scenario_logic = logic.for_scenario(scenario)
        region = self.scenario_regions[scenario]
        for building in Age2BuildingData:
            self.buildings.add_building_regions(scenario_logic, region, building)
        self.regions.techs.add_scenario_entrances(scenario_logic, region)

    def _add_player_events(self, scenario: Age2ScenarioData, region: Region):
        for player in scenario.players:
            if player.defeatable:
                region.add_event(player.defeat_event(scenario.scenario_name), show_in_spoiler=False)
            for building in TRADE_BUILDINGS:
                if self.world.options.partner_trade.needs_guard_event(player, building):
                    region.add_event(player.guard_event(scenario.scenario_name, building),
                                     show_in_spoiler=False)

    def _add_victory_event(self, scenario: Age2ScenarioData, region: Region):
        if scenario.scenario_name in Locations.VICTORY_SCENARIO_LOCATIONS:
            region.add_event("Complete " + scenario.scenario_name,
                             scenario.scenario_name + ": Unlock Next Scenario",
                             show_in_spoiler=False)

    def _add_scenario_locations(self, scenario: Age2ScenarioData, region: Region):
        for location in Locations.REGION_TO_LOCATIONS.get(scenario.scenario_name, ()):
            if self.world.pool.scenarios.includes_location(location):
                self.regions.add_location(region, location.global_name(), location.id)
