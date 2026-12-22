"""Local Start — place the items needed for a playable opening in the player's own world.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import logging
from collections import Counter

from BaseClasses import CollectionState, Item, Location
from Fill import FillError, fill_restrictive, sweep_from_pool
from rule_builder.rules import And, Has, Or, Rule, True_

from ..Options import LocalStart
from ..items.Items import NAME_TO_ITEM, Age2ItemData, Campaign, ProgressiveScenario
from ..locations.Buildings import Age2BuildingData
from ..locations.Locations import VICTORY_SCENARIO_LOCATIONS
from ..locations.Scenarios import Age2ScenarioData

if TYPE_CHECKING:
    from .. import Age2World

Target = Location | Rule.Resolved

def choose_start_scenario(world: 'Age2World') -> Age2ScenarioData:
    campaign = world.random.choice(
        sorted(world.pool.campaigns.starting, key=lambda c: c.campaign_name))
    return world.pool.scenarios.first_scenario(campaign)

def resolve(world: 'Age2World', rule: Rule) -> Rule.Resolved:
    resolved = rule.resolve(world)
    world.register_rule_dependencies(resolved)
    return resolved

def satisfied(target: Target, state: CollectionState) -> bool:
    return target.can_reach(state) if isinstance(target, Location) else target(state)

def items_behind(world: 'Age2World', target: Target, beyond: frozenset[str] = frozenset()) -> set[str]:
    multiworld, player = world.multiworld, world.player
    events: dict[str, list[Location]] = {}
    for location in multiworld.get_locations(player):
        if location.address is None and location.item is not None:
            events.setdefault(location.item.name, []).append(location)
    items: set[str] = set()
    regions: list[str] = []
    seen_regions: set[str] = set()
    seen_events: set[str] = set()

    def read(rule: object) -> None:
        if not isinstance(rule, Rule.Resolved):
            return
        for name in rule.item_dependencies():
            if name not in events:
                items.add(name)
                continue
            if name in seen_events:
                continue
            seen_events.add(name)
            for location in events[name]:
                if location.parent_region.name in beyond:
                    continue
                read(location.access_rule)
                regions.append(location.parent_region.name)
        regions.extend(rule.region_dependencies())

    if isinstance(target, Location):
        read(target.access_rule)
        regions.append(target.parent_region.name)
    else:
        read(target)
    while regions:
        name = regions.pop()
        if name in seen_regions or name in beyond:
            continue
        seen_regions.add(name)
        for entrance in multiworld.get_region(name, player).entrances:
            read(entrance.access_rule)
            regions.append(entrance.parent_region.name)
    return items

def state_with(world: 'Age2World', base_state: CollectionState, item_names: list[str]) -> CollectionState:
    player = world.player
    state = CollectionState.__new__(CollectionState)
    state.multiworld = base_state.multiworld
    state.prog_items = {player: base_state.prog_items[player].copy()}
    state.reachable_regions = {player: base_state.reachable_regions[player].copy()}
    state.blocked_connections = {player: base_state.blocked_connections[player].copy()}
    state.advancements = base_state.advancements.copy()
    state.path = base_state.path.copy()
    state.locations_checked = base_state.locations_checked.copy()
    state.stale = {player: True}
    state.allow_partial_entrances = base_state.allow_partial_entrances
    for function in CollectionState.additional_init_functions:
        function(state, state.multiworld)
    for function in CollectionState.additional_copy_functions:
        state = function(base_state, state)
    for name in item_names:
        state.collect(world.create_item(name), True)
    state.sweep_for_advancements(locations=world.multiworld.get_locations(player))
    return state

def solve(
    world: 'Age2World',
    target: Target,
    base_state: CollectionState,
    candidates: list[str],
) -> list[str] | None:
    """A small set of item names that satisfies `target` on top of `base_state`."""
    if satisfied(target, base_state):
        return []

    chosen = list(candidates)
    world.random.shuffle(chosen)

    depends_on = items_behind(world, target)
    narrowed = [name for name in chosen if name in depends_on]

    if len(narrowed) < len(chosen) and satisfied(target, state_with(world, base_state, narrowed)):
        chosen = narrowed
    elif not satisfied(target, state_with(world, base_state, chosen)):
        return None

    for name in list(chosen):
        trial = list(chosen)
        trial.remove(name)
        if satisfied(target, state_with(world, base_state, trial)):
            chosen = trial
    return chosen

def own_itempool_names(world: 'Age2World') -> list[str]:
    return [item.name for item in world.multiworld.itempool if item.player == world.player]

def base_candidate_names(world: 'Age2World') -> list[str]:
    return [name for name in own_itempool_names(world)
            if not isinstance(NAME_TO_ITEM[name].type, (ProgressiveScenario, Campaign))]

def win_items(world: 'Age2World', scenario: Age2ScenarioData) -> list[str] | None:
    """Items that make `scenario` beatable from turn one."""
    victory = world.get_location(VICTORY_SCENARIO_LOCATIONS[scenario.scenario_name].global_name())
    return solve(world, victory, world.multiworld.state, own_itempool_names(world))

def conjuncts(rule: Rule) -> list[Rule]:
    """Flatten a conjunction into the parts that must each hold on their own."""
    if isinstance(rule, And) and not rule.options:
        return [part for child in rule.children for part in conjuncts(child)]
    return [rule]

def scenario_logic(world: 'Age2World', scenario: Age2ScenarioData):
    try:
        return world.rules.logic.for_scenario(scenario)
    except KeyError:
        raise KeyError(f"{scenario.scenario_name} is not in this playthrough") from None

def scenario_base_rule(world: 'Age2World', scenario: Age2ScenarioData) -> Rule:
    # The composed question, not the standing Town Center alone: reading that directly forced
    # Bleda's Camp rather than letting "or build one" count.
    has_base = scenario_logic(world, scenario).has_base()
    every_item = state_with(world, world.multiworld.state, own_itempool_names(world))
    return has_base if resolve(world, has_base)(every_item) else True_()

def base_target(world: 'Age2World', scenario: Age2ScenarioData) -> Rule:
    """The item half of a base: a town centre and the seed items that pay for it and its first
    villagers, asked whether or not one already stands.

    Not the scenario's own has_base, which also wants builders and the ground. For Joan 1 that
    is False_ outright and would fold the town centre items away with it - and Joan 1 is exactly
    what this is asked about, since local start is what makes the first scenario playable.

    The House is the Houses route's item, not the base's, and is asked of **this scenario's
    civilisation**: the Huns build none, so handing an Attila player a House would be handing over
    something they can never place.
    """
    logic = world.rules.logic
    target = (logic.buildings.can_build_tc()
              & Has(Age2ItemData.TOWN_CENTER_WOOD.item_name)
              & Has(Age2ItemData.TOWN_CENTER_STONE.item_name)
              & Has(Age2ItemData.STARTING_VILLAGER_FOOD.item_name))
    if scenario_logic(world, scenario).civilization.can_build(Age2BuildingData.HOUSE):
        target = target & Or(*[
            other.is_unlocked() & other.buildings.can_build_unpaid(Age2BuildingData.HOUSE)
            for other in logic.scenarios
        ])
    return target & scenario_base_rule(world, scenario)

def base_items(
    world: 'Age2World',
    scenario: Age2ScenarioData,
    granted: list[str] | None = None,
) -> list[str]:
    target = base_target(world, scenario)

    base_state = state_with(world, world.multiworld.state, granted) if granted else world.multiworld.state
    candidates = base_candidate_names(world)
    needed: Counter[str] = Counter()
    reachable: list[Rule] = []
    for conjunct in conjuncts(target):
        resolved = resolve(world, conjunct)
        if resolved.always_true:
            continue
        solved = solve(world, resolved, base_state, candidates)
        if solved is None:
            continue
        reachable.append(conjunct)
        for name, count in Counter(solved).items():
            needed[name] = max(needed[name], count)

    if not reachable:
        return []

    combined = reachable[0]
    for conjunct in reachable[1:]:
        combined = combined & conjunct
    trimmed = solve(world, resolve(world, combined), base_state, sorted(needed.elements()))
    return sorted(trimmed if trimmed is not None else needed.elements())

def take_from_itempool(world: 'Age2World', names: list[str]) -> list[Item]:
    wanted = Counter(names)
    taken: list[Item] = []
    for item in list(world.multiworld.itempool):
        if item.player == world.player and wanted[item.name] > 0:
            wanted[item.name] -= 1
            world.multiworld.itempool.remove(item)
            taken.append(item)
    if +wanted:
        logging.warning("Local Start: %s not in the itempool, skipping: %s",
                        world.player_name, dict(+wanted))
    return taken

def place_locally(world: 'Age2World', items: list[Item], base_state: CollectionState,
                  locations: list[Location], name: str) -> None:
    if not items:
        return
    attempted = list(items)
    try:
        fill_restrictive(world.multiworld, base_state, locations, items,
                         single_player_placement=True, lock=True, allow_partial=False, name=name)
    except FillError:
        returned = [item for item in attempted if item.location is None]
        world.multiworld.itempool.extend(returned)
        logging.warning("Local Start: %s could not place %s, returning them to the pool: %s",
                        world.player_name, name, sorted(item.name for item in returned))

def local_start_sets(world: 'Age2World') -> tuple[list[str], list[str]]:
    """(win set, base set) for the chosen option value. Either may be empty."""
    scenario = choose_start_scenario(world)
    option = world.options.local_start
    win_set: list[str] = []
    if option in (LocalStart.option_guarantee_win_first_scenario, LocalStart.option_both):
        win_set = win_items(world, scenario)
        if win_set is None:
            logging.warning("Local Start: %s cannot be made beatable locally for %s for this world.",
                            scenario.scenario_name, world.player_name)
            win_set = []

    base_set = base_items(world, scenario, win_set) \
        if option in (LocalStart.option_base, LocalStart.option_both) else []
    return win_set, base_set

def apply(world: 'Age2World') -> None:
    """Entry point from Age2World.pre_fill."""
    if world.options.local_start == LocalStart.option_no:
        return

    win_set, base_set = local_start_sets(world)
    if not win_set and not base_set:
        return

    # base_items already solves on top of the win set, so what it returns is only what the win set
    # does not cover. Taking the win set away again would drop a second copy the base needs.
    base_only = base_set
    logging.info("Local Start: %s placing win=%s base=%s",
                 world.player_name, sorted(win_set), sorted(base_only))

    place_locally(world, take_from_itempool(world, win_set), world.multiworld.state,
                  world.multiworld.get_unfilled_locations(world.player),
                  "Age2 Local Start (win)")
    place_locally(world, take_from_itempool(world, base_only),
                  sweep_from_pool(world.multiworld.state, world.multiworld.itempool),
                  [location for location in world.multiworld.get_unfilled_locations(world.player)
                   if not location.can_reach(world.multiworld.state)],
                  "Age2 Local Start (base)")
