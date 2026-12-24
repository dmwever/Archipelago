from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.Heroes import Age2HeroData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.Units import Age2UnitData
from ..locations.VillagerJobs import Age2VillagerJobData

if TYPE_CHECKING:
    from .Regions import Regions

type Unit = Age2UnitData | Age2HeroData | Age2EscortUnitData


class UnitRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, unit: Unit) -> None:
        super().__init__(unit.unit_name, player, multiworld)
        self.unit = unit


class LineRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, line: Age2UnitLineData) -> None:
        super().__init__(line.line_name, player, multiworld)
        self.line = line


class UnitEntranceKind:
    caveman = "caveman"
    tier = "tier"


class UnitEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, target: Unit | Age2UnitLineData,
                 via: Unit, kind: str) -> None:
        super().__init__(player, name, parent)
        self.target = target
        self.via = via
        self.kind = kind


class UnitRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.unit_regions: dict[Unit, UnitRegion] = {}
        self.line_regions: dict[Age2UnitLineData, LineRegion] = {}

    def create(self) -> None:
        units = self.world.pool.units
        for locations in units.shuffled_line_locations.values():
            for location in locations:
                if isinstance(location, Age2VillagerJobData):
                    self.regions.add_location(self.regions.origin, location.location_name, location.id)
                elif isinstance(location, Age2UnitLineData):
                    self.create_line_region(location)
                else:
                    self.regions.add_location(self.unit_region(location), location.location_name, location.id)
        for special in units.special_units:
            self.regions.add_location(self.unit_region(special), special.location_name, special.id)
        if self.world.options.caveman and Age2UnitData.MILITIA in self.unit_regions:
            self.add_caveman_entrance(self.unit_regions[Age2UnitData.MILITIA])

    def unit_region(self, unit: Unit) -> UnitRegion:
        if unit not in self.unit_regions:
            self.unit_regions[unit] = self.regions.add_unit_region(unit)
        return self.unit_regions[unit]

    def create_line_region(self, line: Age2UnitLineData) -> None:
        region = self.regions.add_line_region(line)
        self.line_regions[line] = region
        self.regions.add_location(region, line.location_name, line.id)
        for tier in self.tiers(line):
            self.add_tier_entrance(self.unit_region(tier), region)

    def tiers(self, line: Age2UnitLineData) -> list[Age2UnitData]:
        units = self.world.pool.units
        if units.is_villager_location(line):
            return list(line.units)
        return [unit for unit in line.units if units.includes(unit)]

    def add_tier_entrance(self, source: UnitRegion, target: LineRegion) -> None:
        name = f"{target.name} from {source.name}"
        entrance = UnitEntrance(self.world.player, name, source, target.line, source.unit,
                                UnitEntranceKind.tier)
        self.regions.add_entrance(entrance, target)

    def add_caveman_entrance(self, target: UnitRegion) -> None:
        name = f"{target.name} with caveman"
        entrance = UnitEntrance(self.world.player, name, self.regions.origin, target.unit, target.unit,
                                UnitEntranceKind.caveman)
        self.regions.add_entrance(entrance, target)
