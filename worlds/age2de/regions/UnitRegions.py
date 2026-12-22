from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.UnitLocations import UnitLocation

if TYPE_CHECKING:
    from .BuildingRegions import BuildingRegion
    from .Regions import Regions
    from .ScenarioRegions import ScenarioRegion


class UnitRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, target: UnitLocation,
                 unit_locations: list[UnitLocation]) -> None:
        super().__init__(self.region_name(target), player, multiworld)
        self.target = target
        self.unit_locations = unit_locations

    @staticmethod
    def region_name(target: UnitLocation) -> str:
        if isinstance(target, Age2UnitLineData):
            return target.line_name
        return getattr(target, "hero_name", None) or target.escort_name


class UnitEntranceKind:
    train = "train"
    startup = "startup"
    trigger = "trigger"
    town_center = "town_center"


class UnitEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, target: UnitLocation,
                 via: Age2BuildingData | Age2ScenarioData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.target = target
        self.via = via
        self.kind = kind


class UnitRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.unit_regions: dict[UnitLocation, UnitRegion] = {}

    def create(self) -> None:
        for line, locations in self.world.pool.units.shuffled_line_locations.items():
            self.create_line_region(line, locations)
        for special in self.world.pool.units.special_units:
            self.create_special_region(special)

    def create_line_region(self, line: Age2UnitLineData, locations: list[UnitLocation]) -> None:
        region = self.regions.add_unit_region(line, locations)
        self.unit_regions[line] = region
        for location in locations:
            self.regions.add_location(region, location.location_name, location.id)
        for building in self.world.pool.units.trainers(line):
            self.add_train_entrance(self.regions.buildings.building_regions[building], region)
        for source in self.regions.scenarios.scenario_regions.values():
            self.add_startup_entrance(source, region)
            self.add_trigger_entrance(source, region)

    def create_special_region(self, special: UnitLocation) -> None:
        region = self.regions.add_unit_region(special, [special])
        self.unit_regions[special] = region
        self.regions.add_location(region, special.location_name, special.id)
        for source in self.regions.scenarios.scenario_regions.values():
            self.add_startup_entrance(source, region)
            self.add_trigger_entrance(source, region)
            self.add_town_center_entrance(source, region)

    def add_train_entrance(self, source: BuildingRegion, target: UnitRegion) -> None:
        name = f"Train {target.name} at {source.name}"
        entrance = UnitEntrance(self.world.player, name, source, target.target, source.building,
                                UnitEntranceKind.train)
        self.regions.add_entrance(entrance, target)

    def add_startup_entrance(self, source: ScenarioRegion, target: UnitRegion) -> None:
        if self.world.pool.units.startup_grants(source.scenario, target.target):
            name = f"{target.name} at {source.name} Start"
            entrance = UnitEntrance(self.world.player, name, source, target.target, source.scenario,
                                    UnitEntranceKind.startup)
            self.regions.add_entrance(entrance, target)

    def add_trigger_entrance(self, source: ScenarioRegion, target: UnitRegion) -> None:
        if self.world.pool.units.trigger_grants(source.scenario, target.target):
            name = f"{target.name} by {source.name} Trigger"
            entrance = UnitEntrance(self.world.player, name, source, target.target, source.scenario,
                                    UnitEntranceKind.trigger)
            self.regions.add_entrance(entrance, target)

    def add_town_center_entrance(self, source: ScenarioRegion, target: UnitRegion) -> None:
        if self.world.pool.units.town_center_grants(source.scenario, target.target):
            name = f"{target.name} by {source.name} Town Center"
            entrance = UnitEntrance(self.world.player, name, source, target.target, source.scenario,
                                    UnitEntranceKind.town_center)
            self.regions.add_entrance(entrance, target)
