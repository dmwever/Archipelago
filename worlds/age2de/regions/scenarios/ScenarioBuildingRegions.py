from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ...locations.Buildings import Age2BuildingData
from ...locations.Scenarios import Age2ScenarioData

if TYPE_CHECKING:
    from ..BuildingRegions import BuildingRegion, BuiltRegion
    from ..Regions import Regions
    from ..ScenarioRegions import ScenarioRegion


class ScenarioBuildingRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData,
                 building: Age2BuildingData) -> None:
        super().__init__(self.region_name(scenario, building), player, multiworld)
        self.scenario = scenario
        self.building = building

    @staticmethod
    def region_name(scenario: Age2ScenarioData, building: Age2BuildingData) -> str:
        return f"{scenario.scenario_name}: {building.item.item_name}"


class ScenarioBuiltRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData,
                 building: Age2BuildingData) -> None:
        name = f"{scenario.scenario_name}: Built {building.item.item_name}"
        super().__init__(name, player, multiworld)
        self.scenario = scenario
        self.building = building


class ScenarioBuildingEntranceKind:
    standing = "standing"
    paid_for = "paid for"
    seeded = "seeded"
    built = "built"
    global_building = "global building"
    global_built = "global built"


class ScenarioBuildingEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, scenario: Age2ScenarioData,
                 building: Age2BuildingData, via: Age2ScenarioData | Age2BuildingData,
                 kind: str) -> None:
        super().__init__(player, name, parent)
        self.scenario = scenario
        self.building = building
        self.via = via
        self.kind = kind


class ScenarioBuilding:
    def __init__(self, regions: Regions, scenario_region: ScenarioRegion,
                 building: Age2BuildingData) -> None:
        self.regions = regions
        self.world = regions.world
        self.scenario = scenario_region.scenario
        self.scenario_region = scenario_region
        self.building = building

    def create(self) -> None:
        self.region = self.regions.add_scenario_building_region(self.scenario, self.building)
        self.built_region = self.regions.add_scenario_built_region(self.scenario, self.building)
        self.add_standing_entrance()
        self.add_built_entrance()
        self.add_paid_for_entrance()
        if self.world.pool.resources.pays_with_seed(self.building):
            self.add_seeded_entrance()
        buildings = self.regions.buildings
        if self.building in buildings.building_regions:
            self.add_global_building_entrance(buildings.building_regions[self.building])
        if self.building in buildings.built_regions:
            self.add_global_built_entrance(buildings.built_regions[self.building])

    def add_standing_entrance(self) -> None:
        name = f"{self.region.name} standing"
        entrance = ScenarioBuildingEntrance(self.world.player, name, self.scenario_region, self.scenario,
                                            self.building, self.scenario,
                                            ScenarioBuildingEntranceKind.standing)
        self.regions.add_entrance(entrance, self.region)

    def add_built_entrance(self) -> None:
        name = f"{self.region.name} built"
        entrance = ScenarioBuildingEntrance(self.world.player, name, self.built_region, self.scenario,
                                            self.building, self.building,
                                            ScenarioBuildingEntranceKind.built)
        self.regions.add_entrance(entrance, self.region)

    def add_paid_for_entrance(self) -> None:
        name = f"{self.region.name} paid for"
        entrance = ScenarioBuildingEntrance(self.world.player, name, self.scenario_region, self.scenario,
                                            self.building, self.scenario,
                                            ScenarioBuildingEntranceKind.paid_for)
        self.regions.add_entrance(entrance, self.built_region)

    def add_seeded_entrance(self) -> None:
        name = f"{self.region.name} seeded"
        entrance = ScenarioBuildingEntrance(self.world.player, name, self.scenario_region, self.scenario,
                                            self.building, self.scenario,
                                            ScenarioBuildingEntranceKind.seeded)
        self.regions.add_entrance(entrance, self.built_region)

    def add_global_building_entrance(self, target: BuildingRegion) -> None:
        name = f"{target.name} in {self.scenario_region.name}"
        entrance = ScenarioBuildingEntrance(self.world.player, name, self.region, self.scenario,
                                            self.building, self.scenario,
                                            ScenarioBuildingEntranceKind.global_building)
        self.regions.add_entrance(entrance, target)

    def add_global_built_entrance(self, target: BuiltRegion) -> None:
        name = f"{target.name} in {self.scenario_region.name}"
        entrance = ScenarioBuildingEntrance(self.world.player, name, self.built_region, self.scenario,
                                            self.building, self.scenario,
                                            ScenarioBuildingEntranceKind.global_built)
        self.regions.add_entrance(entrance, target)


class ScenarioBuildingRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world

    def create(self) -> None:
        for scenario, scenario_region in self.regions.scenarios.scenario_regions.items():
            for building in Age2BuildingData:
                if self.world.pool.buildings.can_stand(scenario, building):
                    ScenarioBuilding(self.regions, scenario_region, building).create()
