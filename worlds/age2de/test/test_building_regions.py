from BaseClasses import CollectionState, Entrance
from rule_builder.rules import False_, Has

from . import bases
from ..generation.LocalStart import items_behind
from ..locations.Buildings import Age2BuildingData
from ..locations.Campaigns import Age2CampaignData
from ..locations.Scenarios import Age2ScenarioData
from ..Options import Techsanity
from ..regions.scenarios.ScenarioBuildingRegions import ScenarioBuildingEntranceKind, ScenarioBuildingRegion


class TestTheOldHubsAreGone(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def test_no_build_hub_and_no_standing_hub(self):
        self.build(techsanity=Techsanity.option_all)
        names = {region.name for region in self.multiworld.get_regions(self.world.player)}
        self.assertNotIn("Can Build", names)
        self.assertNotIn("Starts With Building", names)
        self.assertFalse([name for name in names if name.startswith("Standing ")])

class TestABuildingIsARegionPerScenario(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]

    def test_the_build_location_sits_in_its_global_built_region(self):
        self.build()
        location = self.world.get_location(Age2BuildingData.BARRACKS.location_name)
        self.assertEqual("Built Barracks", location.parent_region.name)
        self.assertIn("Built Barracks in The Scourge of God",
                      {entrance.name for entrance in location.parent_region.entrances})

    def test_a_standing_building_is_one_entrance_holding_the_whole_starting_rule(self):
        self.build()
        scourge = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        standing = bases.building_entrances(self.world, ScenarioBuildingEntranceKind.standing)
        entrance = standing[(Age2ScenarioData.AP_ATTILA_1, Age2BuildingData.STABLE)]
        self.assertEqual("The Scourge of God: Stable standing", entrance.name)
        rule = scourge.starting_state.starts_with_building[Age2BuildingData.STABLE]
        self.assertIs(rule.resolve(self.world), entrance.access_rule)
        stables = [e for e in entrance.connected_region.entrances if e.name.endswith("standing")]
        self.assertEqual([entrance], stables)

    def test_has_building_asks_the_scenario_region(self):
        self.build()
        scourge = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        resolved = scourge.has_building(Age2BuildingData.BARRACKS).resolve(self.world)
        self.assertEqual("The Scourge of God: Barracks", resolved.child.region_name)

    def test_a_locked_scenario_s_building_reaches_nothing(self):
        self.build()
        state = CollectionState(self.multiworld)
        for item in self.multiworld.itempool:
            if item.name != "Progressive Attila Scenario":
                state.collect(item, prevent_sweep=True)
        state.sweep_for_advancements()
        self.assertFalse(state.can_reach_region("The Walls of Constantinople: Barracks",
                                                self.world.player))

    def test_two_entrances_of_one_name_are_a_builder_error(self):
        self.build()
        regions = self.world.regions
        scourge = regions.scenarios.scenario_regions[Age2ScenarioData.AP_ATTILA_1]
        with self.assertRaises(ValueError):
            regions.add_entrance(Entrance(self.world.player, "The Scourge of God", regions.origin), scourge)


class TestTheBuilderLessons(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def test_a_location_whose_rule_is_set_twice_keeps_the_last(self):
        self.build()
        location = self.world.get_location(Age2BuildingData.BARRACKS.location_name)
        self.world.set_rule(location, Has("Barracks"))
        self.world.set_rule(location, Has("Stable"))
        state = CollectionState(self.multiworld)
        state.collect(self.world.create_item("Barracks"), prevent_sweep=True)
        self.assertFalse(location.access_rule(state))
        state.collect(self.world.create_item("Stable"), prevent_sweep=True)
        self.assertTrue(location.access_rule(state))


class TestCompleteOpensTheNextScenario(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]

    def test_each_later_scenario_is_entered_by_completing_the_one_before(self):
        self.build()
        attila = self.world.pool.scenarios.in_campaign(Age2CampaignData.ATTILA)
        regions = self.world.regions.scenarios.scenario_regions
        self.assertEqual([attila[0].scenario_name],
                         [entrance.name for entrance in regions[attila[0]].entrances])
        for before, after in zip(attila, attila[1:]):
            with self.subTest(after.scenario_name):
                entrance, = regions[after].entrances
                self.assertEqual(f"Complete {before.scenario_name}", entrance.name)
                self.assertEqual(before.scenario_name, entrance.parent_region.name)

    def test_rules_have_no_doors(self):
        self.build()
        self.assertFalse(hasattr(self.world.rules, "doors"))


class TestLocalStartWalksBackOverRegions(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]

    def test_a_build_location_with_no_rule_of_its_own_finds_its_building_item(self):
        self.build(shuffle_buildings={"Economy", "Tech", "Military"})
        location = self.world.get_location(Age2BuildingData.BARRACKS.location_name)
        self.assertIn(Age2BuildingData.BARRACKS.item.item_name, items_behind(self.world, location))


class TestABuildingThatCannotStandHasNoRegion(bases.Age2RuleTestBase):
    campaigns = [campaign.campaign_name for campaign in Age2CampaignData]

    def test_the_logic_starts_with_exactly_the_buildings_the_scenario_starts_with(self):
        self.build()
        for scenario in self.world.rules.logic.scenarios:
            with self.subTest(scenario.scenario.scenario_name):
                authored = {building for building, rule in scenario.starting_state.starts_with_building.items()
                            if not isinstance(rule, False_)}
                self.assertEqual(set(scenario.scenario.starting_buildings), authored)

    def test_the_rising_has_no_donjon_region_and_its_has_building_is_false(self):
        self.build()
        rising = Age2ScenarioData.AP_JOAN_4
        names = {region.name for region in self.multiworld.get_regions(self.world.player)}
        self.assertNotIn(f"{rising.scenario_name}: Donjon", names)
        self.assertIn(f"{rising.scenario_name}: Barracks", names)
        has_donjon = self.world.rules.logic.for_scenario(rising).has_building(Age2BuildingData.DONJON)
        self.assertTrue(has_donjon.resolve(self.world).always_false)

    def test_a_fixed_force_scenario_has_no_building_regions(self):
        self.build()
        messiah = Age2ScenarioData.AP_JOAN_1
        self.assertEqual([], [region.name for region in self.multiworld.get_regions(self.world.player)
                              if isinstance(region, ScenarioBuildingRegion) and region.scenario is messiah])
