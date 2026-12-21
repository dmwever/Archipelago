"""A building bought with *some* resources counts everywhere (#340, reversing ADR-0002 #24's
limit of that price to the economy). Where the options pool its seed item, it costs its easy
sources in full or its seed item. Its Build location asks the same price."""
from BaseClasses import CollectionState
from rule_builder.rules import Rule

from . import bases
from .test_buildings_paid import starving
from ..items.Items import Age2ItemData, Resource
from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Units import Age2UnitData
from ..logic.ScenarioLogic import ScenarioLogic
from ..Options import PartnerTrade

DOCK_WOOD = Age2ItemData.DOCK_WOOD.item_name


class BoughtWithSomeTestBase(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    def build_starving_wood(self, **options) -> None:
        with starving(Resource.WOOD):
            self.build(**options)
        self.attila_1: ScenarioLogic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)

    def holds(self, rule: Rule, state: CollectionState) -> bool:
        return rule.resolve(self.world)(state)


class TestADockBoughtWithSomeWoodTrainsFishingShips(BoughtWithSomeTestBase):
    """Mix 177's example: no easy wood, but some wood buys the Dock, which trains a Fishing Ship."""

    def setUp(self):
        self.build_starving_wood(partner_trade=PartnerTrade.option_none)
        self.state = self.state_without()

    def test_the_dock_is_unseeded_and_easy_wood_is_starved(self):
        self.assertFalse(self.attila_1.is_seeded(Age2BuildingData.DOCK))
        self.assertFalse(self.holds(self.attila_1.economy.has_easy_source(Resource.WOOD), self.state))
        self.assertTrue(self.holds(self.attila_1.economy.has_some_source(Resource.WOOD), self.state))

    def test_some_wood_buys_the_dock(self):
        self.assertTrue(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), self.state))

    def test_the_dock_bought_with_some_wood_trains_a_fishing_ship(self):
        self.assertTrue(self.holds(self.attila_1.units.can_train(Age2UnitData.FISHING_SHIP), self.state))

    def test_the_build_location_asks_the_some_price(self):
        self.assertTrue(self.can_reach("Build Dock", self.state))


class TestASeededDockCostsItsEasyWoodOrItsSeedItem(BoughtWithSomeTestBase):
    """With partner trade on, the Dock's wood is a seed item: some wood no longer buys it."""

    def setUp(self):
        self.build_starving_wood(partner_trade=PartnerTrade.option_allies)

    def test_the_dock_is_seeded(self):
        self.assertTrue(self.attila_1.is_seeded(Age2BuildingData.DOCK))

    def test_some_wood_without_the_seed_item_buys_no_dock(self):
        state = self.state_without(DOCK_WOOD)
        self.assertTrue(self.holds(self.attila_1.economy.has_some_source(Resource.WOOD), state))
        self.assertFalse(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), state))
        self.assertFalse(self.can_reach("Build Dock", state))

    def test_the_seed_item_buys_the_dock_without_easy_wood(self):
        state = self.state_without()
        self.assertFalse(self.holds(self.attila_1.economy.has_easy_source(Resource.WOOD), state))
        self.assertTrue(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), state))
        self.assertTrue(self.can_reach("Build Dock", state))


class TestASeededDockStillTakesItsFullPrice(BoughtWithSomeTestBase):
    """Easy wood, the full amount, buys a seeded Dock without its seed item, as it does today."""

    def test_easy_wood_buys_the_dock_without_the_seed_item(self):
        self.build(partner_trade=PartnerTrade.option_allies)
        attila_1 = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        state = self.state_without(DOCK_WOOD)
        self.assertTrue(self.holds(attila_1.economy.has_easy_source(Resource.WOOD), state))
        self.assertTrue(self.holds(attila_1.has_building(Age2BuildingData.DOCK), state))
