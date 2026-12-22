from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, Region

from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Techs import Age2TechData

if TYPE_CHECKING:
    from ..logic.ScenarioLogic import ScenarioLogic
    from .Regions import Regions


def tech_name(tech: Age2TechData) -> str:
    return tech.location_name.removeprefix("Research ")


class TechEntranceKind:
    at_building = "at"
    in_scenario = "in"


class TechEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, tech: Age2TechData, kind: str,
                 via: Age2BuildingData | Age2ScenarioData) -> None:
        super().__init__(player, name, parent)
        self.tech = tech
        self.kind = kind
        self.via = via


class TechRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.tech_regions: dict[Age2TechData, Region] = {}

    def add_tech_region(self, tech: Age2TechData) -> None:
        techs = self.world.pool.techs
        region = self.regions.add_region(f"{tech_name(tech)} researched")
        self.regions.add_location(region, tech.location_name, tech.id)
        self.tech_regions[tech] = region
        for building, source in self.regions.buildings.building_regions.items():
            if tech in techs.by_building(building):
                self.add_building_entrance(tech, building, source, region)

    def add_scenario_entrances(self, scenario_logic: ScenarioLogic, scenario_region: Region) -> None:
        scenario = scenario_logic.scenario
        for tech in scenario_logic.starting_state.obtains_tech:
            if tech in self.tech_regions:
                self.add_scenario_entrance(tech, scenario, scenario_region, self.tech_regions[tech])

    def add_building_entrance(self, tech: Age2TechData, building: Age2BuildingData,
                              source: Region, region: Region) -> None:
        name = f"{tech_name(tech)} at {building.item.item_name}"
        entrance = TechEntrance(self.world.player, name, source, tech,
                                TechEntranceKind.at_building, building)
        self.regions.add_entrance(entrance, region)

    def add_scenario_entrance(self, tech: Age2TechData, scenario: Age2ScenarioData,
                              source: Region, region: Region) -> None:
        name = f"{tech_name(tech)} in {scenario.scenario_name}"
        entrance = TechEntrance(self.world.player, name, source, tech,
                                TechEntranceKind.in_scenario, scenario)
        self.regions.add_entrance(entrance, region)
