from BaseClasses import CollectionState

from . import bases
from ..Options import ExistingTechs, Unitsanity
from ..items.Items import Age2ItemData, Resource
from ..locations.Scenarios import Age2ScenarioData
from ..logic.custom_logic.EconomyRoute import Strength
from ..regions.scenarios.ScenarioResourceRegions import ScenarioResourceRegion

JOAN_3 = Age2ScenarioData.AP_JOAN_3
CROSSING = (
    Age2ItemData.AP_JOAN_3_TRANSPORT.item_name,
    Age2ItemData.UNIT_LINE_TRANSPORT_SHIP.item_name,
)
FAR_SHORE_GATHERERS = ("Gold Miners", "Stone Miners", "Hunters", "Shepherds", "Foragers")
NEAR_SHORE_ROUTES = (
    "Lumberjacks at a Town Center",
    "Lumberjacks at a Lumber Camp",
    "Fishermen at a Town Center",
    "Fishermen at a Mill",
    "Fishermen at a Dock",
    "Houses",
)


class Joan3FarShoreTestBase(bases.Age2RuleTestBase):
    campaigns = ["Joan of Arc"]
    starting_campaigns = ["Joan of Arc"]

    def setUp(self) -> None:
        self.build(
            existing_techs=ExistingTechs.option_start_in_dark_age,
            unitsanity=Unitsanity.option_all,
        )

    def running(self, state: CollectionState) -> set[str]:
        return bases.running_routes(self.world, JOAN_3, state)

    def reaches(self, resource: Resource, strength: Strength, state: CollectionState) -> bool:
        return self.can_reach_region(
            ScenarioResourceRegion.region_name(JOAN_3, resource, strength),
            state,
        )

    def far_shore_routes(self, running: set[str]) -> set[str]:
        return {name for name in running if name.startswith(FAR_SHORE_GATHERERS)}

    def without_the_crossing(self) -> CollectionState:
        return self.with_every_scenario_open(self.state_without(*CROSSING))

    def with_the_crossing(self) -> CollectionState:
        return self.with_every_scenario_open(self.state_without())


class TestJoan3FarShoreAsksForTheCrossing(Joan3FarShoreTestBase):
    def test_no_far_shore_gathering_without_the_crossing(self):
        self.assertEqual(set(), self.far_shore_routes(self.running(self.without_the_crossing())))

    def test_no_gold_or_stone_without_the_crossing(self):
        state = self.without_the_crossing()
        for resource in (Resource.GOLD, Resource.STONE):
            for strength in Strength:
                with self.subTest(resource=resource.name, strength=strength.name):
                    self.assertFalse(self.reaches(resource, strength, state))


class TestJoan3FarShoreWithTheCrossing(Joan3FarShoreTestBase):
    def test_far_shore_gathering_holds_with_the_crossing(self):
        running = self.far_shore_routes(self.running(self.with_the_crossing()))
        for gatherer in ("Gold Miners", "Stone Miners", "Shepherds", "Foragers"):
            with self.subTest(gatherer=gatherer):
                self.assertTrue(any(name.startswith(gatherer) for name in running), running)

    def test_gold_and_stone_with_the_crossing(self):
        state = self.with_the_crossing()
        for resource in (Resource.GOLD, Resource.STONE):
            for strength in Strength:
                with self.subTest(resource=resource.name, strength=strength.name):
                    self.assertTrue(self.reaches(resource, strength, state))


class TestJoan3NearShoreNeedsNoCrossing(Joan3FarShoreTestBase):
    def test_wood_and_fish_hold_without_the_crossing(self):
        running = self.running(self.without_the_crossing())
        for route in NEAR_SHORE_ROUTES:
            with self.subTest(route=route):
                self.assertIn(route, running)

    def test_some_wood_and_food_without_the_crossing(self):
        state = self.without_the_crossing()
        for resource in (Resource.WOOD, Resource.FOOD):
            with self.subTest(resource=resource.name):
                self.assertTrue(self.reaches(resource, Strength.SOME, state))
