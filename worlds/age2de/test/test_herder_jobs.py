from BaseClasses import CollectionState

from .bases import Age2RuleTestBase
from ..Options import ShuffleVillager
from ..items.Items import Age2ItemData
from ..locations.Locations import Age2ScenarioLocationData
from ..locations.Players import Age2PlayerData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.VillagerJobs import Age2VillagerJobData

GENGHIS_3_UNLOCKED = (
    Age2ScenarioLocationData.GEN1_VICTORY.scenario.scenario_name + ": Unlock Next Scenario",
    Age2ScenarioLocationData.GEN2_VICTORY.scenario.scenario_name + ": Unlock Next Scenario",
    Age2ItemData.PROGRESSIVE_GENGHIS_SCENARIO.item_name,
    Age2ItemData.PROGRESSIVE_GENGHIS_SCENARIO.item_name,
)
GENGHIS_3_TRANSPORT = Age2ItemData.AP_GENGHIS_3_TRANSPORT.item_name
GENGHIS_3_ENGINEERS = Age2ItemData.AP_GENGHIS_3_ENGINEERS.item_name
HERDER_PROFESSION = (
    Age2ItemData.UNIT_LINE_VILLAGER.item_name,
    Age2ItemData.PROFESSION_HERDER.item_name,
)
HERDERS = (
    Age2VillagerJobData.HERDER_MALE,
    Age2VillagerJobData.HERDER_FEMALE,
)


class HerderTestBase(Age2RuleTestBase):

    def placed_herders(self) -> list[Age2VillagerJobData]:
        names = self.location_names()
        return [herder for herder in HERDERS if herder.location_name in names]

    def pooled_herder_items(self) -> int:
        herder = Age2ItemData.PROFESSION_HERDER.item_name
        return len([item for item in self.multiworld.itempool if item.name == herder])


class TestGenghis3PlacesTheHerder(HerderTestBase):

    campaigns = ["Genghis Khan"]
    starting_campaigns = ["Genghis Khan"]

    def test_a_genghis_3_seed_places_both_herders_and_pools_one_herder(self):
        self.build(shuffle_villager=ShuffleVillager.option_include_professions)
        self.assertEqual(self.placed_herders(), list(HERDERS))
        self.assertEqual(self.pooled_herder_items(), 1)


class TestNoGenghis3NoHerder(HerderTestBase):

    campaigns = ["Attila the Hun", "Joan of Arc"]
    starting_campaigns = ["Attila the Hun"]

    def test_a_seed_without_genghis_3_places_no_herder_and_pools_none(self):
        self.build(shuffle_villager=ShuffleVillager.option_include_professions)
        self.assertEqual(self.placed_herders(), [])
        self.assertEqual(self.pooled_herder_items(), 0)


class TestHerdingRedsPastures(HerderTestBase):

    campaigns = ["Genghis Khan"]
    starting_campaigns = ["Genghis Khan"]

    def setUp(self) -> None:
        super().setUp()
        self.build(shuffle_villager=ShuffleVillager.option_include_professions)

    def is_herder_in_logic(self, herder: Age2VillagerJobData, state: CollectionState) -> bool:
        return bool(self.access_rule(herder.location_name)(state))

    def assert_herds_once_the_engineers_land(self, herder: Age2VillagerJobData) -> None:
        without = self.state_with(*GENGHIS_3_UNLOCKED, GENGHIS_3_TRANSPORT, *HERDER_PROFESSION)
        self.assertFalse(self.is_herder_in_logic(herder, without))
        landed = self.state_with(
            *GENGHIS_3_UNLOCKED,
            GENGHIS_3_TRANSPORT,
            GENGHIS_3_ENGINEERS,
            *HERDER_PROFESSION,
        )
        self.assertTrue(self.is_herder_in_logic(herder, landed))
        self.assertNotIn(
            Age2ItemData.PASTURE.item_name,
            self.item_requirements(herder.location_name),
        )
        self.assertTrue(self.can_reach(herder.location_name, landed))

    def test_a_male_herder_works_reds_pastures_once_the_engineers_land(self):
        self.assert_herds_once_the_engineers_land(Age2VillagerJobData.HERDER_MALE)

    def test_a_female_herder_works_reds_pastures_once_the_engineers_land(self):
        self.assert_herds_once_the_engineers_land(Age2VillagerJobData.HERDER_FEMALE)

    def test_explain_shows_genghis_3_herding_reds_pastures(self):
        state = self.state_with(
            *GENGHIS_3_UNLOCKED,
            GENGHIS_3_TRANSPORT,
            GENGHIS_3_ENGINEERS,
            *HERDER_PROFESSION,
        )
        for herder in HERDERS:
            with self.subTest(herder.name):
                answer = self.plain(herder.location_name, state)
                self.assertTrue(answer.startswith(f"{herder.location_name} -> True"), answer)
                self.assertIn("3. Into China -> True", answer)

    def test_a_herder_still_needs_the_herder_profession(self):
        state = self.state_with(
            *GENGHIS_3_UNLOCKED,
            GENGHIS_3_TRANSPORT,
            GENGHIS_3_ENGINEERS,
            Age2ItemData.UNIT_LINE_VILLAGER.item_name,
        )
        for herder in HERDERS:
            with self.subTest(herder.name):
                self.assertFalse(self.is_herder_in_logic(herder, state))


class TestGenghis3DefeatsStillNeedTheInvasion(HerderTestBase):

    campaigns = ["Genghis Khan"]
    starting_campaigns = ["Genghis Khan"]

    def test_the_tanguts_xi_xia_and_song_still_ask_to_invade_china(self):
        self.build()
        scenario_logic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_GENGHIS_3)
        rules = scenario_logic.starting_state.defeat_rules(scenario_logic)
        invasion = f"{Age2ScenarioData.AP_GENGHIS_3.scenario_name} can invade China"
        for player in (
            Age2PlayerData.GEN3_TANGUTS,
            Age2PlayerData.GEN3_XI_XIA,
            Age2PlayerData.GEN3_SONG,
        ):
            with self.subTest(player.name):
                labels = [getattr(child, "label", None) for child in rules[player].children]
                self.assertIn(invasion, labels)
