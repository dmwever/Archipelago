import contextlib
import unittest
import logging
import sys
from typing import Callable, Iterator
from unittest import mock

from BaseClasses import CollectionState, Entrance
from NetUtils import JSONMessagePart
from rule_builder.rules import False_, Or, Rule, True_

from test.bases import WorldTestBase
from test.general import setup_solo_multiworld

from .. import Age2World, AGE2_DE
from ..explain.Layout import SAYS
from ..generation import LocalStart
from ..items.Items import Resource
from ..logic.custom_logic.EconomyRoute import Strength, Yield
from ..logic.scenarios.ScenarioResourceLogic import ScenarioResourceLogic
from ..regions.scenarios.ScenarioAgeRegions import ScenarioAgeEntrance, ScenarioAgeEntranceKind
from ..regions.scenarios.ScenarioBuildingRegions import ScenarioBuildingEntrance
from ..regions.scenarios.ScenarioResourceRegions import ScenarioResourceEntrance, ScenarioResourceRegion


@contextlib.contextmanager
def answering_yields(answer: Callable[[Yield, Strength], Rule | None]) -> Iterator[None]:
    yields = ScenarioResourceLogic.yields

    def answered(economy: ScenarioResourceLogic, made: Yield, strength: Strength) -> Rule:
        rule = answer(made, strength)
        return yields(economy, made, strength) if rule is None else rule

    with mock.patch.object(ScenarioResourceLogic, "yields", answered):
        yield


def answering_resources(easy: tuple[Resource, ...] = (), some: tuple[Resource, ...] = (),
                        rule: Callable[[], Rule] = True_) -> contextlib.AbstractContextManager[None]:
    def answer(made: Yield, strength: Strength) -> Rule | None:
        chosen = easy if strength is Strength.AT_SCALE else some
        return rule() if made in chosen else None
    return answering_yields(answer)


def route_entrances(world: Age2World, scenario) -> list[ScenarioResourceEntrance]:
    by_route = world.rules.scenario_resource_rules.route_entrances
    return [
        entrance
        for (owner, _), entrances in by_route.items()
        if owner is scenario
        for entrance in entrances
    ]


def set_scenario_entrance_rules_again(world: Age2World, scenario) -> None:
    rules = world.rules
    for entrance in world.multiworld.get_entrances(world.player):
        if isinstance(entrance, ScenarioBuildingEntrance) and entrance.scenario is scenario:
            rule = rules.scenario_building_rules.rule_for(entrance)
        elif isinstance(entrance, ScenarioAgeEntrance) and entrance.scenario is scenario:
            rule = rules.scenario_age_rules.rule_for(entrance)
        else:
            continue
        if rule is not None:
            world.set_rule(entrance, rule)
    rules.scenario_resource_rules.set_scenario_rules(scenario)


def resource_regions(world: Age2World, easy: tuple[Resource, ...],
                     some: tuple[Resource, ...]) -> list[ScenarioResourceRegion]:
    return [region for region in world.multiworld.get_regions(world.player)
            if isinstance(region, ScenarioResourceRegion)
            and region.made in (easy if region.strength is Strength.AT_SCALE else some)]


def starve(world: Age2World, easy: tuple[Resource, ...] = (), some: tuple[Resource, ...] = ()) -> None:
    for region in resource_regions(world, easy, some):
        for entrance in region.entrances:
            world.set_rule(entrance, False_())
    world.regions._entrance_rules.clear()


def feed(world: Age2World, easy: tuple[Resource, ...] = (), some: tuple[Resource, ...] = ()) -> None:
    regions = world.regions
    for region in resource_regions(world, easy, some):
        source = regions.scenarios.scenario_regions[region.scenario]
        regions.add_entrance(Entrance(world.player, f"{region.name} fed", source), region)
    regions._entrance_rules.clear()


def shut_advances(world: Age2World, scenario) -> None:
    for entrance in world.multiworld.get_entrances(world.player):
        if (isinstance(entrance, ScenarioAgeEntrance) and entrance.scenario is scenario
                and entrance.kind == ScenarioAgeEntranceKind.advance):
            world.set_rule(entrance, False_())
    world.regions._entrance_rules.clear()


def running_routes(world: Age2World, scenario, state: CollectionState) -> set[str]:
    return {entrance.route.name for entrance in route_entrances(world, scenario) if entrance.can_reach(state)}


def own_easy_source(scenario_logic, resource: Resource) -> Rule:
    resources = scenario_logic.logic.world.rules.scenario_resource_rules
    running = [
        resources.running(scenario_logic.scenario, route)
        for route in scenario_logic.routes.scenario_specific_routes()
            if route.is_yielding_resource_at_strength(resource, Strength.AT_SCALE)
    ]
    if not running:
        return False_()
    return Or(*running)


def building_entrances(world: Age2World, kind: str) -> dict[tuple, ScenarioBuildingEntrance]:
    return {
        (entrance.scenario, entrance.building): entrance
        for entrance in world.multiworld.get_entrances(world.player)
            if isinstance(entrance, ScenarioBuildingEntrance) and entrance.kind == kind
    }

