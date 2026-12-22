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
        self.player = regions.world.player

    def set_region(self, scenario_logic: ScenarioLogic, scenario_region: Region,
                   building: Age2BuildingData) -> None:
        scenario = scenario_logic.scenario
        region = self.regions.add_region(scenario_building(scenario, building))
        self.add_standing_entrance(scenario, building, scenario_region, region)
        built_region = self.regions.add_region(scenario_built(scenario, building))
        self.add_built_entrance(scenario, building, built_region, region)
        self.add_paid_for_entrance(scenario, building, scenario_region, built_region)
        globals_ = self.regions.buildings.globals
        if building in globals_:
            self.add_to_global_entrance(scenario, building, region, globals_[building])
        if scenario_logic.buildings.pays_with_seed(building):
            self.add_seeded_entrance(scenario, building, scenario_region, built_region)
        built_globals = self.regions.buildings.built
        if building in built_globals:
            self.add_built_to_global_entrance(scenario, building, built_region, built_globals[building])

    def add_standing_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                              source: Region, region: Region) -> None:
        self.add_entrance(scenario, building, source, region, ScenarioBuildingEntranceKind.standing,
                          f"{scenario_building(scenario, building)} standing")

    def add_paid_for_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                              source: Region, region: Region) -> None:
        self.add_entrance(scenario, building, source, region, ScenarioBuildingEntranceKind.paid_for,
                          f"{scenario_building(scenario, building)} paid for")

    def add_seeded_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                            source: Region, region: Region) -> None:
        self.add_entrance(scenario, building, source, region, ScenarioBuildingEntranceKind.seeded,
                          f"{scenario_building(scenario, building)} seeded")

    def add_built_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                           source: Region, region: Region) -> None:
        self.add_entrance(scenario, building, source, region, ScenarioBuildingEntranceKind.built,
                          f"{scenario_building(scenario, building)} built")

    def add_to_global_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                               source: Region, region: Region) -> None:
        self.add_entrance(scenario, building, source, region, ScenarioBuildingEntranceKind.to_global,
                          f"{building.item.item_name} in {scenario.scenario_name}")

    def add_built_to_global_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                                     source: Region, region: Region) -> None:
        self.add_entrance(scenario, building, source, region,
                          ScenarioBuildingEntranceKind.built_to_global,
                          f"Built {building.item.item_name} in {scenario.scenario_name}")

    def add_entrance(self, scenario: Age2ScenarioData, building: Age2BuildingData,
                     source: Region, region: Region, kind: str, name: str) -> None:
        self.regions.add_entrance(ScenarioBuildingEntrance(self.player, name, source, scenario,
                                                           building, kind), region)
