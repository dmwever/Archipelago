from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, Location, Region
from rule_builder.rules import Or, Rule

from ..locations.Buildings import Age2BuildingData
from .BuildingRegions import BuildingRegions
from .ScenarioRegions import ScenarioRegions
from .TechRegions import TechRegions
from .UnitRegions import UnitRegion, UnitRegions

if TYPE_CHECKING:
    from .. import Age2World
    from ..locations.UnitLocations import UnitLocation


class Regions:
    def __init__(self, world: Age2World) -> None:
        self.world = world
        self.entrance_names: set[str] = set()
        self._entrance_rules: dict[str, Or.Resolved] = {}
        self.origin = self.add_region(world.origin_region_name)
        self.buildings = BuildingRegions(self)
        self.scenarios = ScenarioRegions(self)
        self.techs = TechRegions(self)
        self.units = UnitRegions(self)

    def create(self) -> None:
        for campaign in self.world.pool.campaigns.enabled:
            source = self.origin
            for scenario in self.world.pool.scenarios.in_campaign(campaign):
                source = self.scenarios.add_scenario_region(scenario, source)
        self.create_ages()
        for building in Age2BuildingData:
            if self.world.pool.buildings.hosts_locations(building):
                self.buildings.add_building_region(building)
        for building in self.world.pool.buildings.locations:
            self.buildings.add_built_region(building)
        self.buildings.link_shared_techs()
        for tech in self.world.pool.techs.shuffled:
            self.techs.add_tech_region(tech)
        self.units.create()

    def create_ages(self) -> None:
        ages = self.add_region("Ages")
        self.add_entrance(Entrance(self.world.player, ages.name, self.origin), ages)
        for age in self.world.pool.ages.locations:
            self.add_location(ages, age.location_name, age.id)

    def set_rules(self) -> None:
        for scenario in self.scenarios.scenario_regions:
            self.scenarios.set_rules(scenario, self.world.rules.logic)

    def explain_entrance_rules(self, region_name: str) -> Or.Resolved:
        if region_name not in self._entrance_rules:
            rules = self._rules_into(self.world.get_region(region_name), set())
            self._entrance_rules[region_name] = Or.Resolved(tuple(rules), player=self.world.player,
                                                            caching_enabled=False)
        return self._entrance_rules[region_name]

    def _rules_into(self, region: Region, seen: set[str]) -> list[Rule.Resolved]:
        seen.add(region.name)
        rules = []
        for entrance in region.entrances:
            if isinstance(entrance.access_rule, Rule.Resolved):
                rules.append(entrance.access_rule)
            elif entrance.parent_region.name not in seen:
                rules += self._rules_into(entrance.parent_region, seen)
        return rules

    def add_region(self, name: str) -> Region:
        region = Region(name, self.world.player, self.world.multiworld)
        self.world.multiworld.regions.append(region)
        return region

    def add_unit_region(self, name: str, target: UnitLocation,
                        unit_locations: list[UnitLocation]) -> UnitRegion:
        region = UnitRegion(name, self.world.player, self.world.multiworld, target, unit_locations)
        self.world.multiworld.regions.append(region)
        return region

    def add_location(self, region: Region, name: str, address: int) -> None:
        region.locations.append(Location(self.world.player, name, address, region))

    def add_entrance(self, entrance: Entrance, target: Region) -> Entrance:
        if entrance.name in self.entrance_names:
            raise ValueError(f"Two entrances are named {entrance.name!r}; merge them into one with an Or")
        self.entrance_names.add(entrance.name)
        entrance.parent_region.exits.append(entrance)
        entrance.connect(target)
        return entrance
