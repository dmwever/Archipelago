from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Techs import Age2TechData

if TYPE_CHECKING:
    from ..logic.ScenarioLogic import ScenarioLogic
    from .BuildingRegions import BuildingRegion
    from .Regions import Regions
    from .ScenarioRegions import ScenarioRegion


class TechRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, tech: Age2TechData) -> None:
        self.tech_name = tech.location_name.removeprefix("Research ")
        super().__init__(f"{self.tech_name} researched", player, multiworld)
        self.tech = tech


class TechEntranceKind:
    at_building = "at"
    in_scenario = "in"


class TechEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, tech: Age2TechData,
                 via: Age2BuildingData | Age2ScenarioData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.tech = tech
        self.via = via
        self.kind = kind


class TechRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.tech_regions: dict[Age2TechData, TechRegion] = {}

    def create(self) -> None:
        for tech in self.world.pool.techs.shuffled:
            self.create_tech_region(tech)

    def create_tech_region(self, tech: Age2TechData) -> None:
        techs = self.world.pool.techs
        region = self.regions.add_tech_region(tech)
        self.regions.add_location(region, tech.location_name, tech.id)
        self.tech_regions[tech] = region
        for building, source in self.regions.buildings.building_regions.items():
            if tech in techs.by_building(building):
                self.add_building_entrance(source, region)

    def add_scenario_entrances(self, scenario_logic: ScenarioLogic, source: ScenarioRegion) -> None:
        for tech in scenario_logic.starting_state.obtains_tech:
            if tech in self.tech_regions:
                self.add_scenario_entrance(source, self.tech_regions[tech])

    def add_building_entrance(self, source: BuildingRegion, target: TechRegion) -> None:
        name = f"{target.tech_name} at {source.name}"
        entrance = TechEntrance(self.world.player, name, source, target.tech, source.building,
                                TechEntranceKind.at_building)
        self.regions.add_entrance(entrance, target)

    def add_scenario_entrance(self, source: ScenarioRegion, target: TechRegion) -> None:
        name = f"{target.tech_name} in {source.name}"
        entrance = TechEntrance(self.world.player, name, source, target.tech, source.scenario,
                                TechEntranceKind.in_scenario)
        self.regions.add_entrance(entrance, target)
