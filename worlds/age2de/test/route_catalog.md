# Economy route catalog

Every economy route the logic builds, and how many of the 18 scenarios can run each one under some combination of these options:

- `market_trade`: 0, 1
- `partner_trade`: 0, 1, 2
- `existing_techs`: 0, 3

    python -m worlds.age2de.tools.route_catalog

Regenerate with that and commit the diff. `test_route_catalog.py` pins it.

## Worth a look

A route absent from every map (oysters, whales) or built by no civilisation in these campaigns (Folwark) reads as unreachable here and is not necessarily a fault. A fixed-force scenario has no resource regions, so no routes at all, by design.

- **Fishermen at a Folwark** is reachable in no scenario.
- **Fishing Ships gathering gold** is reachable in no scenario.
- **Foragers at a Folwark** is reachable in no scenario.
- **Gold Miners at a Mule Cart** is reachable in no scenario.
- **Hunters at a Folwark** is reachable in no scenario.
- **Hunters at a Mule Cart** is reachable in no scenario.
- **Lumberjacks at a Mule Cart** is reachable in no scenario.
- **Oyster Gatherers at a Dock** is reachable in no scenario.
- **Oyster Gatherers at a Folwark** is reachable in no scenario.
- **Oyster Gatherers at a Mill** is reachable in no scenario.
- **Oyster Gatherers at a Town Center** is reachable in no scenario.
- **Shepherds at a Folwark** is reachable in no scenario.
- **Stone Miners at a Mule Cart** is reachable in no scenario.
- **Villagers gathering food with a Base at a Dock** is reachable in no scenario.
- **Villagers gathering food with a Base at a Folwark** is reachable in no scenario.
- **Villagers gathering food with a Base at a Mule Cart** is reachable in no scenario.
- **Villagers gathering gold with a Base at a Dock** is reachable in no scenario.
- **Villagers gathering gold with a Base at a Folwark** is reachable in no scenario.
- **Villagers gathering gold with a Base at a Mill** is reachable in no scenario.
- **Villagers gathering gold with a Base at a Mule Cart** is reachable in no scenario.
- **Villagers gathering stone with a Base at a Mule Cart** is reachable in no scenario.
- **a little of its own food** is reachable in no scenario.
- **a little of its own gold** is reachable in no scenario.
- **a little of its own stone** is reachable in no scenario.
- **a little of its own wood** is reachable in no scenario.
- **its own food** is reachable in no scenario.
- **its own stone** is reachable in no scenario.
- **its own wood** is reachable in no scenario.


## 72 routes - AP_ATTILA_1, AP_ATTILA_2, AP_ATTILA_3, AP_ATTILA_4, AP_ATTILA_5, AP_ATTILA_6, AP_GENGHIS_2, AP_GENGHIS_3, AP_GENGHIS_4, AP_GENGHIS_5, AP_GENGHIS_6, AP_JOAN_2, AP_JOAN_3, AP_JOAN_4, AP_JOAN_6

