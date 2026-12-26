import contextlib
import unittest

from rule_builder.rules import True_

from ..Options import ShuffleVillager
from ..items.Items import Age2ItemData, Resource
from ..locations.Ages import Age2AgeData
from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Techs import Age2TechData
from ..locations.Units import Age2UnitData
from ..regions.scenarios.ScenarioAgeRegions import ScenarioAgeRegion
from . import bases
from .test_age_price import BLEDAS_CAMP, START_IN_DARK_AGE, AgePriceTestBase

TOWN_CENTER_ITEMS = (
    Age2ItemData.TOWN_CENTER_WOOD.item_name,
    Age2ItemData.TOWN_CENTER_STONE.item_name,
)
VILLAGERS = (
    Age2ItemData.UNIT_LINE_VILLAGER.item_name,
    Age2ItemData.STARTING_VILLAGER_FOOD.item_name,
)

def feeding(easy: tuple[Resource, ...] = (), some: tuple[Resource, ...] = ()) -> contextlib.AbstractContextManager[None]:
    return bases.answering_resources(easy, some, True_)

class TestACastleStartAsksNoAdvance(AgePriceTestBase):
    def answers(self, **options) -> dict[str, bool]:
        self.build(**options)
        bases.shut_advances(self.world, Age2ScenarioData.AP_ATTILA_3)
        attila_3 = self.scenario_logic(Age2ScenarioData.AP_ATTILA_3)
        state = self.state_without()
        return {
            "build": self.holds(attila_3.buildings.can_build(Age2BuildingData.CASTLE), state),
            "research": self.holds(attila_3.techs.can_research(Age2TechData.HUSBANDRY), state),
            "train": self.holds(attila_3.units.can_train(Age2UnitData.CAVALRY_ARCHER), state),
        }

    def test_build_tech_and_unit_ask_no_advance_where_the_scenario_starts_in_the_castle_age(self):
        self.assertEqual({"build": True, "research": True, "train": True}, self.answers())

    def test_under_start_in_dark_age_they_ask_the_feudal_advance(self):
        self.assertEqual(
            {"build": False, "research": False, "train": False},
            self.answers(**START_IN_DARK_AGE),
        )

class TestNoAdvancePastTheLastAge(AgePriceTestBase):
    def setUp(self):
        super().setUp()
        self.build()
        self.attila_1 = self.scenario_logic(Age2ScenarioData.AP_ATTILA_1)
        self.state = self.state_without()

    def test_everything_held_reaches_the_castle_age(self):
        self.assertTrue(self.holds(self.attila_1.ages.can_advance(Age2AgeData.CASTLE), self.state))

    def test_everything_held_never_reaches_the_imperial_age(self):
        self.assertFalse(self.holds(self.attila_1.ages.can_advance(Age2AgeData.IMPERIAL), self.state))

    def test_no_trebuchet_is_trained(self):
        trebuchet = self.attila_1.units.can_train(Age2UnitData.TREBUCHET_PACKED)
        self.assertFalse(self.holds(trebuchet, self.state))


class TestAnAdvanceAsksNoVillagersBeyondBuilders(AgePriceTestBase):
    def advances_to_feudal_without(self, *item_names: str) -> bool:
        state = self.state_without(BLEDAS_CAMP, *item_names)
        return self.can_reach_region(ScenarioAgeRegion.region_name(Age2ScenarioData.AP_ATTILA_1, Age2AgeData.FEUDAL), state)

    def setUp(self):
        with feeding(easy=(Resource.WOOD,), some=(Resource.FOOD,)):
            self.build(shuffle_villager=ShuffleVillager.option_yes)
        bases.feed(self.world, easy=(Resource.WOOD,), some=(Resource.FOOD,))

    def test_the_town_center_items_advance_with_no_villager_line_and_no_villager_food(self):
        self.assertTrue(self.advances_to_feudal_without(*VILLAGERS))

    def test_without_the_town_center_items_there_is_no_advance(self):
        self.assertFalse(self.advances_to_feudal_without(*VILLAGERS, *TOWN_CENTER_ITEMS))

if __name__ == "__main__":
    unittest.main()
