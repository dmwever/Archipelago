import dataclasses

from rule_builder.rules import False_, HasAny, Or

from ..Options import Unitsanity
from ..client.handlers.install.UnitData import UnitData
from ..explain.Routes import routes_for
from ..items.Items import Age2ItemData
from ..locations.Buildings import Age2BuildingData, BuildingOption
from ..locations.Civilizations import Age2CivData
from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.connections.GameStrings import ESCORT_NAME_STRINGS
from ..regions.UnitRegions import UnitEntranceKind
from .bases import Age2RuleTestBase

HUNNIC_HORSE = "Own Hunnic Horse"
TOWN_CENTER = Age2ItemData.TOWN_CENTER.item_name
HUNS_SCENARIOS = {scenario for scenario in Age2ScenarioData if scenario.civ is Age2CivData.HUNS}
# The horse comes with the player's first Town Center, so a scenario that opens with one standing
# never pays it.
STANDING_TOWN_CENTER = {Age2ScenarioData.AP_ATTILA_3, Age2ScenarioData.AP_ATTILA_6}
# Attila 1's Town Center arrives with Bleda's Camp, and only once Bleda is dealt with, so the
# villagers from these raise the first one before it.
ATTILA_1_BUILDERS = (Age2ItemData.AP_ATTILA_1_ATTILAS_CAMP.item_name,
                     Age2ItemData.AP_ATTILA_1_ROMAN_VILLAGERS.item_name)


def canonical(value):
    if dataclasses.is_dataclass(value):
        return (type(value).__name__,
                tuple(canonical(getattr(value, field.name)) for field in dataclasses.fields(value)))
    if isinstance(value, (tuple, list, frozenset, set)):
        return tuple(sorted((canonical(member) for member in value), key=repr))
    return value


class HunnicHorseTestBase(Age2RuleTestBase):

    def build(self, **options):
        options.setdefault("unitsanity", Unitsanity.option_all)
        return super().build(**options)

    def ways_into(self, target):
        return {(entrance.kind, entrance.via)
                for region in self.world.regions.units.unit_regions.values()
                if region.target is target
                for entrance in region.entrances}

    def expected_town_center_rule(self):
        logic = self.world.rules.logic
        return Or(*[scenario.is_unlocked() & self.expected_first_town_center(scenario)
                    for scenario in logic.scenarios
                    if scenario.scenario.civ is Age2CivData.HUNS
                    and scenario.scenario not in STANDING_TOWN_CENTER])

    @staticmethod
    def expected_first_town_center(scenario):
        build = scenario.buildings.can_build(Age2BuildingData.TOWN_CENTER)
        if scenario.scenario is Age2ScenarioData.AP_ATTILA_1:
            build = HasAny(*ATTILA_1_BUILDERS) & build
        return scenario.named("builds the first Town Center", build)

    def scenario_logic(self, scenario):
        return next(sl for sl in self.world.rules.logic.scenarios if sl.scenario is scenario)


class TestTheHunsGetAHorseLocation(HunnicHorseTestBase):

    def test_an_attila_seed_has_the_location(self):
        self.build()
        self.assertIn(HUNNIC_HORSE, self.location_names())

    def test_its_rule_is_build_town_center_over_the_huns_scenarios(self):
        self.build()
        expected = self.expected_town_center_rule().resolve(self.world)
        self.assertEqual(canonical(expected), canonical(self.access_rule(HUNNIC_HORSE)))

    def test_each_huns_scenario_is_a_way_in(self):
        self.build()
        expected = {(UnitEntranceKind.town_center, scenario) for scenario in HUNS_SCENARIOS}
        self.assertEqual(self.ways_into(Age2EscortUnitData.HUNNIC_HORSE), expected)

    def test_it_is_reached_once_every_item_is_in(self):
        self.build()
        self.assertTrue(self.can_reach(HUNNIC_HORSE))


class TestNoHunsNoHorse(HunnicHorseTestBase):
    campaigns = ["Joan of Arc", "Genghis Khan"]
    starting_campaigns = ["Joan of Arc"]

    def test_a_seed_without_the_huns_has_no_location(self):
        self.build()
        self.assertNotIn(HUNNIC_HORSE, self.location_names())