| route | yields | needs | possible in |
| --- | --- | --- | --- |
| Lumberjacks at a Town Center | wood some | - | 15/18 |
| Lumberjacks at a Lumber Camp | wood some | - | 15/18 |
| Lumberjacks at a Mule Cart | wood some | - | 0/18 |
| Gold Miners at a Town Center | gold some | - | 15/18 |
| Gold Miners at a Mining Camp | gold some | - | 15/18 |
| Gold Miners at a Mule Cart | gold some | - | 0/18 |
| Stone Miners at a Town Center | stone some | - | 15/18 |
| Stone Miners at a Mining Camp | stone some | - | 15/18 |
| Stone Miners at a Mule Cart | stone some | - | 0/18 |
| Hunters at a Town Center | food some | - | 12/18 |
| Hunters at a Mill | food some | - | 12/18 |
| Hunters at a Folwark | food some | - | 0/18 |
| Hunters at a Mule Cart | food some | - | 0/18 |
| Shepherds at a Town Center | food some | - | 10/18 |
| Shepherds at a Mill | food some | - | 10/18 |
| Shepherds at a Folwark | food some | - | 0/18 |
| Foragers at a Town Center | food some | - | 8/18 |
| Foragers at a Mill | food some | - | 8/18 |
| Foragers at a Folwark | food some | - | 0/18 |
| Fishermen at a Town Center | food some | - | 13/18 |
| Fishermen at a Mill | food some | - | 13/18 |
| Fishermen at a Folwark | food some | - | 0/18 |
| Fishermen at a Dock | food some | - | 13/18 |
| Oyster Gatherers at a Town Center | gold some | - | 0/18 |
| Oyster Gatherers at a Mill | gold some | - | 0/18 |
| Oyster Gatherers at a Folwark | gold some | - | 0/18 |
| Oyster Gatherers at a Dock | gold some | - | 0/18 |
| Lumberjacks with a Base | wood at scale | food some, housing at scale | 15/18 |
| Lumberjacks with a Base at a second Town Center | wood at scale | wood some, food some, stone some, housing at scale | 15/18 |
| Relics at a Monastery | gold some | housing some | 2/18 |
| Relics with a standing Monk at a Monastery | gold some | - | 1/18 |
| Farmers | food at scale | wood at scale, food some, housing at scale | 15/18 |
| Fish Traps | food at scale | wood at scale, housing at scale | 12/18 |
| Trade Cogs | wood at scale, gold at scale | wood some, gold some, housing at scale | 8/18 |
| Trade Cogs on banked wood | wood at scale, gold at scale | gold some, housing at scale | 8/18 |
| Trade Cogs on banked gold | wood at scale, gold at scale | wood some, housing at scale | 8/18 |
| Trade Cogs on banked wood and gold | wood at scale, gold at scale | housing at scale | 8/18 |
| Trade Carts | gold at scale | wood at scale, gold some, housing at scale | 13/18 |
| Trade Carts on banked gold | gold at scale | wood at scale, housing at scale | 13/18 |
| Market Trade | wood at scale, food at scale, gold at scale, stone at scale | wood at scale | 14/18 |
| its own wood | wood at scale | - | 0/18 |
| its own food | food at scale | - | 0/18 |
| its own gold | gold at scale | - | 1/18 |
| its own stone | stone at scale | - | 0/18 |
| a little of its own wood | wood some | - | 0/18 |
| a little of its own food | food some | - | 0/18 |
| a little of its own gold | gold some | - | 0/18 |
| a little of its own stone | stone some | - | 0/18 |
| Houses | housing at scale | - | 9/18 |
| Builds no Houses | housing at scale | - | 6/18 |
| its own housing | housing at scale | - | 1/18 |
| a little of its own housing | housing some | - | 6/18 |
| Villagers gathering food with a Base at a second Town Center | food at scale | wood some, food some, stone some, housing at scale | 2/18 |
| Villagers gathering food with a Base at a Mill | food at scale | food some, housing at scale | 2/18 |
| Villagers gathering food with a Base at a Folwark | food at scale | food some, housing at scale | 0/18 |
| Villagers gathering food with a Base at a Mule Cart | food at scale | food some, housing at scale | 0/18 |
| Villagers gathering food with a Base at a Dock | food at scale | food some, housing at scale | 0/18 |
| Villagers gathering gold with a Base at a second Town Center | gold at scale | wood some, food some, stone some, housing at scale | 15/18 |
| Villagers gathering gold with a Base at a Mining Camp | gold at scale | food some, housing at scale | 15/18 |
| Villagers gathering gold with a Base at a Mule Cart | gold at scale | food some, housing at scale | 0/18 |
| Villagers gathering gold with a Base at a Mill | gold at scale | food some, housing at scale | 0/18 |
| Villagers gathering gold with a Base at a Folwark | gold at scale | food some, housing at scale | 0/18 |
| Villagers gathering gold with a Base at a Dock | gold at scale | food some, housing at scale | 0/18 |
| Villagers gathering stone with a Base at a second Town Center | stone at scale | wood some, food some, stone some, housing at scale | 15/18 |
| Villagers gathering stone with a Base at a Mining Camp | stone at scale | food some, housing at scale | 15/18 |
| Villagers gathering stone with a Base at a Mule Cart | stone at scale | food some, housing at scale | 0/18 |
| Fishing Ships gathering food | food at scale | wood at scale, housing at scale | 1/18 |
| Fishing Ships gathering gold | gold at scale | wood at scale, housing at scale | 0/18 |
| Villagers and Fishing Ships gathering food | food at scale | wood at scale, food some, housing at scale | 3/18 |
| Villagers and Fishing Ships gathering food at a second Town Center | food at scale | wood at scale, food some, stone some, housing at scale | 3/18 |
| Villagers and Fishing Ships gathering gold | gold at scale | wood at scale, food some, housing at scale | 15/18 |
| Villagers and Fishing Ships gathering gold at a second Town Center | gold at scale | wood at scale, food some, stone some, housing at scale | 15/18 |

## 0 routes - AP_GENGHIS_1, AP_JOAN_1, AP_JOAN_5

| route | yields | needs | possible in |
| --- | --- | --- | --- |

## Per scenario

| scenario | routes | possible |
| --- | --- | --- |
| AP_ATTILA_1 | 72 | 35 |
| AP_ATTILA_2 | 72 | 29 |
| AP_ATTILA_3 | 72 | 35 |
| AP_ATTILA_4 | 72 | 26 |
| AP_ATTILA_5 | 72 | 29 |
| AP_ATTILA_6 | 72 | 33 |
| AP_GENGHIS_1 | 0 | 0 |
| AP_GENGHIS_2 | 72 | 24 |
| AP_GENGHIS_3 | 72 | 33 |
| AP_GENGHIS_4 | 72 | 30 |
| AP_GENGHIS_5 | 72 | 28 |
| AP_GENGHIS_6 | 72 | 22 |
| AP_JOAN_1 | 0 | 0 |
| AP_JOAN_2 | 72 | 26 |
| AP_JOAN_3 | 72 | 33 |
| AP_JOAN_4 | 72 | 32 |
| AP_JOAN_5 | 0 | 0 |
| AP_JOAN_6 | 72 | 30 |
