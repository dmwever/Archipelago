from BaseClasses import CollectionState

from . import bases
from ..locations.Ages import Age2AgeData
from ..locations.Campaigns import Age2CampaignData
from ..locations.Scenarios import Age2ScenarioData
from ..Options import ExistingTechs
from ..regions.scenarios.ScenarioAgeRegions import ScenarioAgeEntrance, ScenarioAgeEntranceKind

SCOURGE = "The Scourge of God"
WALLS = "The Walls of Constantinople"


class AgeRegionTestBase(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]

    def entrances_into(self, region_name: str) -> dict[str, str]:
        region = self.multiworld.get_region(region_name, self.world.player)
        return {entrance.name: entrance.parent_region.name for entrance in region.entrances}

    def region_names(self) -> set[str]:
        return {region.name for region in self.multiworld.get_regions(self.world.player)}


class TestAnAgeIsARegionPerScenario(AgeRegionTestBase):

    def test_an_age_advanced_to_is_reached_from_its_advanced_region(self):
        self.build(shuffle_ages=True)
        self.assertEqual({f"{SCOURGE}: Feudal Age reached": f"{SCOURGE}: Advanced to Feudal Age"},
                         self.entrances_into(f"{SCOURGE}: Feudal Age"))
        self.assertEqual({f"{SCOURGE}: Advance to Feudal Age": SCOURGE},
                         self.entrances_into(f"{SCOURGE}: Advanced to Feudal Age"))

    def test_an_age_started_in_is_entered_from_the_scenario_and_never_advanced_to(self):
        self.build(shuffle_ages=True)
        self.assertEqual({f"{WALLS}: Started in Castle Age": WALLS},
                         self.entrances_into(f"{WALLS}: Castle Age"))
        self.assertNotIn(f"{WALLS}: Advanced to Castle Age", self.region_names())

    def test_the_advance_entrance_asks_the_paid_advance(self):
        self.build(shuffle_ages=True)
        scourge = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        entrance = self.multiworld.get_entrance(f"{SCOURGE}: Advance to Castle Age", self.world.player)
        self.assertIsInstance(entrance, ScenarioAgeEntrance)
        self.assertEqual(ScenarioAgeEntranceKind.advance, entrance.kind)
        self.assertIs(scourge.ages.can_advance_in_run(Age2AgeData.CASTLE).resolve(self.world), entrance.access_rule)

    def test_can_advance_asks_the_scenario_age_region(self):
        self.build(shuffle_ages=True)
        scourge = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        resolved = scourge.ages.can_advance(Age2AgeData.FEUDAL).resolve(self.world)
        self.assertEqual(f"{SCOURGE}: Feudal Age", resolved.child.region_name)
        self.assertEqual(f"{SCOURGE} can advance to the Feudal Age", resolved.label)

    def test_a_locked_scenario_s_age_reaches_nothing(self):
        self.build(shuffle_ages=True)
        state = CollectionState(self.multiworld)
        for item in self.multiworld.itempool:
            if item.name != "Progressive Attila Scenario":
                state.collect(item, prevent_sweep=True)
        state.sweep_for_advancements()
        self.assertFalse(state.can_reach_region(f"{WALLS}: Castle Age", self.world.player))
        self.assertTrue(state.can_reach_region(f"{SCOURGE}: Feudal Age", self.world.player))

    def test_a_fixed_force_scenario_has_no_age_regions(self):
        self.build(shuffle_ages=True, enabled_campaigns={"Joan of Arc"}, starting_campaigns={"Joan of Arc"})
        prefix = f"{Age2ScenarioData.AP_JOAN_1.scenario_name}: "
        self.assertEqual([], [name for name in self.region_names() if name.startswith(prefix)])


class TestTheAgeLocationSitsInItsGlobalAdvancedRegion(AgeRegionTestBase):

    def test_the_global_regions_and_their_entrances(self):
        self.build(shuffle_ages=True)
        self.assertEqual("Advanced to Feudal Age",
                         self.world.get_location(Age2AgeData.FEUDAL.location_name).parent_region.name)
        self.assertEqual({f"Advanced to Feudal Age in {SCOURGE}": f"{SCOURGE}: Advanced to Feudal Age"},
                         self.entrances_into("Advanced to Feudal Age"))
        into_castle = self.entrances_into("Castle Age")
        self.assertEqual("Advanced to Castle Age", into_castle["Castle Age reached"])
        self.assertEqual(f"{WALLS}: Castle Age", into_castle[f"Castle Age in {WALLS}"])

    def test_an_age_above_the_scenario_s_cap_never_counts_for_its_location(self):
        self.build(shuffle_ages=True)
        self.assertIn(f"{SCOURGE}: Advanced to Imperial Age", self.region_names())
        self.assertNotIn(f"Advanced to Imperial Age in {SCOURGE}",
                         self.entrances_into("Advanced to Imperial Age"))

    def test_under_start_in_dark_age_a_castle_start_advances_to_castle(self):
        self.build(shuffle_ages=True, existing_techs=ExistingTechs.option_start_in_dark_age)
        self.assertEqual({f"Advanced to Castle Age in {scenario.scenario_name}"
                          for scenario in self.world.pool.scenarios.in_campaign(Age2CampaignData.ATTILA)},
                         set(self.entrances_into("Advanced to Castle Age")))

    def test_no_age_region_without_age_locations(self):
        self.build(shuffle_ages=False)
        self.assertNotIn("Advanced to Feudal Age", self.region_names())
        self.assertNotIn("Feudal Age", self.region_names())


class TestTheShimsAreGone(AgeRegionTestBase):
    campaigns = [campaign.campaign_name for campaign in Age2CampaignData]

    def test_no_ages_region_and_no_techs_links(self):
        self.build(shuffle_ages=True)
        names = self.region_names()
        self.assertNotIn("Ages", names)
        self.assertEqual([], [name for name in names if name.endswith(" Techs")])
