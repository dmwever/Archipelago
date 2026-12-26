from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from rule_builder.rules import False_, Has, Or, Rule

from ...items.Items import Age2ItemData, Resource

from ...locations.Ages import Age2AgeData
from ...locations.Buildings import Age2BuildingData
from ..built_once import built_once

if TYPE_CHECKING:
    from ..building_logic import BuildingLogic
    from ..ScenarioLogic import ScenarioLogic


B = Age2BuildingData
GOLD_DROPSITES = [B.MINING_CAMP, B.TOWN_CENTER, B.MULE_CART]
STONE_DROPSITES = [B.MINING_CAMP, B.TOWN_CENTER, B.MULE_CART]
WOOD_DROPSITES = [B.LUMBER_CAMP, B.TOWN_CENTER, B.MULE_CART]
FOOD_DROPSITES = [B.MILL, B.TOWN_CENTER, B.FOLWARK]
HUNT_DROPSITES = FOOD_DROPSITES + [B.MULE_CART]
"""A mule cart takes meat, but no other food - not fish, not herdables."""
FISHERMAN_DROPSITES = FOOD_DROPSITES + [B.DOCK]
FISHING_BOAT_DROPSITES = [B.DOCK, B.HARBOR]
"""Where each kind of gatherer can drop off."""

STRONGPOINTS = [B.CASTLE, B.FORTIFIED_CHURCH, B.KREPOST, B.DONJON]
WALLS = [B.STONE_WALL, B.PALISADE_WALL]
TOWERS = [B.WATCH_TOWER, B.BOMBARD_TOWER]
WATER_BUILDINGS = frozenset({B.DOCK, B.HARBOR, B.FISH_TRAP})

