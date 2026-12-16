import unittest

from BaseClasses import CollectionState

from .bases import Age2RuleTestBase
from ..Options import ShuffleVillager
from ..items.Items import Age2ItemData
from ..locations.Locations import Age2ScenarioLocationData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Units import Age2UnitData
from ..locations.VillagerJobs import Age2VillagerJobData

JOAN_3_UNLOCKED = (
    Age2ScenarioLocationData.JOAN1_VICTORY.scenario.scenario_name + ": Unlock Next Scenario",
    Age2ScenarioLocationData.JOAN2_VICTORY.scenario.scenario_name + ": Unlock Next Scenario",
    Age2ItemData.PROGRESSIVE_JOAN_SCENARIO.item_name,
    Age2ItemData.PROGRESSIVE_JOAN_SCENARIO.item_name,
)
TOWN_CENTER_ITEMS = (
    Age2ItemData.TOWN_CENTER_WOOD.item_name,
    Age2ItemData.TOWN_CENTER_STONE.item_name,
)
JOAN_3_BASE = (
    *TOWN_CENTER_ITEMS,
    Age2ItemData.STARTING_VILLAGER_FOOD.item_name,
    Age2ItemData.AP_JOAN_3_TRANSPORT.item_name,
)
VILLAGER_LINE = Age2ItemData.UNIT_LINE_VILLAGER.item_name
FORAGER = Age2ItemData.PROFESSION_FORAGER.item_name
BUILDER = Age2ItemData.PROFESSION_BUILDER.item_name


class Joan3TestBase(Age2RuleTestBase):

    campaigns = ["Joan of Arc"]
    starting_campaigns = ["Joan of Arc"]

    def setUp(self) -> None:
        super().setUp()
        self.build(shuffle_villager=ShuffleVillager.option_include_professions)

    def joan_3_does(self, job: Age2VillagerJobData, state: CollectionState) -> bool:
        rule = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_JOAN_3).units.can_do_job(job)
        return rule.resolve(self.world)(state)


class TestJoan3ForagersWithoutABase(Joan3TestBase):

    def test_joan_3s_men_forage_and_its_women_do_not(self):
        state = self.state_with(*JOAN_3_UNLOCKED, VILLAGER_LINE, FORAGER)
        self.assertTrue(self.can_reach(Age2VillagerJobData.FORAGER_MALE.location_name, state))
        self.assertTrue(self.joan_3_does(Age2VillagerJobData.FORAGER_MALE, state))
        self.assertFalse(self.joan_3_does(Age2VillagerJobData.FORAGER_FEMALE, state))

    def test_a_joan_3_base_trains_women_to_forage(self):
        state = self.state_with(*JOAN_3_UNLOCKED, VILLAGER_LINE, FORAGER, BUILDER, *JOAN_3_BASE)
        self.assertTrue(self.joan_3_does(Age2VillagerJobData.FORAGER_FEMALE, state))
        self.assertTrue(self.can_reach(Age2VillagerJobData.FORAGER_FEMALE.location_name, state))


class TestJoan3BuildersWithoutABase(Joan3TestBase):

    def test_joan_3s_women_build_nothing_without_a_base(self):
        state = self.state_without(*TOWN_CENTER_ITEMS)
        self.assertTrue(self.joan_3_does(Age2VillagerJobData.BUILDER_MALE, state))
        self.assertFalse(self.joan_3_does(Age2VillagerJobData.BUILDER_FEMALE, state))

    def test_a_joan_3_base_trains_women_to_build(self):
        self.assertTrue(self.joan_3_does(Age2VillagerJobData.BUILDER_FEMALE, self.state_without()))


WOMEN_AT_THE_START = (
    Age2ScenarioData.AP_ATTILA_3,
    Age2ScenarioData.AP_ATTILA_4,
    Age2ScenarioData.AP_ATTILA_5,
    Age2ScenarioData.AP_ATTILA_6,
    Age2ScenarioData.AP_GENGHIS_4,
    Age2ScenarioData.AP_GENGHIS_6,
)
NO_WOMEN_WITHOUT_A_BASE = (
    Age2ScenarioData.AP_GENGHIS_1,
    Age2ScenarioData.AP_GENGHIS_5,
    Age2ScenarioData.AP_JOAN_1,
    Age2ScenarioData.AP_JOAN_3,
)
WOMEN_FROM_AN_ITEM = {
    Age2ScenarioData.AP_ATTILA_1: (
        Age2ItemData.AP_ATTILA_1_BLEDAS_CAMP,
        Age2ItemData.AP_ATTILA_1_ATTILAS_CAMP,
        Age2ItemData.AP_ATTILA_1_ROMAN_VILLAGERS,
    ),
    Age2ScenarioData.AP_ATTILA_2: (Age2ItemData.AP_ATTILA_2_VILLAGERS,),
    Age2ScenarioData.AP_GENGHIS_2: (Age2ItemData.AP_GENGHIS_2_TAYICHIUD_BASE,),
    Age2ScenarioData.AP_GENGHIS_3: (Age2ItemData.AP_GENGHIS_3_ENGINEERS,),
    Age2ScenarioData.AP_JOAN_2: (Age2ItemData.AP_JOAN_2_ORLEANS,),
    Age2ScenarioData.AP_JOAN_4: (Age2ItemData.AP_JOAN_4_FRENCH_CAMP,),
    Age2ScenarioData.AP_JOAN_5: (
        Age2ItemData.AP_JOAN_5_REFUGEE_4,
        Age2ItemData.AP_JOAN_5_REFUGEE_7,
        Age2ItemData.AP_JOAN_5_REFUGEE_8,
        Age2ItemData.AP_JOAN_5_REFUGEE_9,
    ),
    Age2ScenarioData.AP_JOAN_6: (Age2ItemData.AP_JOAN_6_ARMY,),
}


class TestFemaleVillagersMatchTheScan(Age2RuleTestBase):

    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def setUp(self) -> None:
        super().setUp()
        self.build()

    def rule(self, scenario: Age2ScenarioData):
        units = self.world.rules.logic.for_scenario(scenario).units
        return units.is_granted(Age2UnitData.VILLAGER_FEMALE).resolve(self.world)

    def test_every_scenario_is_in_the_scan(self):
        scanned = {*WOMEN_AT_THE_START, *NO_WOMEN_WITHOUT_A_BASE, *WOMEN_FROM_AN_ITEM}
        self.assertEqual(set(Age2ScenarioData), scanned)

    def test_women_at_the_start(self):
        for scenario in WOMEN_AT_THE_START:
            with self.subTest(scenario.name):
                self.assertTrue(self.rule(scenario).always_true)

    def test_no_women_without_a_base(self):
        for scenario in NO_WOMEN_WITHOUT_A_BASE:
            with self.subTest(scenario.name):
                self.assertTrue(self.rule(scenario).always_false)

    def test_women_from_an_item(self):
        for scenario, items in WOMEN_FROM_AN_ITEM.items():
            with self.subTest(scenario.name):
                rule = self.rule(scenario)
                self.assertFalse(rule.always_true or rule.always_false)
                self.assertFalse(rule(self.state_with()))
                for item in items:
                    self.assertIn(item.item_name, rule.item_dependencies())


if __name__ == "__main__":
    unittest.main()
