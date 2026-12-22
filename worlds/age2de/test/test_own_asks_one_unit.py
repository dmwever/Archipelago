from BaseClasses import CollectionState

from ..Options import ShuffleVillager, Unitsanity
from ..items.Items import Age2ItemData, Resource
from ..locations.Scenarios import Age2ScenarioData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.Units import Age2UnitData
from .bases import Age2RuleTestBase

BLEDAS_CAMP = "Bleda's Camp"
VILLAGER_LINE = Age2ItemData.UNIT_LINE_VILLAGER.item_name
OWN_VILLAGER = Age2UnitLineData.VILLAGER_MALE_LINE.location_name
OWN_ARCHER = Age2UnitData.ARCHER.location_name
ARCHER_ITEMS = (BLEDAS_CAMP, VILLAGER_LINE, "Archery Range", "Archer Line", "Feudal Age")


class TestAnOwnLocationAsksForOneOfTheUnit(Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    def setUp(self) -> None:
        self.build(shuffle_villager=ShuffleVillager.option_yes, unitsanity=Unitsanity.option_all)
        self.scourge = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)

    def scourge_chapter(self, location_name: str, state: CollectionState) -> str:
        self.plain(location_name, state)
        return self.more(1, state)

    def test_bledas_camp_trains_a_villager_on_some_food(self):
        state = self.state_with(BLEDAS_CAMP, VILLAGER_LINE)
        self.assertFalse(self.scourge.economy.can_pay({Resource.FOOD: 150}).resolve(self.world)(state))
        self.assertTrue(self.can_reach(OWN_VILLAGER, state))

    def test_without_the_villager_line_bledas_camp_trains_no_villager(self):
        state = self.state_with(BLEDAS_CAMP)
        self.assertFalse(self.can_reach(OWN_VILLAGER, state))

    def test_the_villager_explains_some_food_and_no_easy_food(self):
        state = self.state_with(BLEDAS_CAMP, VILLAGER_LINE)
        chapter = self.scourge_chapter(OWN_VILLAGER, state)
        self.assertIn("Can gather some food -> True", chapter)
        self.assertNotIn("Can easily gather", chapter)
        self.assertTrue(self.plain(OWN_VILLAGER, state).startswith(f"{OWN_VILLAGER} -> True"))

    def test_the_archer_explains_some_gold_and_wood_and_no_easy_source(self):
        state = self.state_with(*ARCHER_ITEMS)
        self.assertTrue(self.can_reach(OWN_ARCHER, state))
        chapter = self.scourge_chapter(OWN_ARCHER, state)
        self.assertIn("Can gather some gold -> True", chapter)
        self.assertIn("Can gather some wood -> True", chapter)
        self.assertNotIn("Can easily gather", chapter)
        self.assertTrue(self.plain(OWN_ARCHER, state).startswith(f"{OWN_ARCHER} -> True"))


class TestAnOwnLocationAsksForHousing(Age2RuleTestBase):
    campaigns = ["Joan of Arc"]
    starting_campaigns = ["Joan of Arc"]

    def test_the_archer_explains_some_housing_where_housing_is_not_free(self):
        self.build(unitsanity=Unitsanity.option_all)
        state = self.multiworld.get_all_state(False)
        top = self.plain(OWN_ARCHER, state)
        chapters = [self.more(self.marker(line), state) for line in top.splitlines()
                    if "[/explain_more" in line]
        maid = next(chapter for chapter in chapters if chapter.startswith(f"{OWN_ARCHER} in The Maid of Orleans"))
        self.assertIn("Has some housing -> True", maid)
