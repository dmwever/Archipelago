from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.Buildings import Age2BuildingData

if TYPE_CHECKING:
    from .Regions import Regions


class BuildingRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, building: Age2BuildingData) -> None:
        super().__init__(building.item.item_name, player, multiworld)
        self.building = building


class BuiltRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, building: Age2BuildingData) -> None:
        super().__init__(f"Built {building.item.item_name}", player, multiworld)
        self.building = building


class BuildingEntranceKind:
    built = "built"


class BuildingEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, building: Age2BuildingData,
                 kind: str) -> None:
        super().__init__(player, name, parent)
        self.building = building
        self.kind = kind


class BuildingRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.building_regions: dict[Age2BuildingData, BuildingRegion] = {}
        self.built_regions: dict[Age2BuildingData, BuiltRegion] = {}

    def create(self) -> None:
        for building in Age2BuildingData:
            if self.world.pool.buildings.hosts_locations(building):
                self.create_building_region(building)
        for building in self.world.pool.buildings.locations:
            self.create_built_region(building)

    def create_building_region(self, building: Age2BuildingData) -> None:
        self.building_regions[building] = self.regions.add_building_region(building)

    def create_built_region(self, building: Age2BuildingData) -> None:
        region = self.regions.add_built_region(building)
        self.regions.add_location(region, building.location_name, building.id)
        self.built_regions[building] = region
        if building in self.building_regions:
            self.add_built_entrance(region, self.building_regions[building])

    def link_shared_techs(self) -> None:
        techs = self.world.pool.techs
        for building, region in self.building_regions.items():
            linked: set[Region] = set()
            for tech in techs.by_building(building):
                host = self.building_regions[techs.host_building(tech)]
                if host is region or host in linked:
                    continue
                linked.add(host)
                name = f"{region.name} to {host.name} Techs"
                self.regions.add_entrance(Entrance(self.world.player, name, region), host)

    def add_built_entrance(self, source: BuiltRegion, target: BuildingRegion) -> None:
        name = f"{target.name} built"
        entrance = BuildingEntrance(self.world.player, name, source, target.building,
                                    BuildingEntranceKind.built)
        self.regions.add_entrance(entrance, target)
