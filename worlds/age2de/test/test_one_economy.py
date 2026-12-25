import unittest

from ..Options import ExistingTechs
from ..items.Items import Age2ItemData, Resource
from ..locations.Buildings import Age2BuildingData as B
from ..locations.connections.ScenarioResources import Tier
from ..locations.VillagerJobs import Age2VillagerJobData as Job
from ..regions.scenarios.ScenarioResourceRegions import ScenarioResourceRegion
from . import bases
from .test_defence_pays import (
    CASTLE_ADVANCE_WORKERS,
    CASTLE_AGE_UP_BUILDINGS,
    OPEN_GOLD_MAP,
    STONE_OF_SOME,
    DefenceToyBase,
)
from .test_economy_catalog import (
    BASE,
    FISHING_SHIPS,
    SCENARIO_WOOD,
    SOME_FOOD,
    VILLAGERS,
    building,
    job,
    standing,
    tier,
)

FISH_FOOD = (*FISHING_SHIPS, SCENARIO_WOOD)
QUARRYING_BASE = (
    BASE,
    standing(B.TOWN_CENTER),
    SOME_FOOD,
    VILLAGERS,
    STONE_OF_SOME,
    standing(B.MINING_CAMP),
    *CASTLE_AGE_UP_BUILDINGS,
)


class TestBoatsPayASomePrice(DefenceToyBase):

    MAP = {Tier.BASE: tier(deep_fish_count=2000)}

    def test_fish_food_is_some_food(self):
        self.toy(self.MAP)
        self.assertTrue(self.some(Resource.FOOD, self.state(*FISH_FOOD)))

    def test_without_the_boats_there_is_none(self):
        self.toy(self.MAP)
        self.assertFalse(self.some(Resource.FOOD, self.state(SCENARIO_WOOD)))


class TestBoatsPayADefence(DefenceToyBase):

    MAP = {Tier.BASE: tier(stone_count=100, deep_fish_count=2000)}
    BUILT = (
        standing(B.TOWN_CENTER),
        VILLAGERS,
        job(Job.LUMBERJACK_MALE),
        STONE_OF_SOME,
        building(B.PALISADE_WALL),
        building(B.WATCH_TOWER),
        building(B.LUMBER_CAMP),
        building(B.MINING_CAMP),
        Age2ItemData.FEUDAL_AGE.item_name,
    )

    def fortified(self, *switches: str) -> bool:
        self.toy(self.MAP, existing_techs=ExistingTechs.option_start_in_dark_age)
        return bool(self.scenario.buildings.is_fortified().resolve(self.world)(self.state(*switches)))

    def test_fish_food_pays_the_advance(self):
        self.assertTrue(self.fortified(*self.BUILT, *FISH_FOOD))

    def test_without_the_boats_it_is_unpaid(self):
        self.assertFalse(self.fortified(*self.BUILT, SCENARIO_WOOD))


class TestVillagersAtScalePayTheCastle(DefenceToyBase):

    MAP = {Tier.OPEN: tier(gold_count=2000), Tier.BASE: tier(stone_count=2000)}
    MINERS = (*QUARRYING_BASE, job(Job.GOLD_MINER_MALE))

    def test_easy_stone_from_quarrying_buys_the_castle_that_holds_open_gold(self):
        self.toy(self.MAP)
        self.assertTrue(self.easy(Resource.GOLD, self.state(*self.MINERS, building(B.CASTLE))))

    def test_without_the_castle_the_gold_is_open(self):
        self.toy(self.MAP)
        self.assertFalse(self.easy(Resource.GOLD, self.state(*self.MINERS)))


class TestBoatsPayTheCastleAgeFood(DefenceToyBase):

    MAP = {**OPEN_GOLD_MAP, Tier.BASE: tier(stone_count=100, deep_fish_count=20000)}

    def test_fish_food_pays_the_castle_age(self):
        self.toy(self.MAP, existing_techs=ExistingTechs.option_start_in_dark_age)
        self.assertTrue(self.easy(Resource.GOLD, self.state(*CASTLE_ADVANCE_WORKERS, *FISHING_SHIPS)))


class TestSomeStoneStillBuysTheCastleThatHoldsIt(DefenceToyBase):

    MAP = {Tier.OPEN: tier(stone_count=2000)}

    def test_some_stone_buys_it(self):
        self.toy(self.MAP)
        self.assertTrue(self.easy(Resource.STONE, self.state(*QUARRYING_BASE, building(B.CASTLE))))

    def test_without_the_castle_the_stone_is_open(self):
        self.toy(self.MAP)
        self.assertFalse(self.easy(Resource.STONE, self.state(*QUARRYING_BASE)))


class TestThereIsOneEconomy(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
    starting_campaigns = ["Attila the Hun"]

    def test_no_resource_region_needs_no_defence(self):
        self.build()
        names = [region.name for region in self.multiworld.get_regions(self.world.player)
                 if isinstance(region, ScenarioResourceRegion)]
        self.assertTrue(names)
        self.assertEqual([], [name for name in names if name.endswith(", needing no defence")])


if __name__ == "__main__":
    unittest.main()
