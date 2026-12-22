from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.UnitLocations import UnitLocation
from ..items.Items import Age2ItemData
from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.UnitLines import Age2UnitLineData

if TYPE_CHECKING:
    from .BuildingRegions import BuildingRegion
    from .Regions import Regions
    from .ScenarioRegions import ScenarioRegion

class UnitEntranceKind:
    train = "train"              # you built something that turns them out
    startup = "startup"          # the scenario handed it over before you touched anything
    trigger = "trigger"          # a trigger hands it over during play
    town_center = "town_center"  # build a TC to spawn this unit

class UnitEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region,
                 via: Age2BuildingData | Age2ScenarioData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.kind = kind
        self.via = via


class UnitRegion(Region):
    def __init__(self, name: str, player: int, multiworld: MultiWorld,
                 target: UnitLocation, unit_locations: list[UnitLocation]) -> None:
        super().__init__(name, player, multiworld)
        self.target = target
        self.unit_locations = unit_locations


class UnitRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.unit_regions: list[UnitRegion] = []
        self.shuffled_lines: list[Age2UnitLineData] = []
        self.shuffled_units: list[UnitLocation] = []
        self.shuffled_unit_building_items: list[Age2BuildingData] = []
        self.shuffled_villager = False

    def create(self) -> None:
        for line, locations in self.world.pool.units.line_locations.items():
            region = self.create_line_region(line, locations)
            if region is not None:
                self.unit_regions.append(region)
        for special in self.world.pool.units.special_units:
            self.unit_regions.append(self.create_special_region(special))

    def create_line_region(self, line: Age2UnitLineData,
                        locations: list[UnitLocation]) -> UnitRegion | None:
        units = self.world.pool.units
        trainable = [building for building in units.root_unit_data(line).logic_buildings
                     if building in self.regions.buildings.building_regions] \
            if units.is_trainable(line) else []
        granting = [scenario for scenario in self.regions.scenarios.scenario_regions
                    if units.startup_grants(scenario, line)
                    or units.trigger_grants(scenario, line)]
        if not trainable and not granting:
            return None

        region = self.regions.add_unit_region(line.line_name, line, locations)
        for location in locations:
            self.regions.add_location(region, location.location_name, location.id)
            self.record(location, trainable)

        for building in trainable:
            self.add_building_entrance(self.regions.buildings.building_regions[building], region)
        for source in self.regions.scenarios.scenario_regions.values():
            self.add_scenario_start_entrance(source, region)
            self.add_scenario_trigger_entrance(source, region)
        return region

    def create_special_region(self, special: UnitLocation) -> UnitRegion:
        label = getattr(special, "hero_name", None) or special.escort_name
        region = self.regions.add_unit_region(label, special, [special])
        self.regions.add_location(region, special.location_name, special.id)
        for source in self.regions.scenarios.scenario_regions.values():
            self.add_scenario_start_entrance(source, region)
            self.add_scenario_trigger_entrance(source, region)
            self.add_scenario_town_center_entrance(source, region)
        return region

    def add_building_entrance(self, source: BuildingRegion, target: UnitRegion) -> None:
        name = f"Train {target.name} at {source.name}"
        entrance = UnitEntrance(self.world.player, name, source, source.building, UnitEntranceKind.train)
        self.regions.add_entrance(entrance, target)

    def add_scenario_start_entrance(self, source: ScenarioRegion, target: UnitRegion) -> None:
        if self.world.pool.units.startup_grants(source.scenario, target.target):
            name = f"{target.name} at {source.name} Start"
            entrance = UnitEntrance(self.world.player, name, source, source.scenario,
                                    UnitEntranceKind.startup)
            self.regions.add_entrance(entrance, target)

    def add_scenario_trigger_entrance(self, source: ScenarioRegion, target: UnitRegion) -> None:
        if self.world.pool.units.trigger_grants(source.scenario, target.target):
            name = f"{target.name} by {source.name} Trigger"
            entrance = UnitEntrance(self.world.player, name, source, source.scenario,
                                    UnitEntranceKind.trigger)
            self.regions.add_entrance(entrance, target)

    def add_scenario_town_center_entrance(self, source: ScenarioRegion, target: UnitRegion) -> None:
        if self.world.pool.units.town_center_grants(source.scenario, target.target):
            name = f"{target.name} by {source.name} Town Center"
            entrance = UnitEntrance(self.world.player, name, source, source.scenario,
                                    UnitEntranceKind.town_center)
            self.regions.add_entrance(entrance, target)

    def record(self, location: UnitLocation,
               producers: list[Age2BuildingData]) -> None:
        for building in producers:
            if building not in self.shuffled_unit_building_items:
                self.shuffled_unit_building_items.append(building)
        if self.world.pool.units.is_villager_location(location):
            self.shuffled_villager = True
            return
        if isinstance(location, Age2UnitLineData):
            self.shuffled_lines.append(location)
            self.shuffled_units += [unit for unit in location.units
                                    if self.world.pool.units.includes(unit)]
        else:
            self.shuffled_units.append(location)
            if location.line not in self.shuffled_lines:
                self.shuffled_lines.append(location.line)

    def items(self) -> list[Age2ItemData]:
        return self.world.pool.units.items(self.shuffled_lines, self.shuffled_units,
                                           self.shuffled_unit_building_items,
                                           self.shuffled_villager)