class Age2TestBase(WorldTestBase):
    game = AGE2_DE
    world: Age2World

    def setUp(self) -> None:
        self._root_log_level = logging.root.level
        logging.root.setLevel(logging.WARNING)
        super().setUp()

    def tearDown(self) -> None:
        kivy_logger = sys.modules.get("kivy.logger")
        if kivy_logger is not None:
            kivy_logger.LoggerHistory.clear_history()
        super().tearDown()
        logging.root.setLevel(getattr(self, "_root_log_level", logging.WARNING))


class Age2RuleTestBase(unittest.TestCase):
    """For tests that assert on access rules rather than on the pool.

    Two things here are load bearing. Rules only exist after set_rules, so all
    four steps have to run -- pool tests get away with create_regions alone.
    And a state has to sweep, or every scenario past the first reports itself
    locked and the assertions pass without testing anything.
    """

    campaigns = ["Attila the Hun", "Joan of Arc"]
    starting_campaigns = ["Attila the Hun"]
    seed: int | None = None

    def build(self, **options) -> Age2World:
        # No steps here: generate_early is what reads enabled_campaigns, so running it before these
        # writes would pin the world to the default campaign and ignore every option below.
        world = setup_solo_multiworld(Age2World, (), self.seed).worlds[1]
        world.options.enabled_campaigns.value = set(self.campaigns)
        world.options.starting_campaigns.value = set(self.starting_campaigns)
        for name, value in options.items():
            getattr(world.options, name).value = value
        for step in ("generate_early", "create_regions", "create_items", "set_rules"):
            getattr(world, step)()
        self.world = world
        self.multiworld = world.multiworld
        return world

    def checked_text(self, parts: list[JSONMessagePart] | None) -> str | None:
        if parts is None:
            return None
        answer = "".join(part["text"] for part in parts)
        for line in answer.splitlines():
            self.assertNotEqual("True", line.strip().split(SAYS)[0], answer)
        return answer

    def plain(self, typed: str, state: CollectionState) -> str | None:
        return self.checked_text(self.world.explain_rule(typed, state))

    def more(self, number: int, state: CollectionState) -> str | None:
        return self.checked_text(self.world.explain_more(str(number), state))

    @staticmethod
    def marker(line: str) -> int:
        return int(line.split("[/explain_more ")[1].rstrip("]"))

    def state_without(self, *item_names: str) -> CollectionState:
        state = CollectionState(self.multiworld)
        for item in self.multiworld.itempool:
            if item.name not in item_names:
                state.collect(item, prevent_sweep=True)
        state.sweep_for_advancements()
        return state

    def with_every_scenario_open(self, state: CollectionState) -> CollectionState:
        for location in self.multiworld.get_filled_locations(self.world.player):
            if location.name.startswith("Complete "):
                state.collect(location.item, prevent_sweep=True)
        state.sweep_for_advancements()
        return state

    def state_with(self, *item_names: str) -> CollectionState:
        """The opposite of state_without: the precollected items and nothing but the ones named.
        A name repeated collects that many copies, for progressive items. It does not sweep -
        this is for asking what one short state reaches, not what a playthrough does.

        A scenario unlock is an event item sitting on the previous chapter's victory rather than
        anything in the pool, so the events count as available too."""
        state = CollectionState(self.multiworld)
        wanted = list(item_names)
        events = [location.item for location
                  in self.multiworld.get_filled_locations(self.world.player)]
        for item in list(self.multiworld.itempool) + events:
            if item.name in wanted:
                wanted.remove(item.name)
                state.collect(item, prevent_sweep=True)
        if wanted:
            raise AssertionError(f"no such item to collect: {wanted}")
        return state

    def can_reach(self, location_name: str, state: CollectionState = None) -> bool:
        if state is None:
            state = self.state_without()
        return state.can_reach_location(location_name, self.world.player)

    def can_reach_region(self, region_name: str, state: CollectionState = None) -> bool:
        if state is None:
            state = self.state_without()
        return state.can_reach_region(region_name, self.world.player)

    def location_names(self) -> set[str]:
        return {location.name for location in self.multiworld.get_locations(self.world.player)}

    def access_rule(self, location_name: str):
        """A location's resolved rule, to ask on its own. `can_reach` answers for the whole
        route to it, which hides what the location itself asks."""
        return self.multiworld.get_location(location_name, self.world.player).access_rule

    def item_requirements(self, location_name: str) -> set[str]:
        """The item names a location asks for, up to its scenario's region.

        Introspection alone is not enough to trust: Has() never validates a name,
        so a typo yields a rule nothing can satisfy and an empty-looking set. The
        tests that matter pair this with a real reachability check.
        """
        location = self.multiworld.get_location(location_name, self.world.player)
        return LocalStart.items_behind(self.world, location, self.scenario_region_names())

    def rule_items(self, rule: Rule) -> set[str]:
        return LocalStart.items_behind(self.world, rule.resolve(self.world), self.scenario_region_names())

    def scenario_region_names(self) -> frozenset[str]:
        return frozenset(region.name for region in self.world.regions.scenarios.scenario_regions.values())
