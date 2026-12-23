"""Write every economy route out in a readable form, so a broken one is visible at a glance.

    python -m worlds.age2de.tools.route_catalog        # from the repository root

`test_route_catalog.py` renders the same thing and fails when it has drifted from the committed
`test/route_catalog.md`, so a route added, renamed, repriced or multiplied arrives as a diff a
human can read rather than as a number nobody checks.

Two faults the catalog makes obvious:

- a route **possible nowhere** is dead: no scenario can ever run it;
- a route whose **needs no route yields** can never run even where it is possible, because an
  economy seed is met only by another route already yielding.
"""
from __future__ import annotations

import collections
import itertools
import pathlib

CATALOG = pathlib.Path(__file__).resolve().parents[1] / "test" / "route_catalog.md"
CAMPAIGNS = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]
SEED = 19
OPTION_GRID = {
    "market_trade": (0, 1),
    "partner_trade": (0, 1, 2),
    "existing_techs": (0, 3),
}


def build_worlds() -> list:
    """One seed, every campaign, one world per combination of `OPTION_GRID` - the catalog is
    about the rules, not a roll."""
    return [
        build_world(dict(zip(OPTION_GRID, values)))
        for values in itertools.product(*OPTION_GRID.values())
    ]


def build_world(options: dict[str, int]):
    from test.general import setup_solo_multiworld

    from worlds.age2de import Age2World

    world = setup_solo_multiworld(Age2World, (), seed=SEED).worlds[1]
    world.options.enabled_campaigns.value = set(CAMPAIGNS)
    world.options.starting_campaigns.value = set(CAMPAIGNS)
    for name, value in options.items():
        getattr(world.options, name).value = value
    for step in ("generate_early", "create_regions", "create_items", "set_rules"):
        getattr(world, step)()
    return world


def _strengths(amounts) -> str:
    return ", ".join(f"{resource.name.lower()} {strength.name.lower().replace('_', ' ')}"
                     for resource, strength in sorted(amounts.items(),
                                                      key=lambda pair: pair[0].value)) or "-"


def _signature(routes) -> tuple:
    return tuple((route.name, _strengths(route.yields), _strengths(route.needs)) for route in routes)


def _routes(world, scenario) -> list:
    from worlds.age2de.regions.scenarios.ScenarioResourceRegions import Economy
    entrances = world.rules.scenario_resource_rules.route_entrances
    return [
        (entrance.route, not entrance.route.leaf.resolve(world).always_false)
        for (owner, economy, _), (entrance, *_) in entrances.items()
        if owner is scenario and economy is Economy.WHOLE
    ]


def render(worlds: list) -> str:
    """The catalog as markdown. Scenarios sharing a route list share a table: they almost always
    do, and printing eighteen copies of one table would hide the scenario that differs."""
    economies: dict[str, list] = {}
    for world in worlds:
        for scenario in sorted(world.rules.logic.scenarios, key=lambda s: s.scenario.name):
            economies.setdefault(scenario.scenario.name, []).append(_routes(world, scenario.scenario))
    groups: dict[tuple, list[str]] = {}
    for name, entrances in economies.items():
        signatures = {_signature(route for route, _ in each) for each in entrances}
        assert len(signatures) == 1, f"{name} builds a different route list under another option"
        groups.setdefault(signatures.pop(), []).append(name)

    possible: dict[str, set[str]] = {
        name: {route.name for each in entrances for route, opens in each if opens}
        for name, entrances in economies.items()
    }
    possible_in: collections.Counter[str] = collections.Counter()
    for name, entrances in economies.items():
        possible_in.update(possible[name])
        possible_in.update({route.name: 0 for route, _ in entrances[0]})
    lines = [
        "# Economy route catalog",
        "",
        "Every economy route the logic builds, and how many of the "
        f"{len(economies)} scenarios can run each one under some combination of these options:",
        "",
        *[f"- `{name}`: {', '.join(str(value) for value in values)}"
          for name, values in OPTION_GRID.items()],
        "",
        "    python -m worlds.age2de.tools.route_catalog",
        "",
        "Regenerate with that and commit the diff. `test_route_catalog.py` pins it.",
        "",
    ]
    lines += _problems(economies, possible_in)
    for signature, scenarios in groups.items():
        lines += [
            "",
            f"## {len(signature)} routes"
            + (" - every scenario" if len(groups) == 1 else f" - {', '.join(scenarios)}"),
            "",
            "| route | yields | needs | possible in |",
            "| --- | --- | --- | --- |",
        ]
        for name, yields, needs in signature:
            lines.append(f"| {name} | {yields} | {needs} | "
                         f"{possible_in[name]}/{len(economies)} |")
    lines += ["", "## Per scenario", "", "| scenario | routes | possible |", "| --- | --- | --- |"]
    for name, entrances in economies.items():
        lines.append(f"| {name} | {len(entrances[0])} | {len(possible[name])} |")
    return "\n".join(lines) + "\n"


def _problems(economies, possible_in) -> list[str]:
    """A route is starved only where it is *possible*; elsewhere its needs are moot. Flag one
    only when it is starved everywhere it is possible, which means it can never run at all."""
    starved_in: collections.Counter[str] = collections.Counter()
    live_in: collections.Counter[str] = collections.Counter()
    for entrances in economies.values():
        for each in entrances:
            routes = [route for route, opens in each if opens]
            for route in routes:
                live_in[route.name] += 1
                others = set().union(*[other.supplies() for other in routes if other is not route])
                if route.needs and not route.are_needs_met(others):
                    starved_in[route.name] += 1
    dead = sorted(name for name, count in possible_in.items() if not count)
    starved = sorted(name for name, count in starved_in.items() if count == live_in[name])

    lines = ["## Worth a look", "",
             "A route absent from every map (oysters, whales) or built by no civilisation in these "
             "campaigns (Folwark) reads as unreachable here and is not necessarily a fault. A "
             "fixed-force scenario has no resource regions, so no routes at all, by design.", ""]
    if not dead and not starved:
        return lines + ["Nothing: every route is reachable somewhere, and every reachable route "
                        "has something to seed it.", ""]
    for name in dead:
        lines.append(f"- **{name}** is reachable in no scenario.")
    for name in starved:
        lines.append(f"- **{name}** is reachable in {live_in[name]} scenario and option "
                     f"combination(s) and starved in all of them: no other route yields what it "
                     f"needs, so it never runs.")
    return lines + [""]


if __name__ == "__main__":
    CATALOG.write_text(render(build_worlds()), encoding="utf-8", newline="\n")
    print(f"wrote {CATALOG}")
