from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, Location, Region
from rule_builder.rules import Or, Rule

from .AgeRegions import AdvancedRegion, AgeRegion, AgeRegions
from .BuildingRegions import BuildingRegion, BuildingRegions, BuiltRegion
from .ScenarioRegions import ScenarioRegion, ScenarioRegions
from .TechRegions import TechRegion, TechRegions
from .UnitRegions import LineRegion, Unit, UnitRegion, UnitRegions
from .scenarios.ScenarioAgeRegions import ScenarioAgeRegion
from .scenarios.ScenarioBuildingRegions import ScenarioBuildingRegion
from .scenarios.ScenarioResourceRegions import Economy, ScenarioResourceRegion
from .scenarios.ScenarioUnitRegions import ScenarioUnitRegion

if TYPE_CHECKING:
    from .. import Age2World
    from ..locations.Ages import Age2AgeData
    from ..locations.Buildings import Age2BuildingData
    from ..locations.Scenarios import Age2ScenarioData
    from ..locations.Techs import Age2TechData
    from ..locations.UnitLines import Age2UnitLineData
    from ..logic.custom_logic.EconomyRoute import Strength, Yield


class Regions:
    def __init__(self, world: Age2World) -> None:
        self.world = world
        self.entrance_names: set[str] = set()
        self._entrance_rules: dict[str, Or.Resolved] = {}
        self.origin = self.add_region(world.origin_region_name)
        self.ages = AgeRegions(self)
        self.buildings = BuildingRegions(self)
        self.scenarios = ScenarioRegions(self)
        self.techs = TechRegions(self)
        self.units = UnitRegions(self)

    def create(self) -> None:
        self.ages.create()
        self.buildings.create()
        self.units.create()
        self.scenarios.create()
        self.techs.create()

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
                if not entrance.access_rule.always_false:
                    rules.append(entrance.access_rule)
            elif entrance.parent_region.name not in seen:
                rules += self._rules_into(entrance.parent_region, seen)
        return rules

    def add_region(self, name: str) -> Region:
        region = Region(name, self.world.player, self.world.multiworld)
        self.world.multiworld.regions.append(region)
        return region

    def add_scenario_region(self, scenario: Age2ScenarioData) -> ScenarioRegion:
        region = ScenarioRegion(self.world.player, self.world.multiworld, scenario)
        self.world.multiworld.regions.append(region)
        return region

    def add_age_region(self, age: Age2AgeData) -> AgeRegion:
        region = AgeRegion(self.world.player, self.world.multiworld, age)
        self.world.multiworld.regions.append(region)
        return region

    def add_advanced_region(self, age: Age2AgeData) -> AdvancedRegion:
        region = AdvancedRegion(self.world.player, self.world.multiworld, age)
        self.world.multiworld.regions.append(region)
        return region

    def add_scenario_age_region(self, scenario: Age2ScenarioData, age: Age2AgeData) -> ScenarioAgeRegion:
        region = ScenarioAgeRegion(self.world.player, self.world.multiworld, scenario, age)
        self.world.multiworld.regions.append(region)
        return region

    def add_building_region(self, building: Age2BuildingData) -> BuildingRegion:
        region = BuildingRegion(self.world.player, self.world.multiworld, building)
        self.world.multiworld.regions.append(region)
        return region

    def add_built_region(self, building: Age2BuildingData) -> BuiltRegion:
        region = BuiltRegion(self.world.player, self.world.multiworld, building)
        self.world.multiworld.regions.append(region)
        return region

    def add_scenario_building_region(self, scenario: Age2ScenarioData,
                                     building: Age2BuildingData) -> ScenarioBuildingRegion:
        region = ScenarioBuildingRegion(self.world.player, self.world.multiworld, scenario, building)
        self.world.multiworld.regions.append(region)
        return region

    def add_scenario_resource_region(self, scenario: Age2ScenarioData, made: Yield, strength: Strength,
                                     economy: Economy) -> ScenarioResourceRegion:
        region = ScenarioResourceRegion(self.world.player, self.world.multiworld, scenario, made, strength,
                                        economy)
        self.world.multiworld.regions.append(region)
        return region

    def add_tech_region(self, tech: Age2TechData) -> TechRegion:
        region = TechRegion(self.world.player, self.world.multiworld, tech)
        self.world.multiworld.regions.append(region)
        return region

    def add_unit_region(self, unit: Unit) -> UnitRegion:
        region = UnitRegion(self.world.player, self.world.multiworld, unit)
        self.world.multiworld.regions.append(region)
        return region

    def add_line_region(self, line: Age2UnitLineData) -> LineRegion:
        region = LineRegion(self.world.player, self.world.multiworld, line)
        self.world.multiworld.regions.append(region)
        return region

    def add_scenario_unit_region(self, scenario: Age2ScenarioData, unit: Unit) -> ScenarioUnitRegion:
        region = ScenarioUnitRegion(self.world.player, self.world.multiworld, scenario, unit)
        self.world.multiworld.regions.append(region)
        return region

    def add_event(self, region: Region, name: str, item_name: str | None = None,
                  show_in_spoiler: bool = True) -> None:
        region.add_event(name, item_name, show_in_spoiler=show_in_spoiler)

    def add_location(self, region: Region, name: str, address: int) -> None:
        region.locations.append(Location(self.world.player, name, address, region))

    def add_entrance(self, entrance: Entrance, target: Region) -> Entrance:
        if entrance.name in self.entrance_names:
            raise ValueError(f"Two entrances are named {entrance.name!r}; merge them into one with an Or")
        self.entrance_names.add(entrance.name)
        entrance.parent_region.exits.append(entrance)
        entrance.connect(target)
        return entrance
