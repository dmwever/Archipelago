import json
import pathlib
import unittest
from collections import Counter

from .. import Age2World
from ..items import Items
from ..items.Items import (
    Age2ItemData,
    Building,
    CATEGORY_TO_ITEMS,
    Mercenary,
    ScenarioItem,
    Tech,
    UnitBuilding,
    UnitLine,
    UnitUpgrade,
    VillagerProfession,
)
from ..locations.Ages import SHUFFLED_AGES, Age2AgeData
from ..locations.Buildings import Age2BuildingData
from ..locations.Campaigns import Age2CampaignData
from ..locations.Civilizations import Age2CivData
from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.FillerLocations import Age2FillerLocationData
from ..locations.Heroes import Age2HeroData
from ..locations.Locations import Age2LocationType, Age2ScenarioLocationData
from ..locations.Scenarios import CAMPAIGN_TO_SCENARIOS, Age2ScenarioData
from ..locations.Techs import Age2TechData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.Units import Age2UnitData
from ..locations.VillagerJobs import Age2VillagerJobData
from ..locations.connections import LocationMapping
from ..locations.connections.CivilizationTechs import CIV_TO_TECHS

IDS_BEFORE = pathlib.Path(__file__).with_name("ids_before_rename.json")

SCENARIO_SCOPED = (ScenarioItem, Mercenary)
GROUP_OF_TYPE = {
    Tech: "Tech",
    UnitLine: "Unit",
    UnitUpgrade: "Unit",
    UnitBuilding: "Unit",
    VillagerProfession: "Unit",
    Building: "Building",
}
PREFIXES = ("Tech: ", "Unit: ", "Building: ")
ITEMS = [item for item in Age2ItemData if item is not Age2ItemData.SKIP]
AGE_GROUPS = ("Feudal Age Unlocks", "Castle Age Unlocks", "Imperial Age Unlocks")


def scoped_items() -> list[Age2ItemData]:
    return [item for item in ITEMS if item.type_data in SCENARIO_SCOPED]


def without_title(name: str, scenario: Age2ScenarioData) -> str:
    return name.removeprefix(f"{scenario.scenario_name}: ")


def other_location_names() -> list[str]:
    return [*(age.location_name for age in SHUFFLED_AGES),
            *(data.location_name for kind in (Age2BuildingData, Age2TechData, Age2UnitData,
                                              Age2UnitLineData, Age2VillagerJobData, Age2HeroData,
                                              Age2EscortUnitData)
              for data in kind)]


class TestScenarioNames(unittest.TestCase):
    def test_no_scenario_item_carries_its_campaign(self) -> None:
        for item in scoped_items():
            for campaign in Age2CampaignData:
                self.assertFalse(item.item_name.startswith(f"{campaign.short_name}, "), item.item_name)
                self.assertFalse(item.item_name.startswith(f"{campaign.campaign_name}, "),
                                 item.item_name)

    def test_only_a_name_shared_with_another_item_or_location_carries_its_scenario(self) -> None:
        named = [(item.item_name, item.type.vanilla_scenario) for item in scoped_items()]
        named += [(location.global_name(), location.scenario) for location in Age2ScenarioLocationData]
        shared = Counter([item.item_name for item in ITEMS if item.type_data not in SCENARIO_SCOPED]
                         + [without_title(name, scenario) for name, scenario in named]
                         + other_location_names())
        for name, scenario in named:
            with self.subTest(name):
                titled = name.startswith(f"{scenario.scenario_name}: ")
                self.assertEqual(shared[without_title(name, scenario)] > 1, titled)

    def test_every_victory_names_its_scenario(self) -> None:
        for location in Age2ScenarioLocationData:
            if location.type == Age2LocationType.VICTORY:
                self.assertEqual(f"{location.scenario.scenario_name}: Victory", location.global_name())

    def test_both_transport_ships_and_the_scenario_dock_carry_their_scenario(self) -> None:
        self.assertEqual("An Unlikely Messiah: Transport Ships", Age2ItemData.AP_JOAN_1_TRANSPORT.item_name)
        self.assertEqual("The Cleansing of the Loire: Transport Ships",
                         Age2ItemData.AP_JOAN_3_TRANSPORT.item_name)
        self.assertEqual("The Maid of Orleans: Dock", Age2ItemData.AP_JOAN_2_DOCK.item_name)
        self.assertEqual("An Unlikely Messiah: Victory", Age2ScenarioLocationData.JOAN1_VICTORY.global_name())

    def test_an_unshared_scenario_name_is_plain(self) -> None:
        self.assertEqual("Transport Ship", Age2ItemData.AP_GENGHIS_3_TRANSPORT.item_name)
        self.assertEqual("Scythian Mangudai", Age2ItemData.AP_ATTILA_1_MANGUDAI.item_name)
        self.assertEqual("Unite the Huns Under Attila",
                         Age2ScenarioLocationData.ATT1_UNITE_THE_HUNS.global_name())


