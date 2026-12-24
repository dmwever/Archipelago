import unittest

from test.general import setup_solo_multiworld

from .. import Age2World
from ..Options import IncludeUniqueUnits, ShuffleVillager, Unitsanity, UnitsanityItems
from ..items.Items import (Age2ItemData, UnitBuilding, UnitLine, UnitUpgrade,
                           NAME_TO_ITEM)
from ..locations.Ages import Age2AgeData
from ..locations.Buildings import Age2BuildingData
from ..locations.connections.UnitBuildings import BUILDING_TO_UNITS_ITEM
from ..locations.connections.VillagerJobResources import JOB_TO_SCENARIOS
from ..locations.Scenarios import Age2ScenarioData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.Heroes import Age2HeroData
from ..locations.Units import Age2UnitData, UnitType
from ..locations.VillagerJobs import Age2VillagerJobData
from ..locations.connections.CivilizationUnits import CIV_TO_UNITS
from ..regions.scenarios.ScenarioUnitRegions import ScenarioUnitEntranceKind


class UnitPoolTestBase(unittest.TestCase):
    def build(self, **options) -> Age2World:
        # generate_early reads the campaign options, so it has to run after they are set.
        world = setup_solo_multiworld(Age2World, ()).worlds[1]
        world.options.enabled_campaigns.value = {"Attila the Hun", "Joan of Arc"}
        world.options.starting_campaigns.value = {"Attila the Hun"}
        for name, value in options.items():
            getattr(world.options, name).value = value
        world.generate_early()
        world.create_regions()
        world.create_items()
        self.world = world
        return world

    def build_with_rules(self, **options) -> Age2World:
        world = self.build(**options)
        world.set_rules()
        return world

    def own_locations(self, world: Age2World) -> list[str]:
        return [location.name for location in world.multiworld.get_locations(1)
                if location.name.startswith("Own ")]

    def unit_items(self, world: Age2World) -> list[Age2ItemData]:
        pooled = [NAME_TO_ITEM[item.name] for item in world.multiworld.itempool
                  if item.name in NAME_TO_ITEM]
        return [item for item in pooled
                if item.type_data in (UnitLine, UnitUpgrade, UnitBuilding)]


