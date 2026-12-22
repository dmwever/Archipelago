---
status: accepted
---

# Every region kind follows one pattern

The region map grows a kind at a time: scenarios, buildings, techs, units, and ages next. Each kind
is built the same way, so the next one has one pattern to copy (DavidWever/home#348).

1. A kind has a `KRegion(Region)` that carries its identity and names itself from it, a
   `KEntrance(Entrance)` that carries the identity of the region it enters plus `via` and `kind`, a
   `KEntranceKind`, and a `KRegions` builder.
2. Ownership mirrors the map. `Regions` owns the global builders; a kind that lives inside a scenario
   has its builder in `regions/scenarios/Scenario<K>Regions.py`, owned by `ScenarioRegions`.
3. A builder takes `__init__(regions)`, keeps `regions` and `world`, holds
   `<k>_regions: dict[identity, KRegion]`, and has one entry point, `create()`. It makes each region
   in `create_<k>_region` and each entrance inline in a named `add_<kind>_entrance(source, target)`.
   A kind that makes several regions per item gives the item its own object with a `create()`.
4. Only `Regions` touches the map: `add_<k>_region`, `add_entrance`, `add_location` and
   `add_event`. Entrance names are unique; a clash is a builder error.
5. One phase. Which regions and entrances exist comes from the pool and the scenario data, never from
   logic; logic supplies only the rules on them. The whole map is built in `create_regions`.
6. The rules side mirrors the map: each kind's rules loop its typed entrances and pick the rule by
   `kind`.

## Considered Options

- **A builder per kind holding dicts of entrances** (`regions/entrances/`). Rejected: the entrance
  carries its own identity, so a lookup back from an entrance to its key is not needed.
- **Builders that inherit `Regions`.** Rejected: each would carry the whole map's state and entry
  points it never uses.
- **Deciding which regions to make by asking the rules early.** Rejected: it asks logic before the
  map exists, which needs a mode on the logic and a second build of it (rule 5).

## Consequences

- A grant a scenario hands over is scenario data, for techs as for units; logic says only when it
  arrives.
- Item planning is not a builder's job: a builder makes regions, and what was made is read from them.
