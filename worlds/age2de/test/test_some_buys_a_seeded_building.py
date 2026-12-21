from BaseClasses import CollectionState
from rule_builder.rules import Rule

from . import bases
from .test_buildings_paid import starving_entirely
from .test_defence_pays import BASE_TOWN_CENTER
from .test_economy_catalog import (
    BASE_SWITCHES,
    LUMBER_CAMP_SEED,
    TRADE_COGS,
    VILLAGERS,
    ToyScenarioBase,
    building,
    job,
)
from ..items.Items import Age2ItemData, Resource
from ..locations.Ages import Age2AgeData
from ..locations.Buildings import Age2BuildingData, BuildingOption
from ..locations.Scenarios import Age2ScenarioData
from ..locations.VillagerJobs import Age2VillagerJobData as Job
from ..logic.ScenarioLogic import ScenarioLogic
from ..Options import ExistingTechs, PartnerTrade

WITHOUT_BLEDAS_CAMP = (
    Age2ItemData.AP_ATTILA_1_ATTILAS_CAMP.item_name,
    Age2ItemData.TOWN_CENTER_WOOD.item_name,
    Age2ItemData.TOWN_CENTER_STONE.item_name,
    Age2ItemData.STARTING_VILLAGER_FOOD.item_name,
    Age2ItemData.FEUDAL_AGE.item_name,
    Age2BuildingData.TOWN_CENTER.item.item_name,
    Age2BuildingData.LUMBER_CAMP.item.item_name,
    Age2BuildingData.DOCK.item.item_name,
    Age2BuildingData.PALISADE_WALL.item.item_name,
    Age2BuildingData.WATCH_TOWER.item.item_name,
)
SHUFFLED_BUILDINGS = {
    BuildingOption.base,
    BuildingOption.economy,
    BuildingOption.military,
    BuildingOption.defense,
}


class Attila1WithoutBledasCampBase(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    def attila_1(self) -> ScenarioLogic:
        return self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)

    def holds(self, rule: Rule, state: CollectionState) -> bool:
        return rule.resolve(self.world)(state)


class TestSomeWoodBuysASeededLumberCampAndDock(Attila1WithoutBledasCampBase):
    def setUp(self):
        self.build(partner_trade=PartnerTrade.option_allies, shuffle_buildings=SHUFFLED_BUILDINGS)
        self.state = self.state_with(*WITHOUT_BLEDAS_CAMP)

    def test_the_lumber_camp_and_the_dock_are_seeded_and_their_seed_items_not_held(self):
        attila_1 = self.attila_1()
        self.assertTrue(attila_1.is_seeded(Age2BuildingData.LUMBER_CAMP))
        self.assertTrue(attila_1.is_seeded(Age2BuildingData.DOCK))
        self.assertFalse(self.holds(attila_1.can_pay_with_seed(Age2BuildingData.LUMBER_CAMP), self.state))
        self.assertFalse(self.holds(attila_1.can_pay_with_seed(Age2BuildingData.DOCK), self.state))
        self.assertTrue(self.holds(attila_1.economy.has_some_source(Resource.WOOD), self.state))

    def test_some_wood_buys_the_lumber_camp(self):
        self.assertTrue(self.holds(self.attila_1().has_building(Age2BuildingData.LUMBER_CAMP), self.state))
        self.assertTrue(self.can_reach(Age2BuildingData.LUMBER_CAMP.location_name, self.state))

    def test_some_wood_buys_the_dock(self):
        self.assertTrue(self.holds(self.attila_1().has_building(Age2BuildingData.DOCK), self.state))

    def test_they_pay_the_feudal_advance(self):
        self.assertTrue(self.holds(self.attila_1().ages.can_advance(Age2AgeData.FEUDAL), self.state))

    def test_the_economy_advances_to_feudal(self):
        feudal = self.attila_1().ages.can_advance_in_economy(Age2AgeData.FEUDAL)
        self.assertTrue(self.holds(feudal, self.state))

    def test_a_watch_tower_fortifies_attila_1(self):
        self.assertTrue(self.holds(self.attila_1().buildings.is_fortified(), self.state))


class TestWithNoWoodAndNoSeedItemTheyCountForNothing(Attila1WithoutBledasCampBase):
    def setUp(self):
        with starving_entirely(Resource.WOOD):
            self.build(partner_trade=PartnerTrade.option_allies, shuffle_buildings=SHUFFLED_BUILDINGS)
        self.state = self.state_with(*WITHOUT_BLEDAS_CAMP)

    def test_neither_is_bought(self):
        self.assertFalse(self.holds(self.attila_1().has_building(Age2BuildingData.LUMBER_CAMP), self.state))
        self.assertFalse(self.holds(self.attila_1().has_building(Age2BuildingData.DOCK), self.state))

    def test_the_economy_does_not_advance_to_feudal(self):
        feudal = self.attila_1().ages.can_advance_in_economy(Age2AgeData.FEUDAL)
        self.assertFalse(self.holds(feudal, self.state))

    def test_no_watch_tower_fortifies_attila_1(self):
        self.assertFalse(self.holds(self.attila_1().buildings.is_fortified(), self.state))


class SeededCampToyBase(ToyScenarioBase):
    WORKERS = (*BASE_SWITCHES, *BASE_TOWN_CENTER, VILLAGERS, job(Job.LUMBERJACK_MALE), job(Job.HUNTER_MALE))

    def runs(self, route: str, *switches: str) -> bool:
        self.toy({}, existing_techs=ExistingTechs.option_start_in_dark_age)
        return route in self.running(self.state(*self.WORKERS, *switches, gold=100))


class TestARouteBuildsItsSeededCampWithSomeWood(SeededCampToyBase):
    def test_lumberjacks_at_a_lumber_camp_built_with_some_wood(self):
        lumber_camp = building(Age2BuildingData.LUMBER_CAMP)
        self.assertTrue(self.runs("Lumberjacks at a built Lumber Camp", lumber_camp))

    def test_the_seed_item_still_runs_the_seeded_route(self):
        lumber_camp = building(Age2BuildingData.LUMBER_CAMP)
        self.assertTrue(self.runs("Lumberjacks at a Lumber Camp", lumber_camp, LUMBER_CAMP_SEED))

    def test_lumberjacks_at_a_mule_cart_built_with_some_wood_and_food(self):
        mule_cart = building(Age2BuildingData.MULE_CART)
        self.assertTrue(self.runs("Lumberjacks at a built Mule Cart", mule_cart))

    def test_lumberjacks_with_a_base_at_a_built_lumber_camp(self):
        lumber_camp = building(Age2BuildingData.LUMBER_CAMP)
        route = "Lumberjacks with a Base at a built Lumber Camp or Mule Cart"
        self.assertTrue(self.runs(route, lumber_camp))


class TestTradeCogsBuildTheirSeededDockWithSomeWood(SeededCampToyBase):
    COGS_ON_A_BUILT_DOCK = TRADE_COGS[:-1]

    def test_the_cogs_run_without_the_dock_seed(self):
        self.assertTrue(self.runs("Trade Cogs, advanced to Feudal", *self.COGS_ON_A_BUILT_DOCK))

    def test_feudal_age_food_cogs_count_buildings_bought_with_some_wood(self):
        age_up = (building(Age2BuildingData.MILL), building(Age2BuildingData.BARRACKS))
        feudal_age_food = Age2ItemData.FEUDAL_AGE_FOOD.item_name
        route = "Trade Cogs, on Feudal Age Food"
        self.assertTrue(self.runs(route, *TRADE_COGS, *age_up, feudal_age_food))