class TestAStandingTownCenterIsNoRoute(HunnicHorseTestBase):

    def test_a_scenario_that_can_open_with_a_town_center_grants_no_horse(self):
        self.build()
        for scenario in STANDING_TOWN_CENTER:
            with self.subTest(scenario.scenario_name):
                granted = self.scenario_logic(scenario).units.is_granted(Age2EscortUnitData.HUNNIC_HORSE)
                self.assertEqual(canonical(granted.resolve(self.world)),
                                 canonical(False_().resolve(self.world)))

    def test_explain_offers_no_town_center_in_those_scenarios(self):
        self.build()
        offered = self.plain(HUNNIC_HORSE, self.state_without())
        self.assertIn(Age2ScenarioData.AP_ATTILA_2.scenario_name, offered)
        for scenario in STANDING_TOWN_CENTER:
            with self.subTest(scenario.scenario_name):
                self.assertNotIn(scenario.scenario_name, offered)


class TestAttila1BuildsItsFirstTownCenter(HunnicHorseTestBase):

    def test_it_needs_villagers_from_attilas_camp_or_the_romans(self):
        self.build()
        sl = self.scenario_logic(Age2ScenarioData.AP_ATTILA_1)
        granted = sl.units.is_granted(Age2EscortUnitData.HUNNIC_HORSE).resolve(self.world)
        expected = self.expected_first_town_center(sl).resolve(self.world)
        self.assertEqual(canonical(granted), canonical(expected))

    def test_explain_offers_it_behind_those_villagers(self):
        self.build()
        route = next(route for route in routes_for(self.world, Age2EscortUnitData.HUNNIC_HORSE)
                     if route.action == "Builds First Town Center")
        ways = route.ways(self.scenario_logic(Age2ScenarioData.AP_ATTILA_1))
        self.assertTrue(ways)
        for way in ways:
            self.assertIn(repr(HasAny(*ATTILA_1_BUILDERS)), repr(way.unpaid))


class TestNoTownCenterNoHorse(HunnicHorseTestBase):

    def test_a_huns_scenario_that_cannot_build_a_town_center_is_no_route(self):
        self.build(shuffle_buildings={BuildingOption.base})
        self.assertTrue(self.can_reach(HUNNIC_HORSE, self.state_without()))
        self.assertFalse(self.can_reach(HUNNIC_HORSE, self.state_without(TOWN_CENTER)))


class TestTheInstalledRow(HunnicHorseTestBase):

    def test_install_writes_a_row_for_the_hunnic_horse(self):
        escort = Age2EscortUnitData.HUNNIC_HORSE
        rendered = UnitData([escort], (Age2CivData.HUNS,), Unitsanity.option_all).render()
        self.assertIn(f"    addUnit({escort.id}, 1869, {UnitData.NO_LINE}, ", rendered)

    def test_it_is_named_hunnic_horse(self):
        self.assertEqual(ESCORT_NAME_STRINGS[Age2EscortUnitData.HUNNIC_HORSE], 21135)


class TestOwnHorseIsUnchanged(HunnicHorseTestBase):

    def test_own_horse_keeps_its_identity(self):
        horse = Age2EscortUnitData.HORSE
        self.assertEqual((horse.id, horse.location_name, horse.escort_name, horse.game_id),
                         (601, "Own Horse", "Horse", 814))
        self.assertEqual(ESCORT_NAME_STRINGS[horse], 21052)

    def test_own_horse_still_comes_from_the_attila_1_trigger_alone(self):
        self.build()
        self.assertEqual(self.ways_into(Age2EscortUnitData.HORSE), {(UnitEntranceKind.trigger, Age2ScenarioData.AP_ATTILA_1)})


class TestExplainNamesTheTownCenter(HunnicHorseTestBase):

    def test_explain_offers_building_a_town_center(self):
        self.build()
        self.assertIn("Builds First Town Center", self.plain(HUNNIC_HORSE, self.state_without()))
