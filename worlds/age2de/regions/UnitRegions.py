from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.UnitLocations import UnitLocation
from ..items.Items import Age2ItemData
from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.UnitLines import Age2UnitLineData

if TYPE_CHECKING:
    from .Regions import Regions

class UnitEntranceKind:
    train = "train"              # you built something that turns them out
    startup = "startup"          # the scenario handed it over before you touched anything
    trigger = "trigger"          # a trigger hands it over during play
    town_center = "town_center"  # build a TC to spawn this unit

class UnitEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, kind: str,
                 via: Age2BuildingData | Age2ScenarioData) -> None:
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
            region = self.add_line_region(line, locations)
            if region is not None:
                self.unit_regions.append(region)
        for special in self.world.pool.units.special_units:
            self.unit_regions.append(self.add_special_region(special))

    def add_line_region(self, line: Age2UnitLineData,
                        locations: list[UnitLocation]) -> UnitRegion | None:
        units = self.world.pool.units
        trainable = [building for building in units.root_unit_data(line).logic_buildings
                     if building in self.regions.buildings.globals] \
            if units.is_trainable(line) else []
        granting = [scenario for scenario in self.regions.scenarios.scenario_regions
                    if units.startup_grants(scenario, line)
                    or units.trigger_grants(scenario, line)]
        if not trainable and not granting:
            return None

        region = self.regions.add_region(UnitRegion(line.line_name, self.world.player, self.world.multiworld,
                                             line, locations))
        for location in locations:
            self.regions.add_location(region, location.location_name, location.id)
            self.record(location, trainable)

        for building in trainable:
            self.add_building_entrance(line, region, building)
        for scenario, scenario_region in self.regions.scenarios.scenario_regions.items():
            self.add_scenario_start_entrance(line.line_name, region, scenario, scenario_region)
            self.add_scenario_trigger_entrance(line.line_name, region, scenario, scenario_region)
        return region

    def add_special_region(self, special: UnitLocation) -> UnitRegion:
        label = getattr(special, "hero_name", None) or special.escort_name
        region = self.regions.add_region(UnitRegion(label, self.world.player, self.world.multiworld,
                                             special, [special]))
        self.regions.add_location(region, special.location_name, special.id)
        for scenario, scenario_region in self.regions.scenarios.scenario_regions.items():
            self.add_scenario_start_entrance(label, region, scenario, scenario_region)
            self.add_scenario_trigger_entrance(label, region, scenario, scenario_region)
            self.add_scenario_town_center_entrance(label, region, scenario, scenario_region)
        return region

    def add_building_entrance(self, line: Age2UnitLineData, region: UnitRegion,
                              building: Age2BuildingData) -> None:
        source = self.regions.buildings.globals[building]
        self.add_entrance(source, region, UnitEntranceKind.train, building,
                          f"Train {line.line_name} at {building.item.item_name}")

    def add_scenario_start_entrance(self, label: str, region: UnitRegion,
                                    scenario: Age2ScenarioData, source: Region) -> None:
        if self.world.pool.units.startup_grants(scenario, region.target):
            self.add_entrance(source, region, UnitEntranceKind.startup, scenario,
                              f"{label} at {scenario.scenario_name} Start")

    def add_scenario_trigger_entrance(self, label: str, region: UnitRegion,
                                      scenario: Age2ScenarioData, source: Region) -> None:
        if self.world.pool.units.trigger_grants(scenario, region.target):
            self.add_entrance(source, region, UnitEntranceKind.trigger, scenario,
                              f"{label} by {scenario.scenario_name} Trigger")

    def add_scenario_town_center_entrance(self, label: str, region: UnitRegion,
                                          scenario: Age2ScenarioData, source: Region) -> None:
        if self.world.pool.units.town_center_grants(scenario, region.target):
            self.add_entrance(source, region, UnitEntranceKind.town_center, scenario,
                              f"{label} by {scenario.scenario_name} Town Center")

    def add_entrance(self, source: Region, region: UnitRegion, kind: str,
                     via: Age2BuildingData | Age2ScenarioData, name: str) -> None:
        self.regions.add_entrance(UnitEntrance(self.world.player, name, source, kind, via), region)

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
