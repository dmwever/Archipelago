from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ...locations.Buildings import Age2BuildingData
from ...locations.Scenarios import Age2ScenarioData
from ..UnitRegions import Unit

if TYPE_CHECKING:
    from ..Regions import Regions
    from ..ScenarioRegions import ScenarioRegion
    from ..UnitRegions import UnitRegion
    from .ScenarioBuildingRegions import ScenarioBuildingRegion


class ScenarioUnitRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData, unit: Unit) -> None:
        super().__init__(self.region_name(scenario, unit), player, multiworld)
        self.scenario = scenario
        self.unit = unit

    @staticmethod
    def region_name(scenario: Age2ScenarioData, unit: Unit) -> str:
        return f"{scenario.scenario_name}: {unit.unit_name}"


class ScenarioUnitEntranceKind:
    trained = "trained"
    at_the_start = "at the start"
    granted = "granted"
    first_town_center = "from the first Town Center"
    global_unit = "global unit"


class ScenarioUnitEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, scenario: Age2ScenarioData, unit: Unit,
                 via: Age2ScenarioData | Age2BuildingData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.scenario = scenario
        self.unit = unit
        self.via = via
        self.kind = kind


class ScenarioUnit:
    def __init__(self, regions: Regions, scenario_region: ScenarioRegion, unit: Unit,
                 trainable_buildings: list[ScenarioBuildingRegion]) -> None:
        self.regions = regions
        self.world = regions.world
        self.scenario = scenario_region.scenario
        self.scenario_region = scenario_region
        self.unit = unit
        self.trainable_buildings = trainable_buildings

    def create(self) -> None:
        self.region = self.regions.add_scenario_unit_region(self.scenario, self.unit)
        for building in self.trainable_buildings:
            self.add_trained_entrance(building)
        units = self.world.pool.units
        if units.startup_grants(self.scenario, self.unit):
            self.add_at_the_start_entrance()
        if units.trigger_grants(self.scenario, self.unit):
            self.add_granted_entrance()
        if units.town_center_grants(self.scenario, self.unit):
            self.add_first_town_center_entrance()
        self.add_global_unit_entrance(self.regions.units.unit_regions[self.unit])

    def add_trained_entrance(self, source: ScenarioBuildingRegion) -> None:
        name = f"{self.region.name} trained at {source.building.item.item_name}"
        entrance = ScenarioUnitEntrance(self.world.player, name, source, self.scenario, self.unit,
                                        source.building, ScenarioUnitEntranceKind.trained)
        self.regions.add_entrance(entrance, self.region)

    def add_at_the_start_entrance(self) -> None:
        name = f"{self.region.name} at the start"
        entrance = ScenarioUnitEntrance(self.world.player, name, self.scenario_region, self.scenario, self.unit,
                                        self.scenario, ScenarioUnitEntranceKind.at_the_start)
        self.regions.add_entrance(entrance, self.region)

    def add_granted_entrance(self) -> None:
        name = f"{self.region.name} granted"
        entrance = ScenarioUnitEntrance(self.world.player, name, self.scenario_region, self.scenario, self.unit,
                                        self.scenario, ScenarioUnitEntranceKind.granted)
        self.regions.add_entrance(entrance, self.region)

    def add_first_town_center_entrance(self) -> None:
        name = f"{self.region.name} from the first Town Center"
        entrance = ScenarioUnitEntrance(self.world.player, name, self.scenario_region, self.scenario, self.unit,
                                        self.scenario, ScenarioUnitEntranceKind.first_town_center)
        self.regions.add_entrance(entrance, self.region)

    def add_global_unit_entrance(self, target: UnitRegion) -> None:
        name = f"{target.name} in {self.scenario_region.name}"
        entrance = ScenarioUnitEntrance(self.world.player, name, self.region, self.scenario, self.unit,
                                        self.scenario, ScenarioUnitEntranceKind.global_unit)
        self.regions.add_entrance(entrance, target)


class ScenarioUnitRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.unit_regions: dict[tuple[Age2ScenarioData, Unit], ScenarioUnitRegion] = {}

    def create(self) -> None:
        for scenario, scenario_region in self.regions.scenarios.scenario_regions.items():
            for unit in self.regions.units.unit_regions:
                trainable_buildings = self.trainable_buildings(scenario, unit)
                if trainable_buildings or self.is_granted(scenario, unit):
                    scenario_unit = ScenarioUnit(self.regions, scenario_region, unit, trainable_buildings)
                    scenario_unit.create()
                    self.unit_regions[scenario, unit] = scenario_unit.region

    def trainable_buildings(self, scenario: Age2ScenarioData, unit: Unit) -> list[ScenarioBuildingRegion]:
        buildings = self.regions.scenarios.buildings.building_regions
        return [buildings[scenario, building]
                for building in self.world.pool.units.any_trainable_buildings(scenario, unit)
                if (scenario, building) in buildings]

    def is_granted(self, scenario: Age2ScenarioData, unit: Unit) -> bool:
        return self.world.pool.units.any_grants(scenario, unit)
