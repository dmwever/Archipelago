"""Defeat rules: "can P1 defeat this player", asked of a scenario's logic (ADR 0001)."""

from unittest import mock

from BaseClasses import CollectionState
from rule_builder.rules import Rule, True_

from . import bases
from ..Options import ExistingTechs, PartnerTrade
from ..items.Items import Age2ItemData
from ..locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Players import Age2PlayerData, Side
from ..locations.connections.ScenarioPlayers import SCENARIO_TO_PLAYERS
from ..logic.attila.attila_1 import Attila1StartingState
from ..logic.attila.attila_2 import Attila2StartingState
from ..logic.custom_logic.Named import Named
from ..logic.custom_logic.ScenarioQuestions import ScenarioHasEasyResource, ScenarioHasSomeResource

PARTNER_TRADES = (
    PartnerTrade.option_none,
    PartnerTrade.option_allies,
    PartnerTrade.option_allies_and_enemies,
)


class TestDefeatRules(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
    starting_campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def setUp(self):
        self.build()

    def logic_and_players(self):
        """Every player with a defeat rule: not every player has one, only those victory or
        trade asks about."""
        for scenario in SCENARIO_TO_PLAYERS:
            scenario_logic = self.world.rules.logic.for_scenario(scenario)
            for player in scenario_logic.starting_state.defeat_rules(scenario_logic):
                yield scenario_logic, player

    def test_asking_twice_returns_the_same_rule(self):
        for scenario_logic, player in self.logic_and_players():
            with self.subTest(player=player):
                defeats = scenario_logic.player_logic.defeats
                self.assertIs(defeats(player), defeats(player))

    def test_every_player_can_be_defeated(self):
        for scenario_logic, player in self.logic_and_players():
            with self.subTest(player=player):
                defeat = scenario_logic.player_logic.defeats(player).resolve(self.world)
                self.assertFalse(defeat.always_false)

    def test_the_rule_reads_as_defeat(self):
        for scenario_logic, player in self.logic_and_players():
            with self.subTest(player=player):
                rule = scenario_logic.player_logic.defeats(player)
                self.assertIsInstance(rule, Named)
                self.assertTrue(rule.label.endswith(f"can defeat {player.player_name}"), rule.label)

    def test_a_player_is_known_by_its_slot(self):
        """Slots are P2 to P8; P1 is the person playing and is never a Player."""
        for _, player in self.logic_and_players():
            with self.subTest(player=player):
                self.assertIn(player.slot, range(2, 9))

    def test_crucible_has_no_one_to_defeat(self):
        """Crucible's victory is the Kereyid monk, never a fight: every player is an ally."""
        players = SCENARIO_TO_PLAYERS[Age2ScenarioData.AP_GENGHIS_1]
        self.assertEqual([player for player in players if player.side is Side.ENEMY], [])

    def test_the_two_cities_share_one_rule(self):
        """Philippopolis and Marcianopolis are interchangeable: one rule, each under its own name."""
        scenario_logic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_3)
        philippopolis = scenario_logic.player_logic.defeats(Age2PlayerData.ATT3_PHILIPPOPOLIS)
        marcianopolis = scenario_logic.player_logic.defeats(Age2PlayerData.ATT3_MARCIANOPOLIS)
        self.assertIs(philippopolis.child, marcianopolis.child)
        self.assertNotEqual(philippopolis.label, marcianopolis.label)

    def test_every_defended_trade_partner_has_a_rule(self):
        """Partner trade waits on these: a building open once defeated needs a defeat to wait on."""
        for scenario, players in SCENARIO_TO_PLAYERS.items():
            scenario_logic = self.world.rules.logic.for_scenario(scenario)
            rules = scenario_logic.starting_state.defeat_rules(scenario_logic)
            for player in players:
                if player.can_trade_once_defeated:
                    with self.subTest(player=player):
                        self.assertIn(player, rules)

    def test_the_cities_that_offer_no_resistance_are_free(self):
        for scenario, player in (
            (Age2ScenarioData.AP_ATTILA_2, Age2PlayerData.ATT2_DYRRHACHIUM),
            (Age2ScenarioData.AP_ATTILA_2, Age2PlayerData.ATT2_THESSALONICA),
            (Age2ScenarioData.AP_GENGHIS_4, Age2PlayerData.GEN4_KIPCHAKS),
        ):
            with self.subTest(player=player):
                scenario_logic = self.world.rules.logic.for_scenario(scenario)
                defeat = scenario_logic.player_logic.defeats(player).resolve(self.world)
                self.assertTrue(defeat.always_true)

    def test_the_polish_take_a_castle_age_army(self):
        scenario_logic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_GENGHIS_5)
        polish = scenario_logic.player_logic.defeats(Age2PlayerData.GEN5_POLISH).resolve(self.world)
        self.assertFalse(polish.always_true)
        self.assertFalse(polish.always_false)

    def test_the_roman_army_falls_with_orleans(self):
        """The Western Roman Empire's army stands with Orléans: one rule, each under its own name."""
        scenario_logic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_4)
        orleans = scenario_logic.player_logic.defeats(Age2PlayerData.ATT4_ORLEANS)
        romans = scenario_logic.player_logic.defeats(Age2PlayerData.ATT4_WESTERN_ROMAN_EMPIRE)
        self.assertIs(orleans.child, romans.child)
        self.assertNotEqual(orleans.label, romans.label)


