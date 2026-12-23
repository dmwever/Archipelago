from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations.Ages import Age2AgeData

if TYPE_CHECKING:
    from .Regions import Regions


class AgeRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, age: Age2AgeData) -> None:
        super().__init__(age.age_name, player, multiworld)
        self.age = age


class AdvancedRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, age: Age2AgeData) -> None:
        super().__init__(f"Advanced to {age.age_name}", player, multiworld)
        self.age = age


class AgeEntranceKind:
    reached = "reached"


class AgeEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, age: Age2AgeData,
                 via: Age2AgeData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.age = age
        self.via = via
        self.kind = kind


class AgeRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.age_regions: dict[Age2AgeData, AgeRegion] = {}
        self.advanced_regions: dict[Age2AgeData, AdvancedRegion] = {}

    def create(self) -> None:
        for age in self.world.pool.ages.locations:
            self.create_age_region(age)
            self.create_advanced_region(age)

    def create_age_region(self, age: Age2AgeData) -> None:
        self.age_regions[age] = self.regions.add_age_region(age)

    def create_advanced_region(self, age: Age2AgeData) -> None:
        region = self.regions.add_advanced_region(age)
        self.regions.add_location(region, age.location_name, age.id)
        self.advanced_regions[age] = region
        self.add_reached_entrance(region, self.age_regions[age])

    def add_reached_entrance(self, source: AdvancedRegion, target: AgeRegion) -> None:
        name = f"{target.name} reached"
        entrance = AgeEntrance(self.world.player, name, source, target.age, source.age,
                               AgeEntranceKind.reached)
        self.regions.add_entrance(entrance, target)