class TestUnlockNames(unittest.TestCase):
    def test_no_item_carries_an_item_group_prefix(self) -> None:
        for item in ITEMS:
            self.assertFalse(item.item_name.startswith(PREFIXES), item.item_name)

    def test_every_unit_upgrade_says_it_is_one(self) -> None:
        for item in CATEGORY_TO_ITEMS[UnitUpgrade]:
            self.assertTrue(item.item_name.endswith(" (Unit Upgrade)"), item.item_name)
        for item in ITEMS:
            if item.type_data is not UnitUpgrade:
                self.assertNotIn("(Unit Upgrade)", item.item_name)

    def test_unlocks_keep_their_bare_names(self) -> None:
        self.assertEqual("Elite Tarkan (Huns)", Age2ItemData.TECH_ELITE_TARKAN_HUNS.item_name)
        self.assertEqual("Gunpowder (Unit Upgrade)", Age2ItemData.UPGRADE_GUNPOWDER.item_name)
        self.assertEqual("Archer Line", Age2ItemData.UNIT_LINE_ARCHER.item_name)
        self.assertEqual("Wonder", Age2ItemData.WONDER.item_name)
        self.assertEqual("Builder", Age2ItemData.PROFESSION_BUILDER.item_name)
        self.assertEqual("Barracks Units", Age2ItemData.BUILDING_UNITS_BARRACKS.item_name)

    def test_the_other_items_and_generic_locations_keep_their_names(self) -> None:
        for item, name in ((Age2ItemData.FEUDAL_AGE, "Feudal Age"), (Age2ItemData.FILLER_WOOD_SMALL, "+100 Wood"),
                           (Age2ItemData.STARTING_GOLD_LARGE, "+250 Starting Gold"),
                           (Age2ItemData.TOWN_CENTER_WOOD, "Starting Town Center Wood"),
                           (Age2ItemData.ATTILA_THE_HUN, "Attila the Hun Campaign"),
                           (Age2ItemData.PROGRESSIVE_JOAN_SCENARIO, "Progressive Joan of Arc Scenario"),
                           (Age2ItemData.TRAP_WOLOLO, "Wololo Trap"), (Age2ItemData.VICTORY, "Victory"),
                           (Age2ItemData.SKIP, "Skip")):
            self.assertEqual(name, item.item_name)
        self.assertEqual("Research Elite Tarkan (Huns)", Age2TechData.ELITE_TARKAN_HUNS.location_name)
        self.assertEqual("Own Archer Line", Age2UnitLineData.ARCHER_LINE.location_name)


