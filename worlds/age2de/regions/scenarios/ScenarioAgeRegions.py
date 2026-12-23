from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ...locations.Ages import SHUFFLED_AGES, Age2AgeData
from ...locations.Scenarios import Age2ScenarioData

if TYPE_CHECKING:
    from ..AgeRegions import AdvancedRegion, AgeRegion
    from ..Regions import Regions
    from ..ScenarioRegions import ScenarioRegion


class ScenarioAgeRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData,
                 age: Age2AgeData) -> None:
        super().__init__(self.region_name(scenario, age), player, multiworld)
        self.scenario = scenario
        self.age = age

    @staticmethod
    def region_name(scenario: Age2ScenarioData, age: Age2AgeData) -> str:
        return f"{scenario.scenario_name}: {age.age_name}"


class ScenarioAdvancedRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData,
                 age: Age2AgeData) -> None:
        super().__init__(self.region_name(scenario, age), player, multiworld)
        self.scenario = scenario
        self.age = age

    @staticmethod
    def region_name(scenario: Age2ScenarioData, age: Age2AgeData) -> str:
        return f"{scenario.scenario_name}: Advanced to {age.age_name}"


class ScenarioAgeEntranceKind:
    started_in = "started in"
    reached = "reached"
    advance = "advance"
    global_age = "global age"
    global_advanced = "global advanced"


class ScenarioAgeEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, scenario: Age2ScenarioData,
                 age: Age2AgeData, via: Age2ScenarioData | Age2AgeData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.scenario = scenario
        self.age = age
        self.via = via
        self.kind = kind


class ScenarioAge:
    def __init__(self, regions: Regions, scenario_region: ScenarioRegion, age: Age2AgeData) -> None:
        self.regions = regions
        self.world = regions.world
        self.scenario = scenario_region.scenario
        self.scenario_region = scenario_region
        self.age = age

    def create(self) -> None:
        self.region = self.regions.add_scenario_age_region(self.scenario, self.age)
        if self.is_started_in():
            self.add_started_in_entrance()
        else:
            self.advanced_region = self.regions.add_scenario_advanced_region(self.scenario, self.age)
            self.add_advance_entrance()
            self.add_reached_entrance()
        ages = self.regions.ages
        if self.age in ages.age_regions:
            self.add_global_age_entrance(ages.age_regions[self.age])
        if self.age in ages.advanced_regions and self.counts_for_its_location():
            self.add_global_advanced_entrance(ages.advanced_regions[self.age])

    def is_started_in(self) -> bool:
        return self.age <= self.world.pool.ages.start_age(self.scenario)

    def counts_for_its_location(self) -> bool:
        return not self.is_started_in() and self.age <= self.scenario.max_age

    def add_started_in_entrance(self) -> None:
        name = f"{self.scenario_region.name}: Started in {self.age.age_name}"
        entrance = ScenarioAgeEntrance(self.world.player, name, self.scenario_region, self.scenario,
                                       self.age, self.scenario, ScenarioAgeEntranceKind.started_in)
        self.regions.add_entrance(entrance, self.region)

    def add_advance_entrance(self) -> None:
        name = f"{self.scenario_region.name}: Advance to {self.age.age_name}"
        entrance = ScenarioAgeEntrance(self.world.player, name, self.scenario_region, self.scenario,
                                       self.age, self.scenario, ScenarioAgeEntranceKind.advance)
        self.regions.add_entrance(entrance, self.advanced_region)

    def add_reached_entrance(self) -> None:
        name = f"{self.region.name} reached"
        entrance = ScenarioAgeEntrance(self.world.player, name, self.advanced_region, self.scenario,
                                       self.age, self.age, ScenarioAgeEntranceKind.reached)
        self.regions.add_entrance(entrance, self.region)

    def add_global_age_entrance(self, target: AgeRegion) -> None:
        name = f"{target.name} in {self.scenario_region.name}"
        entrance = ScenarioAgeEntrance(self.world.player, name, self.region, self.scenario,
                                       self.age, self.scenario, ScenarioAgeEntranceKind.global_age)
        self.regions.add_entrance(entrance, target)

    def add_global_advanced_entrance(self, target: AdvancedRegion) -> None:
        name = f"{target.name} in {self.scenario_region.name}"
        entrance = ScenarioAgeEntrance(self.world.player, name, self.advanced_region, self.scenario,
                                       self.age, self.scenario, ScenarioAgeEntranceKind.global_advanced)
        self.regions.add_entrance(entrance, target)


class ScenarioAgeRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world

    def create(self) -> None:
        for scenario_region in self.regions.scenarios.scenario_regions.values():
            if scenario_region.scenario.fixed_force:
                continue
            for age in SHUFFLED_AGES:
                ScenarioAge(self.regions, scenario_region, age).create()
