import hashlib
import unittest

from test.general import setup_solo_multiworld

from .. import Age2World
from ..client.handlers.install.TechData import TechData
from ..generation.pools.TechPool import TechPool
from ..locations.Ages import Age2AgeData
from ..locations.Buildings import Age2BuildingData
from ..locations.Civilizations import Age2CivData
from ..locations.FillerLocations import Age2FillerLocationData
from ..locations.Techs import Age2TechData, TechOption
from ..locations.connections.CivilizationTechs import CIV_TO_TECHS
from ..locations.connections.GameStrings import TECH_NAME_STRINGS, extended_tooltip_id
from ..Options import ShuffleUniqueTechs, Techsanity
from ..tools.recapture_string_ids import STEAM_STRINGS, VERDICT_OK, read_strings, verdict_for

SAXONS, VARANGIANS, DANES = 60, 61, 62

def unique_tech_civs() -> dict[Age2TechData, int]:
    return {
        Age2TechData.CLERICAL_RECRUITMENT_SAXONS: SAXONS,
        Age2TechData.SHIELD_WALL_SAXONS: SAXONS,
        Age2TechData.VENDEL_LEGACY_VARANGIANS: VARANGIANS,
        Age2TechData.GOTHIKON_VARANGIANS: VARANGIANS,
        Age2TechData.HAMASK_DANES: DANES,
        Age2TechData.NORTHMENS_FURY_DANES: DANES,
    }


def unique_tech_game_ids() -> dict[Age2TechData, int]:
    return {
        Age2TechData.CLERICAL_RECRUITMENT_SAXONS: 1491,
        Age2TechData.SHIELD_WALL_SAXONS: 1464,
        Age2TechData.VENDEL_LEGACY_VARANGIANS: 1473,
        Age2TechData.GOTHIKON_VARANGIANS: 1474,
        Age2TechData.HAMASK_DANES: 1484,
        Age2TechData.NORTHMENS_FURY_DANES: 1483,
    }


def unique_techs() -> list[Age2TechData]:
    return list(unique_tech_civs())


def new_techs() -> list[Age2TechData]:
    return [Age2TechData.CRANEQUINS, *unique_techs()]


def joan_world(techsanity: int) -> Age2World:
    world = setup_solo_multiworld(Age2World, ()).worlds[1]
    world.options.enabled_campaigns.value = {"Joan of Arc"}
    world.options.starting_campaigns.value = {"Joan of Arc"}
    world.options.techsanity.value = techsanity
    world.generate_early()
    world.create_regions()
    world.create_items()
    return world


def location_names(world: Age2World) -> set[str]:
    return {location.name for location in world.multiworld.get_locations(world.player)}


def item_names(world: Age2World) -> set[str]:
    multiworld = world.multiworld
    return {item.name for item in multiworld.itempool + multiworld.precollected_items[world.player]}


def let_franks_research_the_unique_techs(test: unittest.TestCase) -> None:
    franks = Age2CivData.FRANKS
    franks_techs = CIV_TO_TECHS[franks]
    test.addCleanup(CIV_TO_TECHS.__setitem__, franks, franks_techs)
    CIV_TO_TECHS[franks] = franks_techs + unique_techs()


class TestCranequinsInAFrankishSeed(unittest.TestCase):
    def test_techsanity_generic_makes_cranequins_a_location_and_an_item(self):
        world = joan_world(Techsanity.option_generic)
        self.assertIn("Research Cranequins", location_names(world))
        self.assertIn("Cranequins", item_names(world))

    def test_techsanity_all_makes_cranequins_a_location_and_an_item(self):
        world = joan_world(Techsanity.option_all)
        self.assertIn("Research Cranequins", location_names(world))
        self.assertIn("Cranequins", item_names(world))

    def test_techsanity_units_leaves_cranequins_out(self):
        world = joan_world(Techsanity.option_units)
        self.assertNotIn("Research Cranequins", location_names(world))
        self.assertNotIn("Cranequins", item_names(world))


class TestCranequinsCivilisations(unittest.TestCase):
    def test_franks_can_research_cranequins(self):
        self.assertIn(Age2TechData.CRANEQUINS, CIV_TO_TECHS[Age2CivData.FRANKS])
        TechData([Age2TechData.CRANEQUINS], civs=[Age2CivData.FRANKS]).rows()

    def test_huns_and_mongols_cannot_research_cranequins(self):
        for civ in (Age2CivData.HUNS, Age2CivData.MONGOLS):
            with self.subTest(civ.campaign_name):
                self.assertNotIn(Age2TechData.CRANEQUINS, CIV_TO_TECHS[civ])
                with self.assertRaises(ValueError):
                    TechData([Age2TechData.CRANEQUINS], civs=[civ]).rows()

    def test_cranequins_is_a_regional_generic_imperial_tech_at_the_archery_range(self):
        cranequins = Age2TechData.CRANEQUINS
        self.assertEqual(set(cranequins.tech_options), {TechOption.generic, TechOption.regional})
        self.assertEqual(cranequins.buildings, [Age2BuildingData.ARCHERY_RANGE])
        self.assertEqual(cranequins.age, Age2AgeData.IMPERIAL)
        self.assertFalse(cranequins.item.type.is_unique)
        self.assertFalse(cranequins.item.type.is_upgrade)