class TestUnitPool(UnitPoolTestBase):
    def test_unitsanity_off_makes_no_unit_locations(self):
        world = self.build(unitsanity=Unitsanity.option_none)
        self.assertEqual(self.own_locations(world), [])
        self.assertEqual(self.unit_items(world), [])

    def test_unit_line_checks_lines_and_all_checks_units(self):
        lines = self.build(unitsanity=Unitsanity.option_unit_line)
        line_names = {line.location_name for line in Age2UnitLineData}
        self.assertTrue(self.own_locations(lines))
        self.assertTrue(set(self.own_locations(lines)) <= line_names)

        every = self.build(unitsanity=Unitsanity.option_all)
        named = {unit.location_name for unit in Age2UnitData}             | {hero.location_name for hero in Age2HeroData}             | {escort.location_name for escort in Age2EscortUnitData}
        self.assertTrue(self.own_locations(every))
        self.assertTrue(set(self.own_locations(every)) <= named)

    def test_all_replaces_line_locations_rather_than_adding_to_them(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        placed = set(self.own_locations(world))
        self.assertFalse(placed & {line.location_name for line in Age2UnitLineData})

    def test_shuffle_villager_owns_the_villager_and_unitsanity_never_touches_it(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertNotIn(Age2UnitData.VILLAGER_MALE, world.pool.units.shuffled_units)
        self.assertNotIn(Age2UnitLineData.VILLAGER_MALE_LINE.location_name,
                         self.own_locations(world))
        self.assertFalse(world.pool.units.shuffled_villager)

    def test_yes_checks_the_line_and_professions_split_it_by_sex(self):
        plain = self.build(shuffle_villager=ShuffleVillager.option_yes,
                           unitsanity=Unitsanity.option_none)
        self.assertEqual(sorted(self.own_locations(plain)),
                         sorted([Age2UnitLineData.VILLAGER_MALE_LINE.location_name,
                                 Age2UnitLineData.VILLAGER_FEMALE_LINE.location_name]))

        jobs = self.build(shuffle_villager=ShuffleVillager.option_include_professions,
                          unitsanity=Unitsanity.option_none)
        placed = set(self.own_locations(jobs))
        # Two idle villagers and ten of the twelve jobs, twice. The Herder works a Pasture,
        # the Gurjaras' building and nobody else's; the Oyster Gatherer wants an oyster, and
        # no Attila or Joan map holds one.
        self.assertEqual(len(placed), 22)
        self.assertNotIn(Age2UnitLineData.VILLAGER_MALE_LINE.location_name, placed)
        self.assertIn(Age2UnitData.VILLAGER_MALE.location_name, placed)
        self.assertIn(Age2UnitData.VILLAGER_FEMALE.location_name, placed)
        self.assertTrue({job.location_name for job in Age2VillagerJobData
                         if job.job_name not in ("Herder", "Oyster Gatherer")} <= placed)
        self.assertNotIn(Age2VillagerJobData.OYSTER_GATHERER_MALE.location_name, placed)
        self.assertNotIn(Age2VillagerJobData.HERDER_MALE.location_name, placed)

    def test_professions_are_evenly_split_between_the_sexes(self):
        for line in (Age2UnitLineData.VILLAGER_MALE_LINE, Age2UnitLineData.VILLAGER_FEMALE_LINE):
            self.assertEqual(
                len([job for job in Age2VillagerJobData if job.line is line]), 12, line)
        self.assertEqual(len({job.game_id for job in Age2VillagerJobData}), 24)

    def test_both_sexes_of_a_job_share_one_item(self):
        by_job: dict[str, set] = {}
        for job in Age2VillagerJobData:
            by_job.setdefault(job.job_name, set()).add(job.item)
        self.assertTrue(all(len(items) == 1 for items in by_job.values()), by_job)
        self.assertEqual(len(by_job), 12)

    def test_restricted_units_join_only_when_their_option_admits_them(self):
        def kinds(include: int) -> set[str]:
            world = self.build(unitsanity=Unitsanity.option_all, include_unique_units=include)
            return {unit.unit_type for unit in world.pool.units.shuffled_units}

        self.assertFalse(kinds(IncludeUniqueUnits.option_none)
                         & {UnitType.unique_unit, UnitType.regional_unit})
        self.assertIn(UnitType.unique_unit, kinds(IncludeUniqueUnits.option_unique))
        self.assertNotIn(UnitType.regional_unit, kinds(IncludeUniqueUnits.option_unique))
        self.assertIn(UnitType.regional_unit, kinds(IncludeUniqueUnits.option_regional))
        self.assertNotIn(UnitType.unique_unit, kinds(IncludeUniqueUnits.option_regional))
        self.assertTrue({UnitType.unique_unit, UnitType.regional_unit}
                        <= kinds(IncludeUniqueUnits.option_both))

    def test_every_unit_is_either_trainable_or_handed_over(self):
        """A unit no civilization trains earns a check only when a scenario grants one - the
        Mangudai an Attila 1 mercenary muster spawns eighteen of."""
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertTrue(world.pool.units.shuffled_units)
        trainable = {unit for civ in world.pool.civs.included for unit in CIV_TO_UNITS[civ]}
        granted = {grant for scenario in world.pool.scenarios.included
                   for grant in scenario.startup_units + scenario.trigger_units}
        self.assertTrue(set(world.pool.units.shuffled_units) <= trainable | granted)
        self.assertIn(Age2UnitData.MANGUDAI, world.pool.units.shuffled_units)
        self.assertNotIn(Age2UnitData.MANGUDAI, trainable)

    def test_a_handed_over_unit_is_no_check_under_unit_line(self):
        world = self.build(unitsanity=Unitsanity.option_unit_line,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertNotIn(Age2UnitLineData.MANGUDAI_LINE.location_name,
                         self.own_locations(world))


class TestJobsNeedTheirResource(UnitPoolTestBase):
    """A gathering job needs its resource on a map, not just a civilisation that can build."""

    def test_the_oyster_gatherer_is_never_placed(self):
        """No Attila or Joan map holds an oyster, so the location could never be completed."""
        world = self.build(shuffle_villager=ShuffleVillager.option_include_professions)
        placed = self.own_locations(world)
        self.assertNotIn("Own Oyster Gatherer (Male)", placed)
        self.assertNotIn("Own Oyster Gatherer (Female)", placed)

    def test_a_job_whose_resource_exists_is_still_placed(self):
        world = self.build(shuffle_villager=ShuffleVillager.option_include_professions)
        placed = self.own_locations(world)
        self.assertIn("Own Fisherman (Male)", placed)
        self.assertIn("Own Gold Miner (Male)", placed)

    def test_every_named_job_resource_matches_a_real_job(self):
        names = {job.job_name for job in Age2VillagerJobData}
        self.assertEqual([name for name in JOB_TO_SCENARIOS if name not in names], [])


class TestUnitItems(UnitPoolTestBase):
    def test_each_mode_hands_out_its_own_kind_of_item(self):
        for mode, payload in ((UnitsanityItems.option_unit_line, UnitLine),
                              (UnitsanityItems.option_upgrades, UnitUpgrade),
                              (UnitsanityItems.option_buildings, UnitBuilding)):
            world = self.build(unitsanity=Unitsanity.option_all, unitsanity_items=mode)
            items = self.unit_items(world)
            self.assertTrue(items, mode)
            self.assertEqual({item.type_data for item in items}, {payload}, mode)

    def test_the_villager_is_a_line_item_in_every_mode(self):
        """And in buildings mode the Town Centre comes with it: villagers are trained there, so
        the building item is required for them exactly as it is for any other line."""
        villager_item = Age2UnitLineData.VILLAGER_MALE_LINE.item.item_name
        town_centre = BUILDING_TO_UNITS_ITEM[Age2BuildingData.TOWN_CENTER].item_name
        for mode in (UnitsanityItems.option_unit_line, UnitsanityItems.option_upgrades,
                     UnitsanityItems.option_buildings):
            for villager in (ShuffleVillager.option_yes,
                             ShuffleVillager.option_include_professions):
                world = self.build(shuffle_villager=villager, unitsanity_items=mode,
                                   unitsanity=Unitsanity.option_none)
                expected = ([town_centre, villager_item]
                            if mode == UnitsanityItems.option_buildings else [villager_item])
                self.assertEqual([item.item_name for item in self.unit_items(world)],
                                 expected, (mode, villager))

    def test_no_item_for_a_building_no_civilization_can_put_up(self):
        # The Donjon trains spearmen, but neither Huns nor Franks build one.
        world = self.build(unitsanity=Unitsanity.option_all,
                           unitsanity_items=UnitsanityItems.option_buildings,
                           include_unique_units=IncludeUniqueUnits.option_both)
        names = {item.item_name for item in self.unit_items(world)}
        self.assertIn("Barracks Units", names)
        self.assertNotIn("Donjon Units", names)
        self.assertNotIn("Krepost Units", names)

    def test_every_unit_item_is_paid_for_by_a_location(self):
        for options in (dict(unitsanity=Unitsanity.option_unit_line),
                        dict(unitsanity=Unitsanity.option_all),
                        dict(unitsanity=Unitsanity.option_all,
                             unitsanity_items=UnitsanityItems.option_upgrades),
                        dict(unitsanity=Unitsanity.option_all,
                             shuffle_villager=ShuffleVillager.option_include_professions)):
            world = self.build(**options)
            self.assertLessEqual(len(self.unit_items(world)),
                                 len(self.own_locations(world)), options)


class TestUnitRegions(UnitPoolTestBase):
    """A unit is a region per scenario, and each way of coming by one there is an entrance."""

    def ways_in(self, world: Age2World, unit) -> set[tuple]:
        """(kind, via) for every entrance into the unit's per-scenario regions."""
        return {(entrance.kind, entrance.via)
                for (_scenario, target), region in world.regions.scenarios.units.unit_regions.items()
                if target is unit
                for entrance in region.entrances}

    def test_an_own_unit_location_lives_in_its_global_unit_region(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        for unit in world.pool.units.shuffled_units:
            region = world.multiworld.get_region(unit.unit_name, 1)
            self.assertEqual([location.name for location in region.locations], [unit.location_name],
                             unit.name)
        barracks = world.multiworld.get_region(Age2BuildingData.BARRACKS.item.item_name, 1)
        self.assertFalse([location for location in barracks.locations
                          if location.name.startswith("Own ")])

    def test_an_own_line_location_lives_in_its_line_entered_by_its_tiers(self):
        world = self.build(unitsanity=Unitsanity.option_unit_line)
        militia = world.multiworld.get_region(Age2UnitLineData.MILITIA_LINE.line_name, 1)
        self.assertEqual([location.name for location in militia.locations],
                         [Age2UnitLineData.MILITIA_LINE.location_name])
        tiers = {entrance.parent_region.name for entrance in militia.entrances}
        self.assertEqual(tiers, {unit.unit_name for unit in Age2UnitLineData.MILITIA_LINE.units
                                 if world.pool.units.includes(unit)})

    def test_a_unit_is_reached_from_each_scenario_it_can_be_had_in(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        tarkan = world.multiworld.get_region(Age2UnitData.TARKAN.unit_name, 1)
        scenarios = {entrance.parent_region.scenario for entrance in tarkan.entrances}
        self.assertIn(Age2ScenarioData.AP_ATTILA_2, scenarios)
        self.assertEqual({entrance.name for entrance in tarkan.entrances},
                         {f"Tarkan in {scenario.scenario_name}" for scenario in scenarios})

    def test_every_unit_region_with_a_check_has_a_way_in(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both,
                           shuffle_villager=ShuffleVillager.option_include_professions)
        for unit, region in world.regions.units.unit_regions.items():
            with self.subTest(unit.name):
                self.assertTrue(region.entrances)

    def test_no_unit_is_trained_past_its_scenarios_age_cap(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        for (scenario, unit), region in world.regions.scenarios.units.unit_regions.items():
            for entrance in region.entrances:
                if entrance.kind == ScenarioUnitEntranceKind.trained:
                    self.assertLessEqual(unit.age, scenario.max_age, entrance.name)

    def test_a_single_way_unit_is_still_a_region(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        self.assertEqual(self.ways_in(world, Age2EscortUnitData.CART),
                         {(ScenarioUnitEntranceKind.at_the_start, Age2ScenarioData.AP_JOAN_6)})
        cart = world.regions.scenarios.units.unit_regions[Age2ScenarioData.AP_JOAN_6, Age2EscortUnitData.CART]
        self.assertEqual([entrance.name for entrance in cart.exits],
                         [f"Cart in {Age2ScenarioData.AP_JOAN_6.scenario_name}"])

    def test_a_handed_over_unit_needs_no_building_to_train_it(self):
        """Attila 2 opens with twelve Tarkans, so the Tarkan is had without a Stable."""
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertIn((ScenarioUnitEntranceKind.at_the_start, Age2ScenarioData.AP_ATTILA_2),
                      self.ways_in(world, Age2UnitData.TARKAN))
        self.assertIn((ScenarioUnitEntranceKind.at_the_start, Age2ScenarioData.AP_ATTILA_2),
                      self.ways_in(world, Age2UnitData.CAVALRY_ARCHER))

    def test_a_handed_over_unit_gets_no_training_entrance(self):
        """No Hun trains a Mangudai, however many a mercenary muster spawns."""
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        kinds = {kind for kind, _via in self.ways_in(world, Age2UnitData.MANGUDAI)}
        self.assertNotIn(ScenarioUnitEntranceKind.trained, kinds)
        self.assertIn(ScenarioUnitEntranceKind.trained,
                      {kind for kind, _via in self.ways_in(world, Age2UnitData.TARKAN)})

    def test_a_trained_unit_comes_out_of_its_buildings_region(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        region = world.multiworld.get_region("The Scourge of God: Tarkan", 1)
        trained = {(entrance.name, entrance.parent_region.name) for entrance in region.entrances
                   if entrance.kind == ScenarioUnitEntranceKind.trained}
        self.assertEqual(trained, {("The Scourge of God: Tarkan trained at Castle",
                                    "The Scourge of God: Castle")})

    def test_villager_locations_live_in_the_villager_regions(self):
        """The female villager lists no producing building, so she is trained where the male is -
        otherwise she would have no way in."""
        world = self.build(shuffle_villager=ShuffleVillager.option_include_professions)
        self.assertEqual(Age2UnitData.VILLAGER_FEMALE.buildings, [])
        for villager in (Age2UnitData.VILLAGER_MALE, Age2UnitData.VILLAGER_FEMALE):
            region = world.multiworld.get_region(villager.unit_name, 1)
            self.assertEqual([location.name for location in region.locations], [villager.location_name])
            self.assertIn(ScenarioUnitEntranceKind.trained, {kind for kind, _via in self.ways_in(world, villager)})
        # the Herder needs a Pasture neither civ builds; the Oyster Gatherer needs an oyster
        # and no map has one
        jobs = [job.location_name for job in world.pool.units.jobs]
        self.assertLessEqual(set(jobs), {location.name for location in world.regions.origin.locations})
        self.assertEqual(len(jobs), 20)
        for job in Age2VillagerJobData:
            if job.job_name in ("Herder", "Oyster Gatherer"):
                continue
            self.assertIn(job.location_name, jobs, job.name)


class TestFieldingReadsNoUnitRegion(UnitPoolTestBase):

    def test_no_fielding_or_counter_rule_reaches_a_unit_region(self):
        world = self.build_with_rules(unitsanity=Unitsanity.option_all,
                                      include_unique_units=IncludeUniqueUnits.option_both)
        unit_regions = {region.name for region in world.regions.units.unit_regions.values()}
        unit_regions |= {region.name for region in world.regions.scenarios.units.unit_regions.values()}
        for scenario in world.rules.logic.scenarios:
            for line in Age2UnitLineData:
                for age in Age2AgeData:
                    for rule in (scenario.units.can_field(line, age), scenario.units.can_counter(line, age)):
                        with self.subTest(scenario=scenario.scenario.scenario_name, line=line.name, age=age.name):
                            self.assertFalse(unit_regions & set(rule.resolve(world).region_dependencies()))


class TestEscorts(UnitPoolTestBase):
    """Joan 6's cart is class 59 - the King class, which holds escort objectives beside named
    kings and heroes. Nothing trains one, but a scenario hands it to you."""

    def test_the_cart_is_a_check_a_scenario_alone_supplies(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        self.assertIn(Age2EscortUnitData.CART.location_name, self.own_locations(world))
        ways_in = {(entrance.kind, entrance.via)
                   for (_scenario, unit), region in world.regions.scenarios.units.unit_regions.items()
                   if unit is Age2EscortUnitData.CART
                   for entrance in region.entrances}
        self.assertEqual(ways_in, {(ScenarioUnitEntranceKind.at_the_start, Age2ScenarioData.AP_JOAN_6)})

    def test_an_escort_is_a_check_under_all_only(self):
        self.assertFalse(self.build(unitsanity=Unitsanity.option_unit_line).pool.units.escorts)
        self.assertEqual(self.build(unitsanity=Unitsanity.option_all).pool.units.escorts,
                         list(Age2EscortUnitData))

    def test_an_escort_is_not_a_unit_and_never_an_item(self):
        """Its own enum, so no Age2UnitData invariant has to carve an exception for it - no
        line, no upgrade token, no producing building, and nothing unlocks one. Asserted
        structurally rather than by name: UPGRADE_HORSE and UPGRADE_CART carry the item names
        "Horse" and "Cart", which are also the escort names, so a pooled-name scan reports the
        upgrade token and not the escort."""
        self.assertNotIn("CART", Age2UnitData.__members__)
        self.assertNotIn("HORSE", Age2UnitData.__members__)
        escorts = set(Age2EscortUnitData)
        for item in Age2ItemData:
            for attribute in ("escort", "unit", "line", "hero", "job"):
                self.assertNotIn(getattr(item, attribute, None), escorts, item.name)

    def test_an_untrainable_line_gets_no_unlock_item(self):
        """The Mangudai has an item, since the Mongols train one, but no seed of these two
        civilizations should pool it - there is no building here to unlock it at."""
        world = self.build(unitsanity=Unitsanity.option_all,
                           unitsanity_items=UnitsanityItems.option_unit_line,
                           include_unique_units=IncludeUniqueUnits.option_both)
        names = {item.item_name for item in self.unit_items(world)}
        self.assertNotIn("Mangudai Line", names)
        self.assertIn("Tarkan Line", names)


class TestHeroes(UnitPoolTestBase):
    def test_heroes_are_checks_under_all_only(self):
        self.assertFalse(self.build(unitsanity=Unitsanity.option_unit_line).pool.units.heroes)
        self.assertFalse(self.build(shuffle_villager=ShuffleVillager.option_yes)
                         .pool.units.heroes)

    def assert_every_granted_hero_is_a_check(self, *campaigns: str) -> None:
        """Under unitsanity all, the heroes are exactly those some included scenario hands over -
        at the start or by a trigger. It once counted every hero in the game, so a campaign that
        was not in the seed still owed its heroes."""
        world = self.build(unitsanity=Unitsanity.option_all, enabled_campaigns=set(campaigns),
                           starting_campaigns={campaigns[0]})
        granted = {grant for scenario in world.pool.scenarios.included
                   for grant in scenario.startup_units + scenario.trigger_units
                   if isinstance(grant, Age2HeroData)}
        self.assertTrue(granted, f"{campaigns} hands over no hero")
        self.assertEqual(granted, set(world.pool.units.heroes))

    def test_attila_alone_has_its_own_heroes(self):
        self.assert_every_granted_hero_is_a_check("Attila the Hun")

    def test_joan_alone_has_her_own_heroes(self):
        self.assert_every_granted_hero_is_a_check("Joan of Arc")

    def test_genghis_alone_has_his_own_heroes(self):
        self.assert_every_granted_hero_is_a_check("Genghis Khan")

    def test_every_campaign_together_has_every_hero(self):
        self.assert_every_granted_hero_is_a_check("Attila the Hun", "Joan of Arc", "Genghis Khan")
        self.assertEqual(set(Age2HeroData), set(self.world.pool.units.heroes))

    def test_a_hero_has_one_region_entered_from_each_granting_scenario(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        for hero in world.pool.units.heroes:
            region = world.multiworld.get_region(hero.unit_name, 1)
            self.assertEqual([location.name for location in region.locations],
                             [hero.location_name])
            granting = {scenario for scenario in world.pool.scenarios.included
                        if hero in scenario.startup_units + scenario.trigger_units}
            ways_in = {entrance.parent_region.scenario for entrance in
                       world.multiworld.get_region(hero.unit_name, 1).entrances}
            self.assertEqual(ways_in, granting, hero.name)

    def test_attila_arrives_by_trigger_in_one_scenario_and_on_the_map_in_another(self):
        world = self.build(unitsanity=Unitsanity.option_all)
        kinds = {(entrance.kind, entrance.via)
                 for (_scenario, unit), region in world.regions.scenarios.units.unit_regions.items()
                 if unit is Age2HeroData.ATTILA_THE_HUN
                 for entrance in region.entrances}
        self.assertIn((ScenarioUnitEntranceKind.granted, Age2ScenarioData.AP_ATTILA_1), kinds)
        self.assertIn((ScenarioUnitEntranceKind.at_the_start, Age2ScenarioData.AP_ATTILA_6), kinds)

    def test_no_hero_is_an_item(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        names = {item.name for item in world.multiworld.itempool}
        for hero in Age2HeroData:
            self.assertNotIn(hero.unit_name, names, hero.name)

    def test_every_hero_location_is_reachable(self):
        """Bleda and Constable Richemont arrive only through a grant with no mercenary item
        behind it, so an unauthored grant has to be open rather than shut."""
        world = self.build_with_rules(unitsanity=Unitsanity.option_all)
        state = world.multiworld.get_all_state(False)
        for hero in world.pool.units.heroes:
            self.assertTrue(state.can_reach_location(hero.location_name, 1), hero.name)
class TestWhatMayBePlaced(UnitPoolTestBase):
    def test_a_unit_no_civilisation_can_field_is_never_placed(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertFalse(world.pool.units.includes(Age2UnitData.LONGBOWMAN))
        self.assertNotIn("Own Longbowman", self.own_locations(world))

    def test_a_granted_unit_no_civilisation_can_train_is_placed(self):
        world = self.build(unitsanity=Unitsanity.option_all,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertTrue(world.pool.units.includes(Age2UnitData.MANGUDAI))
        self.assertIn("Own Mangudai", self.own_locations(world))

    def test_only_all_admits_a_unit_no_civilisation_can_train(self):
        world = self.build(unitsanity=Unitsanity.option_unit_line,
                           include_unique_units=IncludeUniqueUnits.option_both)
        self.assertFalse(world.pool.units.includes(Age2UnitData.MANGUDAI))