class TestIdsUnchanged(unittest.TestCase):
    def test_every_id_matches_the_ids_before_the_rename(self) -> None:
        before = json.loads(IDS_BEFORE.read_text(encoding="utf-8"))
        self.assertEqual(before["items"], {item.name: item.id for item in ITEMS})
        now = {f"Age2AgeData.{age.name}": age.id for age in SHUFFLED_AGES}
        for kind in (Age2ScenarioLocationData, Age2BuildingData, Age2TechData, Age2UnitData,
                     Age2UnitLineData, Age2VillagerJobData, Age2HeroData, Age2EscortUnitData):
            now.update({f"{kind.__name__}.{data.name}": data.id for data in kind})
        self.assertEqual(before["locations"], now)
        self.assertEqual(set(before["items"].values()), set(Items.item_id_to_name))
        milestones = {milestone.id for milestone in Age2FillerLocationData}
        self.assertEqual(set(before["locations"].values()) | milestones,
                         set(LocationMapping.location_id_to_name))


class TestGroups(unittest.TestCase):
    items = Age2World.item_name_groups
    locations = Age2World.location_name_groups

    def both(self, name: str) -> tuple[set[str], set[str]]:
        return self.items.get(name, set()), self.locations.get(name, set())

    def test_a_numbered_scenario_group_equals_its_titled_one(self) -> None:
        self.assertEqual(self.items.get("Attila 4"), self.items.get("A Barbarian Betrothal"))
        self.assertEqual(self.locations["Attila 4"], self.locations["A Barbarian Betrothal"])
        self.assertIn("Defeat Metz", self.locations["Attila 4"])
        for scenario in Age2ScenarioData:
            numbered = f"{scenario.campaign.short_name} {scenario.chapter}"
            self.assertEqual(self.both(numbered), self.both(scenario.scenario_name), numbered)

    def test_a_scenario_group_holds_exactly_that_scenarios_items_and_locations(self) -> None:
        for scenario in Age2ScenarioData:
            items, locations = self.both(scenario.scenario_name)
            self.assertEqual({item.item_name for item in scoped_items()
                              if item.type.vanilla_scenario is scenario}, items, scenario.name)
            self.assertEqual({location.global_name() for location in Age2ScenarioLocationData
                              if location.scenario is scenario}, locations, scenario.name)
        self.assertIn("Scythian Mangudai", self.items["Attila 1"])
        self.assertIn("The Maid of Orleans: Dock", self.items["The Maid of Orleans"])

    def test_a_campaign_is_the_union_of_its_scenarios(self) -> None:
        for campaign in Age2CampaignData:
            for side in (self.items, self.locations):
                union = set().union(*(side.get(f"{campaign.short_name} {scenario.chapter}", set())
                                      for scenario in CAMPAIGN_TO_SCENARIOS[campaign]))
                self.assertEqual(union, side[campaign.campaign_name], campaign.campaign_name)
        self.assertEqual(
            set().union(*(self.items.get(f"Attila {n}", set()) for n in range(1, 7))),
            self.items["Attila the Hun"])

    def test_the_item_group_groups_hold_their_kind_of_unlock_and_matching_locations(self) -> None:
        self.assertIn("Gunpowder (Unit Upgrade)", self.items["Unit"])
        self.assertIn("Farmer", self.items["Unit"])
        self.assertIn("Archer Line", self.items["Unit"])
        self.assertIn("Castle Units", self.items["Unit"])
        self.assertIn("Loom", self.items["Tech"])
        self.assertIn("Wonder", self.items["Building"])
        for group in ("Tech", "Unit", "Building"):
            self.assertEqual({item.item_name for item in ITEMS if GROUP_OF_TYPE.get(item.type_data) == group},
                             self.items[group])
        self.assertEqual({tech.location_name for tech in Age2TechData}, self.locations["Tech"])
        self.assertEqual({building.location_name for building in Age2BuildingData}, self.locations["Building"])
        self.assertIn("Own Arbalester", self.locations["Unit"])
        self.assertIn("Own Archer Line", self.locations["Unit"])
        self.assertIn("Own Farmer (Female)", self.locations["Unit"])

    def test_an_age_group_reads_each_sides_own_age(self) -> None:
        self.assertNotIn("Dark Age Unlocks", self.items)
        self.assertNotIn("Dark Age Unlocks", self.locations)
        self.assertEqual(Age2AgeData.FEUDAL, Age2ItemData.UNIT_LINE_ARCHER.type.age)
        self.assertEqual(Age2AgeData.IMPERIAL, Age2UnitData.ARBALESTER.age)
        self.assertIn("Own Arbalester", self.locations["Imperial Age Unlocks"])
        self.assertIn("Archer Line", self.items["Feudal Age Unlocks"])
        self.assertIn("Crop Rotation", self.items["Imperial Age Unlocks"])
        self.assertIn("Castle", self.items["Castle Age Unlocks"])
        self.assertIn("Build Castle", self.locations["Castle Age Unlocks"])
        self.assertIn("Research Heavy Plow", self.locations["Castle Age Unlocks"])

    def test_no_age_group_holds_an_upgrade_or_a_profession(self) -> None:
        ageless = {item.item_name for item in CATEGORY_TO_ITEMS[UnitUpgrade] + CATEGORY_TO_ITEMS[VillagerProfession]}
        for group in AGE_GROUPS:
            self.assertFalse(ageless & self.items[group], group)

    def test_a_civ_group_holds_what_the_civ_researches_and_trains(self) -> None:
        self.assertIn(Age2TechData.TOWN_WATCH, CIV_TO_TECHS[Age2CivData.HUNS])
        self.assertIn("Town Watch", self.items["Huns"])
        self.assertNotIn(Age2TechData.CROP_ROTATION, CIV_TO_TECHS[Age2CivData.HUNS])
        self.assertNotIn("Crop Rotation", self.items["Huns"])
        self.assertIn("Elite Tarkan (Huns)", self.items["Huns"])
        self.assertIn("Tarkan Line", self.items["Huns"])
        self.assertNotIn("Longbowman Line", self.items["Huns"])
        self.assertIn("Research Town Watch", self.locations["Huns"])
        self.assertNotIn("Research Crop Rotation", self.locations["Huns"])
        self.assertIn("Own Tarkan", self.locations["Huns"])
        self.assertIn("Crop Rotation", self.items["Franks"])
        self.assertIn("Mangudai Line", self.items["Mongols"])

    def test_only_the_implemented_civs_have_groups(self) -> None:
        self.assertNotIn("Britons", self.items)
        self.assertNotIn("Britons", self.locations)

    def test_no_civ_group_holds_a_civ_neutral_unit_item(self) -> None:
        neutral = {item.item_name for item in CATEGORY_TO_ITEMS[UnitUpgrade]
                   + CATEGORY_TO_ITEMS[UnitBuilding] + CATEGORY_TO_ITEMS[VillagerProfession]}
        for civ in Age2CivData:
            self.assertFalse(neutral & self.items[civ.campaign_name], civ.campaign_name)

    def test_every_group_member_is_a_real_name(self) -> None:
        for name, members in self.items.items():
            self.assertTrue(members, name)
            self.assertLessEqual(members, set(Age2World.item_name_to_id), name)
        for name, members in self.locations.items():
            self.assertTrue(members, name)
            self.assertLessEqual(members, set(Age2World.location_name_to_id), name)

    def test_the_groups_share_names_across_sides(self) -> None:
        for name in ("Attila the Hun", "Joan 2", "The Rising", "Tech", "Unit", "Building", *AGE_GROUPS,
                     *(civ.campaign_name for civ in Age2CivData)):
            self.assertIn(name, self.items, name)
            self.assertIn(name, self.locations, name)

    def test_no_group_is_named_like_an_item_or_a_location(self) -> None:
        self.assertFalse(set(self.items) & set(Age2World.item_name_to_id))
        self.assertFalse(set(self.locations) & set(Age2World.location_name_to_id))


if __name__ == "__main__":
    unittest.main()