class TestEveryDefeatIsAnEvent(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
    starting_campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def written_rules(self, scenario: Age2ScenarioData) -> dict[Age2PlayerData, Rule]:
        scenario_logic = self.world.rules.logic.for_scenario(scenario)
        return scenario_logic.starting_state.defeat_rules(scenario_logic)

    def players_without_a_written_rule(self):
        for scenario, players in SCENARIO_TO_PLAYERS.items():
            written = self.written_rules(scenario)
            for player in players:
                if player not in written:
                    yield scenario, player

    def test_the_eastern_roman_empire_is_an_event_at_partner_trade_none(self):
        self.build(partner_trade=PartnerTrade.option_none)
        scenario = Age2ScenarioData.AP_ATTILA_1
        romans = Age2PlayerData.ATT1_EASTERN_ROMAN_EMPIRE
        event = self.world.get_location(romans.defeat_event(scenario.scenario_name))
        scenario_logic = self.world.rules.logic.for_scenario(scenario)
        self.assertEqual(scenario_logic.player_logic.defeats(romans).resolve(self.world),
                         event.access_rule)

    def test_every_written_defeat_is_an_event_in_every_setting(self):
        for partner_trade in PARTNER_TRADES:
            self.build(partner_trade=partner_trade)
            for scenario in SCENARIO_TO_PLAYERS:
                for player in self.written_rules(scenario):
                    with self.subTest(partner_trade=partner_trade, player=player.name):
                        self.world.get_location(player.defeat_event(scenario.scenario_name))

    def test_a_player_no_rule_asks_about_has_no_event(self):
        for partner_trade in PARTNER_TRADES:
            self.build(partner_trade=partner_trade)
            for scenario, player in self.players_without_a_written_rule():
                with self.subTest(partner_trade=partner_trade, player=player.name):
                    with self.assertRaises(KeyError):
                        self.world.get_location(player.defeat_event(scenario.scenario_name))

    def test_a_player_without_a_written_rule_cannot_be_defeated(self):
        self.build()
        for scenario, player in self.players_without_a_written_rule():
            scenario_logic = self.world.rules.logic.for_scenario(scenario)
            with self.subTest(player=player.name):
                defeat = scenario_logic.player_logic.defeats(player).resolve(self.world)
                self.assertTrue(defeat.always_false)


class TestVictoryIsAnEvent(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
    starting_campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def test_victory_and_completion_are_events_in_every_setting(self):
        for partner_trade in PARTNER_TRADES:
            self.build(partner_trade=partner_trade)
            with self.subTest(partner_trade=partner_trade):
                self.world.get_location("Victory")
            for scenario in SCENARIO_TO_PLAYERS:
                with self.subTest(partner_trade=partner_trade, scenario=scenario.name):
                    self.world.get_location("Complete " + scenario.scenario_name)


class TestADefeatRuleMatchesItsPlayer(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    def test_a_rule_for_a_player_the_table_leaves_out_fails(self):
        shipped = Attila2StartingState.defeat_rules
        self.enterContext(mock.patch.object(
            Attila2StartingState,
            "defeat_rules",
            lambda _self, scenario_logic: {
                **shipped(_self, scenario_logic),
                Age2PlayerData.ATT2_SOFIA: True_(),
            },
        ))
        with self.assertRaises(ValueError):
            self.build()

    def test_a_player_the_table_names_without_a_rule_fails(self):
        shipped = Attila1StartingState.defeat_rules
        self.enterContext(mock.patch.object(
            Attila1StartingState,
            "defeat_rules",
            lambda _self, scenario_logic: {
                player: rule for player, rule in shipped(_self, scenario_logic).items()
                    if player is not Age2PlayerData.ATT1_EASTERN_ROMAN_EMPIRE
            },
        ))
        with self.assertRaises(ValueError):
            self.build()


class TestDefeatAndTradeTerminate(bases.Age2RuleTestBase):
    """Trade with an enemy waits on its defeat, and a defeat asks for an army P1 has to pay for:
    building either must never come back round to itself."""
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
    starting_campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def test_every_defeat_and_trade_rule_builds(self):
        self.build(partner_trade=PartnerTrade.option_allies_and_enemies)
        for scenario in SCENARIO_TO_PLAYERS:
            scenario_logic = self.world.rules.logic.for_scenario(scenario)
            with self.subTest(scenario.name):
                for player in scenario_logic.starting_state.defeat_rules(scenario_logic):
                    scenario_logic.player_logic.defeats(player).resolve(self.world)
                scenario_logic.economy.can_earn_gold_by_partner_trade().resolve(self.world)
                scenario_logic.economy.can_earn_wood_by_partner_trade().resolve(self.world)
        self.assertEqual(set(), self.world.rules.logic.scenario_answers_open)


class TestACityBehindAnotherWaitsForIt(bases.Age2RuleTestBase):
    """Two opponents sit behind the cities in front of them: Genghis 3's Song, behind the Tanguts
    and Xi Xia, and Genghis 2's Kushluk, behind the Kara-Khitai. Their own defence is not the
    whole price of reaching them."""

    campaigns = ["Genghis Khan"]
    starting_campaigns = ["Genghis Khan"]

    KUSHLUKS_OWN_ARMY = (
        Age2ItemData.AP_GENGHIS_2_TAYICHIUD_BASE.item_name,
        Age2ItemData.STARTING_VILLAGER_FOOD.item_name,
        Age2ItemData.MILL.item_name,
        Age2ItemData.FARM.item_name,
        Age2ItemData.MARKET.item_name,
        Age2ItemData.STABLE.item_name,
        Age2ItemData.FEUDAL_AGE.item_name,
        Age2ItemData.CASTLE_AGE.item_name,
        Age2ItemData.UNIT_LINE_SPEARMAN.item_name,
        Age2ItemData.TECH_PIKEMAN.item_name,
        Age2ItemData.UNIT_LINE_MANGUDAI.item_name,
        Age2ItemData.UNIT_LINE_STEPPE_LANCER.item_name,
    )
    """Everything Kushluk's own defence asks for and nothing else, found by paring the whole item
    pool back while his defeat rule still held."""

    def defeat_rules(self, scenario: Age2ScenarioData) -> dict:
        scenario_logic = self.world.rules.logic.for_scenario(scenario)
        return scenario_logic.starting_state.defeat_rules(scenario_logic)

    def holds(self, scenario: Age2ScenarioData, player: Age2PlayerData, state) -> bool:
        scenario_logic = self.world.rules.logic.for_scenario(scenario)
        return bool(scenario_logic.player_logic.defeats(player).resolve(self.world)(state))

    def test_the_song_wait_on_the_tanguts_or_xi_xia(self):
        """The Song are the last city in, reached over one of the two in front of them."""
        self.build()
        rules = self.defeat_rules(Age2ScenarioData.AP_GENGHIS_3)
        in_front = rules[Age2PlayerData.GEN3_TANGUTS] | rules[Age2PlayerData.GEN3_XI_XIA]
        self.assertTrue(in_front in rules[Age2PlayerData.GEN3_SONG].children,
                        "the Song's rule does not ask for the Tanguts or Xi Xia")

    def test_kushluk_waits_on_the_kara_khitai(self):
        self.build()
        scenario_logic = self.world.rules.logic.for_scenario(Age2ScenarioData.AP_GENGHIS_2)
        rules = self.defeat_rules(Age2ScenarioData.AP_GENGHIS_2)
        in_front = scenario_logic.named("can get past the Kara-Khitai",
                                        rules[Age2PlayerData.GEN2_KARA_KHITAI])
        self.assertTrue(in_front in rules[Age2PlayerData.GEN2_KUSHLUK].children,
                        "Kushluk's rule does not ask for the Kara-Khitai")

    def test_kushluks_rule_carries_no_duplicate_clauses(self):
        """`&` splices two Ands together, so an unnamed rule anded in brings its clauses twice."""
        self.build()
        clauses = [str(clause)
                   for clause in self.defeat_rules(
                       Age2ScenarioData.AP_GENGHIS_2)[Age2PlayerData.GEN2_KUSHLUK].children]
        self.assertEqual(len(clauses), len(set(clauses)))

    def test_kushluks_own_army_is_not_enough(self):
        """Mangudai, Steppe Lancers and Pikemen out of the Tayichi'ud base answer everything
        Kushluk fields, and are still no answer to the Kara-Khitai standing in the way."""
        self.build()
        state = self.state_with(*self.KUSHLUKS_OWN_ARMY)
        genghis_2 = Age2ScenarioData.AP_GENGHIS_2
        self.assertFalse(self.holds(genghis_2, Age2PlayerData.GEN2_KARA_KHITAI, state))
        self.assertFalse(self.holds(genghis_2, Age2PlayerData.GEN2_KUSHLUK, state))

    def test_both_can_still_be_defeated(self):
        """A rule nothing can satisfy would pass the two above and break the scenario."""
        self.build()
        everything = self.state_without()
        self.assertTrue(self.holds(Age2ScenarioData.AP_GENGHIS_3,
                                   Age2PlayerData.GEN3_SONG, everything))
        self.assertTrue(self.holds(Age2ScenarioData.AP_GENGHIS_2,
                                   Age2PlayerData.GEN2_KUSHLUK, everything))


class TestACastleArmyPaysTheTownCenterItAdvancesAt(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    TOWN_CENTER_ITEMS = (
        Age2ItemData.TOWN_CENTER_WOOD.item_name,
        Age2ItemData.TOWN_CENTER_STONE.item_name,
    )

    def defeats_burgundy(self, state: CollectionState) -> bool:
        logic = self.world.rules.logic
        attila_4 = logic.for_scenario(Age2ScenarioData.AP_ATTILA_4)
        standing = {
            building: True_()
            for building in Age2BuildingData
                if building is not Age2BuildingData.TOWN_CENTER
        }
        self.addCleanup(logic.forget_answers)
        with (
            mock.patch.object(ScenarioHasEasyResource, "answer", lambda asked, scenario: True_()),
            mock.patch.object(ScenarioHasSomeResource, "answer", lambda asked, scenario: True_()),
            mock.patch.dict(attila_4.starting_state.starts_with_building, standing),
        ):
            logic.forget_answers()
            burgundy = attila_4.player_logic.defeats(Age2PlayerData.ATT4_BURGUNDY)
            defeats = burgundy.resolve(self.world)
        return bool(defeats(state))

    def test_without_the_town_center_items_burgundy_stands(self):
        self.build(existing_techs=ExistingTechs.option_start_in_dark_age)
        self.assertFalse(self.defeats_burgundy(self.state_without(*self.TOWN_CENTER_ITEMS)))

    def test_with_them_burgundy_falls(self):
        self.build(existing_techs=ExistingTechs.option_start_in_dark_age)
        self.assertTrue(self.defeats_burgundy(self.state_without()))
