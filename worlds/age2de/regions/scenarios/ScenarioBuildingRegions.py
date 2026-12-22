from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, Region

from ...locations.Buildings import Age2BuildingData
from ...locations.Scenarios import Age2ScenarioData

if TYPE_CHECKING:
    from ...logic.ScenarioLogic import ScenarioLogic
    from ..Regions import Regions


def scenario_building(scenario: Age2ScenarioData, building: Age2BuildingData) -> str:
    return f"{scenario.scenario_name}: {building.item.item_name}"


def scenario_built(scenario: Age2ScenarioData, building: Age2BuildingData) -> str:
    return f"{scenario.scenario_name}: Built {building.item.item_name}"


class ScenarioBuildingEntranceKind:
    standing = "standing"
    paid_for = "paid for"
    seeded = "seeded"
    built = "built"
    to_global = "to global"
    built_to_global = "built to global"


class ScenarioBuildingEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, scenario: Age2ScenarioData,
                 building: Age2BuildingData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.scenario = scenario
        self.building = building
        self.kind = kind


class ScenarioBuildingRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world

    def add_building_regions(self, scenario_logic: ScenarioLogic, scenario_region: Region,
                   building: Age2BuildingData) -> None:
        scenario = scenario_logic.scenario
        region = self.add_building_region(scenario_region, building, scenario)
        built_region = self.add_built_region(scenario_logic, scenario_region, building, scenario, region)
        self.add_global_entrances(building, scenario, region, built_region)

    def add_global_entrances(self, building, scenario, region, built_region):
        globals_ = self.regions.buildings.building_regions
        if building in globals_:
            self.add_global_building_entrance(scenario, building, region, globals_[building])
        built_globals = self.regions.buildings.built_regions
        if building in built_globals:
            self.add_global_built_entrance(scenario, building, built_region, built_globals[building])

    def add_built_region(self, scenario_logic, scenario_region, building, scenario, region):
        built_region = self.regions.add_region(scenario_built(scenario, building))
        self.add_built_entrance(scenario, building, built_region, region)
        self.add_paid_for_entrance(scenario, building, scenario_region, built_region)
        if scenario_logic.buildings.pays_with_seed(building):
            self.add_seeded_entrance(scenario, building, scenario_region, built_region)
        return built_region

    def add_building_region(self, scenario_region, building, scenario):
        region = self.regions.add_region(scenario_building(scenario, building))
        self.add_standing_entrance(scenario, building, scenario_region, region)
        return region

    def add_standing_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                              source: Region, region: Region) -> None:
        name = f"{scenario_building(scenario, building)} standing"
        entrance = ScenarioBuildingEntrance(self.world.player, name, source, scenario,
                                            building, ScenarioBuildingEntranceKind.standing)
        self.regions.add_entrance(entrance, region)

    def add_paid_for_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                              source: Region, region: Region) -> None:
        name = f"{scenario_building(scenario, building)} paid for"
        entrance = ScenarioBuildingEntrance(self.world.player, name, source, scenario,
                                            building, ScenarioBuildingEntranceKind.paid_for)
        self.regions.add_entrance(entrance, region)

    def add_seeded_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                            source: Region, region: Region) -> None:
        name = f"{scenario_building(scenario, building)} seeded"
        entrance = ScenarioBuildingEntrance(self.world.player, name, source, scenario,
                                            building, ScenarioBuildingEntranceKind.seeded)
        self.regions.add_entrance(entrance, region)

    def add_built_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                           source: Region, region: Region) -> None:
        name = f"{scenario_building(scenario, building)} built"
        entrance = ScenarioBuildingEntrance(self.world.player, name, source, scenario,
                                            building, ScenarioBuildingEntranceKind.built)
        self.regions.add_entrance(entrance, region)

    def add_global_building_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                               source: Region, region: Region) -> None:
        name = f"{building.item.item_name} in {scenario.scenario_name}"
        entrance = ScenarioBuildingEntrance(self.world.player, name, source, scenario,
                                            building, ScenarioBuildingEntranceKind.to_global)
        self.regions.add_entrance(entrance, region)

    def add_global_built_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                                     source: Region, region: Region) -> None:
        name = f"Built {building.item.item_name} in {scenario.scenario_name}"
        entrance = ScenarioBuildingEntrance(self.world.player, name, source, scenario,
                                            building, ScenarioBuildingEntranceKind.built_to_global)
        self.regions.add_entrance(entrance, region)
