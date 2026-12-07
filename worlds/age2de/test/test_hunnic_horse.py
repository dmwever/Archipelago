import dataclasses

from rule_builder.rules import Or

from ..Options import Unitsanity
from ..client.handlers.install.UnitData import UnitData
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
                for region in self.world.unit_regions.regions
                if region.target is target
                for entrance in region.entrances}

    def expected_town_center_rule(self):
        logic = self.world.rules.logic
        town_center = Age2BuildingData.TOWN_CENTER
        return Or(*[scenario.is_unlocked() & scenario.buildings.can_build(town_center)
                    for scenario in logic.scenarios
                    if scenario.scenario.civ is Age2CivData.HUNS])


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
        self.assertIn("Builds a Town Center", self.plain(HUNNIC_HORSE, self.state_without()))
