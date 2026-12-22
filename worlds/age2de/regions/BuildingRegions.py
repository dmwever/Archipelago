from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, Region

from ..locations.Buildings import Age2BuildingData

if TYPE_CHECKING:
    from .Regions import Regions


def built(building: Age2BuildingData) -> str:
    return f"Built {building.item.item_name}"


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
        self.globals: dict[Age2BuildingData, Region] = {}
        self.built: dict[Age2BuildingData, Region] = {}

    def create_region(self, building: Age2BuildingData) -> None:
        self.globals[building] = self.regions.add_region(building.item.item_name)

    def create_built_region(self, building: Age2BuildingData) -> None:
        region = self.regions.add_region(built(building))
        self.regions.add_location(region, building.location_name, building.id)
        self.built[building] = region
        if building in self.globals:
            self.add_built_entrance(building, region, self.globals[building])

    def link_shared_techs(self) -> None:
        techs = self.world.pool.techs
        for building, region in self.globals.items():
            linked: set[Region] = set()
            for tech in techs.by_building(building):
                host = self.globals[techs.host_building(tech)]
                if host is region or host in linked:
                    continue
                linked.add(host)
                name = f"{region.name} to {host.name} Techs"
                self.regions.add_entrance(Entrance(self.world.player, name, region), host)

    def add_built_entrance(self, building: Age2BuildingData, source: Region, region: Region) -> None:
        name = f"{building.item.item_name} built"
        self.regions.add_entrance(BuildingEntrance(self.world.player, name, source, building,
                                                   BuildingEntranceKind.built), region)