class TestTheNewUniqueTechs(unittest.TestCase):
    def test_each_is_a_generic_unique_castle_tech_of_its_civilisation(self):
        for tech, civ in unique_tech_civs().items():
            with self.subTest(tech.name):
                self.assertEqual(set(tech.tech_options), {TechOption.generic, TechOption.unique})
                self.assertEqual(tech.buildings, [Age2BuildingData.CASTLE])
                self.assertTrue(tech.item.type.is_unique)
                self.assertEqual(tech.item.type.civ, civ)
                self.assertEqual(tech.item.type.game_id, unique_tech_game_ids()[tech])
                self.assertEqual(tech.location_name, f"Research {tech.item.item_name}")

    def test_none_is_a_location_while_no_shipped_civilisation_owns_it(self):
        for tech in unique_techs():
            with self.subTest(tech.name):
                self.assertFalse([civ for civ in Age2CivData if tech in CIV_TO_TECHS[civ]])
                with self.assertRaises(ValueError):
                    TechData([tech], civs=tuple(Age2CivData)).rows()

    def test_each_is_a_location_once_a_civilisation_in_the_seed_owns_it(self):
        let_franks_research_the_unique_techs(self)
        rows = TechData(unique_techs(), civs=[Age2CivData.FRANKS]).rows()
        self.assertEqual({row.tech for row in rows if row.is_location}, set(unique_techs()))

    def test_each_is_held_back_unless_shuffle_unique_techs_is_on(self):
        pool = TechPool.__new__(TechPool)
        for tech in unique_techs():
            with self.subTest(tech.name):
                pool._shuffle_uniques = ShuffleUniqueTechs.option_unshuffled
                self.assertFalse(pool.is_unique_shuffled(tech))
                pool._shuffle_uniques = ShuffleUniqueTechs.option_shuffled
                self.assertTrue(pool.is_unique_shuffled(tech))


@unittest.skipUnless(STEAM_STRINGS.is_file(), "needs the game's English strings file")
class TestTheStringIdsVerify(unittest.TestCase):
    def test_every_new_tech_tooltip_names_its_tech(self):
        strings = read_strings(STEAM_STRINGS)
        for tech in new_techs():
            with self.subTest(tech.name):
                self.assertEqual(
                    verdict_for(TECH_NAME_STRINGS[tech], extended_tooltip_id(tech), strings),
                    VERDICT_OK)


class TestInstallWritesThem(unittest.TestCase):
    def test_install_writes_the_cranequins_row(self):
        cranequins = Age2TechData.CRANEQUINS
        rendered = TechData([cranequins], civs=[Age2CivData.FRANKS]).render()
        self.assertIn(
            f"    addTech(3898, 1452, 1452, -1, 0, 0, {Age2AgeData.IMPERIAL.value}, 1, -1, "
            f"{extended_tooltip_id(cranequins)});", rendered)

    def test_install_writes_a_row_for_each_unique_tech(self):
        let_franks_research_the_unique_techs(self)
        rendered = TechData(unique_techs(), civs=[Age2CivData.FRANKS]).render()
        for tech, civ in unique_tech_civs().items():
            with self.subTest(tech.name):
                game_id = unique_tech_game_ids()[tech]
                self.assertIn(
                    f"    addTech({tech.item.id}, {game_id}, {game_id}, {civ}, 0, 1, "
                    f"{tech.age.value}, 1, -1, {extended_tooltip_id(tech)});", rendered)


NEW_ITEM_NAMES = {"Cranequins", "Clerical Recruitment (Saxons)", "Shield Wall (Saxons)",
                  "Vendel Legacy (Varangians)", "Gothikon (Varangians)", "Hamask (Danes)",
                  "Northmen's Fury (Danes)"}
NEW_LOCATION_NAMES = {f"Research {name}" for name in NEW_ITEM_NAMES}
MILESTONE_LOCATION_NAMES = {milestone.location_name for milestone in Age2FillerLocationData}


def fingerprint(table: dict[str, int], leave_out: set[str]) -> tuple[int, str]:
    rows = sorted((name, value) for name, value in table.items() if name not in leave_out)
    return len(rows), hashlib.sha256(repr(rows).encode()).hexdigest()


class TestNoExistingIdMoved(unittest.TestCase):
    # The fingerprints hash (name, id) pairs, so a rename moves them too. Re-pinned for 0.3.1:
    # #242 added Own Hunnic Horse (948 -> 949 locations) and #239 renamed items and locations
    # with every id unchanged (test_name_scheme.TestIdsUnchanged checks the ids themselves).
    def test_every_item_id_from_before_is_unchanged(self):
        self.assertEqual(
            fingerprint(Age2World.item_name_to_id, NEW_ITEM_NAMES),
            (611, "b633b370ccfce5841931056fbe64d77cd7fc6b05c70dd22108276a36722c7aaf"))

    def test_every_location_id_from_before_is_unchanged(self):
        self.assertEqual(
            fingerprint(Age2World.location_name_to_id, NEW_LOCATION_NAMES | MILESTONE_LOCATION_NAMES),
            (949, "cfd4c5b60e0bdfc7fb34d6032c95eb131bf126d8b9812f0fb579c8715e97591f"))

    def test_the_new_ids_continue_the_tech_sequence(self):
        self.assertEqual([tech.id for tech in new_techs()], list(range(3898, 3905)))
        self.assertEqual([tech.item.id for tech in new_techs()], list(range(3898, 3905)))