class ScenarioBuildingLogic:
    def __init__(self, scenario: 'ScenarioLogic'):
        self.scenario = scenario
        self.logic = scenario.logic
        self.world = scenario.logic.world
        self.buildings: BuildingLogic = scenario.logic.buildings

    @built_once
    def _can_put_up(self, building: Age2BuildingData) -> Rule:
        if not self.scenario.civilization.can_build(building):
            return False_()
        if building in self.scenario.scenario.excluded_buildings:
            return False_()
        rule = (self.buildings.has_building_item(building)
                & self._has_builders(building)
                & self.scenario.ages.can_advance(building.age))
        prerequisite = self.buildings.prerequisite(building)
        if prerequisite is not None:
            rule = rule & self.scenario.has_building(prerequisite)
        if building in WATER_BUILDINGS:
            rule = rule & self.scenario.has_water_access()
        return rule

    def _has_builders(self, building: Age2BuildingData) -> Rule:
        if building is B.FISH_TRAP:
            return self.scenario.economy.has_fishing_ships()
        return self.scenario.has_builders()

    def can_build_with(self, building: Age2BuildingData, price: Rule) -> Rule:
        return self._can_put_up(building) & price

    def can_build(self, building: Age2BuildingData) -> Rule:
        return self._can_put_up(building) & self.can_pay_for(building)

    def can_build_paid_for(self, building: Age2BuildingData) -> Rule:
        return self._can_put_up(building) & self.can_pay_some_for(building)

    def can_build_seeded(self, building: Age2BuildingData) -> Rule:
        return self._can_put_up(building) & self.can_pay_seed_for(building)

    def can_pay_for(self, building: Age2BuildingData) -> Rule:
        return self.can_pay_some_for(building) | self.can_pay_seed_for(building)

    def can_pay_some_for(self, building: Age2BuildingData) -> Rule:
        if building is Age2BuildingData.TOWN_CENTER:
            return (Has(Age2ItemData.TOWN_CENTER_WOOD.item_name)
                    & Has(Age2ItemData.TOWN_CENTER_STONE.item_name))
        return self._in_its_age(building, self.scenario.economy.can_pay_some(building.cost))

    def can_pay_seed_for(self, building: Age2BuildingData) -> Rule:
        if not self.pays_with_seed(building):
            return False_()
        return self._in_its_age(building, self.scenario.can_pay_with_seed(building))

    def pays_with_seed(self, building: Age2BuildingData) -> bool:
        return self.world.pool.resources.pays_with_seed(building)

    def _in_its_age(self, building: Age2BuildingData, price: Rule) -> Rule:
        rule = price & self.scenario.ages.can_advance(building.age)
        prerequisite = self.buildings.prerequisite(building)
        if prerequisite is not None:
            rule = rule & self.scenario.has_building(prerequisite)
        return rule

    @built_once
    def can_build_anything(self) -> Rule:
        regions = self.world.regions
        return Or(*[self.can_build(building) for building in regions.buildings.built_regions
                    if (self.scenario.scenario, building) in regions.scenarios.buildings.building_regions])

    @built_once
    def has_any_building(self) -> Rule:
        return Or(*[self.scenario.has_building(building) for building in Age2BuildingData])

    def can_build_tc(self) -> Rule:
        return self.buildings.can_build_tc() & self.scenario.has_builders()

    @built_once
    def can_build_tc_as_defence(self) -> Rule:
        return self.scenario.named(
            "can build a second Town Center as a defence",
            self._tc_as_defence(),
        )

    def _tc_as_defence(self) -> Rule:
        return (self._can_defend_with(B.TOWN_CENTER)
                & self.scenario.ages.can_advance(Age2AgeData.CASTLE))

    @built_once
    def can_build_tc_as_camp(self) -> Rule:
        return self.scenario.named(
            "can build a second Town Center as a camp",
            self._tc_as_camp(),
        )

    def _tc_as_camp(self) -> Rule:
        return (self._can_put_up(B.TOWN_CENTER)
                & self.scenario.ages.can_advance(Age2AgeData.CASTLE))

    @built_once
    def can_build_castle_of_some_stone(self) -> Rule:
        return self.scenario.named(
            "can build a Castle out of some stone",
            self._castle_of_some_stone(),
        )

    def _castle_of_some_stone(self) -> Rule:
        buildable = self._can_put_up(B.CASTLE)
        if isinstance(buildable, False_):
            return False_()
        return buildable & self.scenario.economy.can_pay_some([Resource.STONE])

    @built_once
    def is_fortified(self) -> Rule:
        return self.scenario.named("has a built defence", self._fortified())

    def _fortified(self) -> Rule:
        strongpoint = self.can_build_tc_as_defence() | self._can_defend_with_any_of(STRONGPOINTS)
        return strongpoint | (self._can_defend_with_any_of(WALLS) & self._can_defend_with_any_of(TOWERS))

    def _can_defend_with_any_of(self, buildings: list[Age2BuildingData]) -> Rule:
        return Or(*[self._can_defend_with(building) for building in buildings])

    def _can_defend_with(self, building: Age2BuildingData) -> Rule:
        buildable = self._can_put_up(building)
        if isinstance(buildable, False_):
            return False_()
        return buildable & self.scenario.can_pay_some_for(building)

    @built_once
    def can_hold_a_shoreline(self) -> Rule:
        return ((self.scenario.has_building_paid_for_some(B.MILL) & self.is_fortified())
                | self.can_build_tc_as_defence()
                | self._can_defend_with(Age2BuildingData.DOCK))

    def has_gold_dropsite(self) -> Rule:
        return self._any_of(GOLD_DROPSITES)

    def has_stone_dropsite(self) -> Rule:
        return self._any_of(STONE_DROPSITES)

    def has_wood_dropsite(self) -> Rule:
        return self._any_of(WOOD_DROPSITES)

    def has_food_dropsite(self) -> Rule:
        return self._any_of(FOOD_DROPSITES)

    def has_hunt_dropsite(self) -> Rule:
        return self._any_of(HUNT_DROPSITES)

    def has_gold_camp(self) -> Rule:
        return self._camp_among(GOLD_DROPSITES, self.scenario.has_building)

    def has_stone_camp(self) -> Rule:
        return self._camp_among(STONE_DROPSITES, self.scenario.has_building)

    def has_hunt_camp(self) -> Rule:
        return self._camp_among(HUNT_DROPSITES, self.scenario.has_building)

    def has_food_camp(self) -> Rule:
        return self._camp_among(FOOD_DROPSITES, self.scenario.has_building)

    def has_fisherman_camp(self) -> Rule:
        return self._camp_among(FISHERMAN_DROPSITES, self.scenario.has_building)

    def _camp_among(
        self,
        dropsites: list[Age2BuildingData],
        has: Callable[[Age2BuildingData], Rule],
    ) -> Rule:
        return Or(*[
            has(building) for building in dropsites
                if building is not B.TOWN_CENTER
        ])

    def has_standing_or_seeded(self, building: Age2BuildingData) -> Rule:
        if not self.scenario.is_seeded(building):
            return self.scenario.starting_state.starts_with_building[building]
        return self.scenario.has_seeded_building(building)

    def _any_of(self, buildings: list[Age2BuildingData]) -> Rule:
        return Or(*[self.scenario.has_building(building) for building in buildings])

    def has_fishing_boat_dropsite(self) -> Rule:
        return self._any_of(FISHING_BOAT_DROPSITES)

    def has_fisherman_dropsite(self) -> Rule:
        return self._any_of(FISHERMAN_DROPSITES)
