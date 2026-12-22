import random

from BaseClasses import CollectionState

from ..Options import IncludeUniqueUnits, Techsanity, Unitsanity
from ..items.Items import Resource
from ..regions.scenarios.ScenarioBuildingRegions import ScenarioBuildingRegion
from ..regions.scenarios.ScenarioBuildingRegions import ScenarioBuildingEntranceKind
from .bases import Age2RuleTestBase
from . import bases

EVERYTHING = dict(techsanity=Techsanity.option_all, unitsanity=Unitsanity.option_all,
                  include_unique_units=IncludeUniqueUnits.option_both, shuffle_ages=True)


class RuleGraphTestBase(Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
    seed = 907521578

    def location_rules(self):
        return [location.access_rule for location in self.multiworld.get_locations(self.world.player)
                if hasattr(location.access_rule, "item_dependencies")]

    def answers(self, state: CollectionState) -> dict[str, bool]:
        return {location.name: location.can_reach(state)
                for location in self.multiworld.get_locations(self.world.player)}

    def fresh_state(self, items) -> CollectionState:
        state = CollectionState(self.multiworld)
        for item in items:
            state.collect(item, prevent_sweep=True)
        return state

    def item_sets(self, count: int) -> list[list]:
        pool = list(self.multiworld.itempool)
        picker = random.Random(self.seed)
        return [picker.sample(pool, picker.randint(0, len(pool))) for _ in range(count)]


class TestAnItemListsOnlyTheRulesThatCountIt(RuleGraphTestBase):

    def test_no_item_lists_the_rules_above_its_leaves(self):
        world = self.build(**EVERYTHING)
        self.assertEqual({}, dict(world.rule_item_dependencies))
        graph = world.rule_graph
        self.assertTrue(graph.leaves)
        for item_name, leaves in graph.leaves.items():
            for leaf in leaves:
                self.assertEqual([], list(graph.asked_by(leaf)), item_name)

    def test_a_rule_knows_the_rules_that_ask_it_directly_and_no_others(self):
        world = self.build(**EVERYTHING)
        graph = world.rule_graph
        checked = 0
        for rule in self.location_rules():
            for child in graph.asked_by(rule):
                self.assertIn(id(rule), graph.askers[id(child)], str(rule))
                for grandchild in graph.asked_by(child):
                    if grandchild in list(graph.asked_by(rule)):
                        continue
                    self.assertNotIn(id(rule), graph.askers[id(grandchild)], str(rule))
                    checked += 1
        self.assertTrue(checked)


class TestCachedAnswersFollowTheItems(RuleGraphTestBase):

    def test_a_state_asked_between_collects_answers_as_a_fresh_one(self):
        self.build(**EVERYTHING)
        for items in self.item_sets(6):
            stepped = CollectionState(self.multiworld)
            third = len(items) // 3
            for start, end in ((0, third), (third, 2 * third), (2 * third, len(items))):
                for item in items[start:end]:
                    stepped.collect(item, prevent_sweep=True)
                self.answers(stepped)
            self.assertEqual(self.answers(self.fresh_state(items)), self.answers(stepped))

    def test_a_state_that_lost_items_answers_as_one_that_never_held_them(self):
        self.build(**EVERYTHING)
        picker = random.Random(self.seed)
        for items in self.item_sets(6):
            held = {id(item) for item in items}
            extra = [item for item in self.multiworld.itempool if id(item) not in held]
            extra = picker.sample(extra, min(10, len(extra)))
            shrunk = self.fresh_state(items + extra)
            self.answers(shrunk)
            for item in extra:
                shrunk.remove(item)
            self.assertEqual(self.answers(self.fresh_state(items)), self.answers(shrunk))


class TestRegionReachClearsAnswers(RuleGraphTestBase):
    starting_campaigns = RuleGraphTestBase.campaigns

    def test_a_rule_asking_a_building_region_is_cleared_when_that_region_is_reached(self):
        world = self.build(**EVERYTHING)
        building_regions = {ScenarioBuildingRegion.region_name(scenario, building)
                            for scenario, building in bases.building_entrances(world, ScenarioBuildingEntranceKind.standing)}
        self.assertTrue(building_regions & set(world.rule_region_dependencies))

    def test_a_rule_asked_after_the_region_sweep_answers_as_on_a_fresh_cache(self):
        world = self.build(**EVERYTHING)
        rules = [rule for rule in self.location_rules()]
        rules += [entrance.access_rule for entrance in self.multiworld.get_entrances(world.player)
                  if hasattr(entrance.access_rule, "item_dependencies")]
        rules += [scenario.economy.has_easy_source(resource).resolve(world)
                  for scenario in world.rules.logic.scenarios for resource in Resource]
        events = [location.item for location in self.multiworld.get_filled_locations(world.player)]
        picker = random.Random(self.seed)
        for items in self.item_sets(30):
            state = self.fresh_state(items + picker.sample(events, picker.randint(0, len(events))))
            state.update_reachable_regions(world.player)
            swept = [rule(state) for rule in rules]
            state.rule_builder_cache[world.player].clear()
            self.assertEqual([rule(state) for rule in rules], swept)
