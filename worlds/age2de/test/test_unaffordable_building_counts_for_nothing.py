from BaseClasses import CollectionState
from rule_builder.rules import Rule

from . import bases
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
from ..items.Items import Age2ItemData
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
    "Villagers",
    "Town Center",
    "Feudal Age",
    "Lumber Camp",
    "Dock",
    "Palisade Wall",
    "Watch Tower",
)
SEED_ITEMS = (
    Age2ItemData.LUMBER_CAMP_WOOD.item_name,
    Age2ItemData.DOCK_WOOD.item_name,
)


class UnaffordableBuildingTestBase(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    def setUp(self):
        self.build(
            partner_trade=PartnerTrade.option_allies,
            shuffle_buildings={
                BuildingOption.base,
                BuildingOption.economy,
                BuildingOption.military,
                BuildingOption.defense,
            },
        )
        self.attila_1: ScenarioLogic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)

    def holds(self, rule: Rule, state: CollectionState) -> bool:
        return rule.resolve(self.world)(state)

    def advances_to_feudal_in_economy(self, state: CollectionState) -> bool:
        return self.holds(self.attila_1.ages.can_advance_in_economy(Age2AgeData.FEUDAL), state)

    def is_fortified(self, state: CollectionState) -> bool:
        return self.holds(self.attila_1.buildings.is_fortified(), state)


class TestAnUnpaidLumberCampCountsTowardsNoFeudalAge(UnaffordableBuildingTestBase):
    def setUp(self):
        super().setUp()
        self.state = self.state_with(*WITHOUT_BLEDAS_CAMP)

    def test_the_lumber_camp_and_the_dock_are_seeded_and_unpaid(self):
        self.assertTrue(self.attila_1.is_seeded(Age2BuildingData.LUMBER_CAMP))
        self.assertTrue(self.attila_1.is_seeded(Age2BuildingData.DOCK))
        self.assertFalse(self.holds(self.attila_1.has_building(Age2BuildingData.LUMBER_CAMP), self.state))
        self.assertFalse(self.holds(self.attila_1.has_building(Age2BuildingData.DOCK), self.state))

    def test_the_paid_feudal_advance_is_shut(self):
        self.assertFalse(self.holds(self.attila_1.ages.can_advance(Age2AgeData.FEUDAL), self.state))

    def test_the_economy_does_not_advance_to_feudal(self):
        self.assertFalse(self.advances_to_feudal_in_economy(self.state))

    def test_no_watch_tower_fortifies_attila_1(self):
        self.assertFalse(self.is_fortified(self.state))


class TestAMillBoughtWithSomeWoodIsOnlyOneAgeUpBuilding(UnaffordableBuildingTestBase):
    def test_the_economy_does_not_advance_to_feudal(self):
        state = self.state_with(*WITHOUT_BLEDAS_CAMP, "Mill")
        self.assertTrue(self.holds(self.attila_1.has_building_paid_for_some(Age2BuildingData.MILL), state))
        self.assertFalse(self.advances_to_feudal_in_economy(state))


class TestTheSeedItemsPayForTheAgeUpBuildings(UnaffordableBuildingTestBase):
    def setUp(self):
        super().setUp()
        self.state = self.state_with(*WITHOUT_BLEDAS_CAMP, *SEED_ITEMS)

    def test_the_economy_advances_to_feudal(self):
        self.assertTrue(self.advances_to_feudal_in_economy(self.state))

    def test_a_watch_tower_fortifies_attila_1(self):
        self.assertTrue(self.is_fortified(self.state))


class TestTradeCogsAdvancedToFeudalCountOnlyPaidAgeUpBuildings(ToyScenarioBase):
    ROUTE = "Trade Cogs, advanced to Feudal"
    WORKERS = (
        *BASE_SWITCHES,
        *BASE_TOWN_CENTER,
        VILLAGERS,
        job(Job.LUMBERJACK_MALE),
        job(Job.HUNTER_MALE),
        *TRADE_COGS,
        building(Age2BuildingData.LUMBER_CAMP),
    )

    def runs(self, *switches: str) -> bool:
        self.toy({}, existing_techs=ExistingTechs.option_start_in_dark_age)
        return self.ROUTE in self.running(self.state(*self.WORKERS, *switches, gold=100))

    def test_an_unpaid_lumber_camp_is_no_second_age_up_building(self):
        self.assertFalse(self.runs())

    def test_its_seed_item_pays_for_it(self):
        self.assertTrue(self.runs(LUMBER_CAMP_SEED))

    def test_a_mill_bought_with_some_wood_is_the_second(self):
        self.assertTrue(self.runs(building(Age2BuildingData.MILL)))
