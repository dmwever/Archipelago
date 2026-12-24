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

    def build_attila_1(self, *starved: Resource, **options) -> ScenarioLogic:
        with starving(*starved):
            self.build(**options)
        bases.starve(self.world, easy=starved)
        return self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)

    def holds(self, rule: Rule, state: CollectionState) -> bool:
        return rule.resolve(self.world)(state)


class TestADockBoughtWithSomeWoodTrainsFishingShips(BoughtWithSomeTestBase):
    def setUp(self):
        self.attila_1 = self.build_attila_1(Resource.WOOD, partner_trade=PartnerTrade.option_none)
        self.state = self.state_without()

    def test_the_dock_is_unseeded_and_easy_wood_is_starved(self):
        self.assertFalse(self.attila_1.is_seeded(Age2BuildingData.DOCK))
        self.assertFalse(self.holds(self.attila_1.economy.has_easy_source(Resource.WOOD), self.state))
        self.assertTrue(self.holds(self.attila_1.economy.has_some_source(Resource.WOOD), self.state))

    def test_some_wood_buys_the_dock(self):
        self.assertTrue(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), self.state))

    def test_the_dock_bought_with_some_wood_trains_a_fishing_ship(self):
        self.assertTrue(self.holds(self.attila_1.units.can_train(Age2UnitData.FISHING_SHIP), self.state))

    def test_the_dock_bought_with_some_wood_opens_own_fishing_ship(self):
        self.assertTrue(self.can_reach("Own Fishing Ship Line", self.state))

    def test_the_build_location_asks_the_some_price(self):
        self.assertTrue(self.can_reach("Build Dock", self.state))


class TestASeededDockCostsSomeWoodOrItsSeedItem(BoughtWithSomeTestBase):
    def setUp(self):
        self.attila_1 = self.build_attila_1(Resource.WOOD, partner_trade=PartnerTrade.option_allies)

    def test_the_dock_is_seeded(self):
        self.assertTrue(self.attila_1.is_seeded(Age2BuildingData.DOCK))

    def test_some_wood_without_the_seed_item_buys_the_dock(self):
        state = self.state_without(DOCK_WOOD)
        self.assertTrue(self.holds(self.attila_1.economy.has_some_source(Resource.WOOD), state))
        self.assertTrue(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), state))
        self.assertTrue(self.can_reach("Build Dock", state))

    def test_the_seed_item_buys_the_dock_without_easy_wood(self):
        state = self.state_without()
        self.assertFalse(self.holds(self.attila_1.economy.has_easy_source(Resource.WOOD), state))
        self.assertTrue(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), state))
        self.assertTrue(self.can_reach("Build Dock", state))


class TestASeededDockStillTakesItsFullPrice(BoughtWithSomeTestBase):
    def test_easy_wood_buys_the_dock_without_the_seed_item(self):
        attila_1 = self.build_attila_1(partner_trade=PartnerTrade.option_allies)
        state = self.state_without(DOCK_WOOD)
        self.assertTrue(self.holds(attila_1.economy.has_easy_source(Resource.WOOD), state))
        self.assertTrue(self.holds(attila_1.has_building(Age2BuildingData.DOCK), state))
