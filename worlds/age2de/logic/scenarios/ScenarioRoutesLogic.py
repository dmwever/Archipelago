from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Callable

from rule_builder.rules import False_, Or, Rule, True_

from ...items.Items import Resource
from ...locations.Ages import Age2AgeData
from ...locations.Buildings import Age2BuildingData
from ...locations.VillagerJobs import Age2VillagerJobData as Job
from ..built_once import built_once
from ..custom_logic.EconomyRoute import EconomyRoute, RouteResource, Strength
from ..custom_logic.ScenarioQuestions import a_or_an
from ..custom_logic.SufficientRawResources import SufficientRawResources

if TYPE_CHECKING:
    from ..ScenarioLogic import ScenarioLogic
    from .ScenarioResourceLogic import Term

TRADE_SEED_GOLD = 100
TRADE_SEED_WOOD_AT_SEA = 400


@dataclasses.dataclass(frozen=True, eq=False)
class GathererOfSome:
    name: str
    job: Job
    count: str
    resource: Resource
    dropsites: tuple[Age2BuildingData, ...]


GATHERERS_OF_SOME = (
    GathererOfSome(
        "Gold Miners",
        Job.GOLD_MINER_MALE,
        "gold_count",
        Resource.GOLD,
        (Age2BuildingData.TOWN_CENTER, Age2BuildingData.MINING_CAMP, Age2BuildingData.MULE_CART),
    ),
    GathererOfSome(
        "Stone Miners",
        Job.STONE_MINER_MALE,
        "stone_count",
        Resource.STONE,
        (Age2BuildingData.TOWN_CENTER, Age2BuildingData.MINING_CAMP, Age2BuildingData.MULE_CART),
    ),
    GathererOfSome(
        "Hunters",
        Job.HUNTER_MALE,
        "hunt_count",
        Resource.FOOD,
        (
            Age2BuildingData.TOWN_CENTER,
            Age2BuildingData.MILL,
            Age2BuildingData.FOLWARK,
            Age2BuildingData.MULE_CART,
        ),
    ),
    GathererOfSome(
        "Shepherds",
        Job.SHEPHERD_MALE,
        "herd_count",
        Resource.FOOD,
        (Age2BuildingData.TOWN_CENTER, Age2BuildingData.MILL, Age2BuildingData.FOLWARK),
    ),
    GathererOfSome(
        "Foragers",
        Job.FORAGER_MALE,
        "bush_count",
        Resource.FOOD,
        (Age2BuildingData.TOWN_CENTER, Age2BuildingData.MILL, Age2BuildingData.FOLWARK),
    ),
    GathererOfSome(
        "Fishermen",
        Job.FISHERMAN_MALE,
        "shore_fish_count",
        Resource.FOOD,
        (
            Age2BuildingData.TOWN_CENTER,
            Age2BuildingData.MILL,
            Age2BuildingData.FOLWARK,
            Age2BuildingData.DOCK,
        ),
    ),
    GathererOfSome(
        "Oyster Gatherers",
        Job.OYSTER_GATHERER_MALE,
        "oyster_count",
        Resource.GOLD,
        (
            Age2BuildingData.TOWN_CENTER,
            Age2BuildingData.MILL,
            Age2BuildingData.FOLWARK,
            Age2BuildingData.DOCK,
        ),
    ),
)

LUMBERJACK_DROPSITES = (
    Age2BuildingData.TOWN_CENTER,
    Age2BuildingData.LUMBER_CAMP,
    Age2BuildingData.MULE_CART,
)

FOOD_CAMPS = (
    Age2BuildingData.MILL,
    Age2BuildingData.FOLWARK,
    Age2BuildingData.MULE_CART,
    Age2BuildingData.DOCK,
)

GOLD_CAMPS = (
    Age2BuildingData.MINING_CAMP,
    Age2BuildingData.MULE_CART,
    Age2BuildingData.MILL,
    Age2BuildingData.FOLWARK,
    Age2BuildingData.DOCK,
)

STONE_CAMPS = (
    Age2BuildingData.MINING_CAMP,
    Age2BuildingData.MULE_CART,
)

SECOND_TOWN_CENTER_NEEDS = {
    Resource.WOOD: Strength.SOME,
    Resource.FOOD: Strength.SOME,
    Resource.STONE: Strength.SOME,
    RouteResource.HOUSING: Strength.AT_SCALE,
}

type SourcesAt = Callable[[Age2BuildingData, Rule], tuple[Term, ...]]


class ScenarioRoutesLogic:

    def __init__(self, scenario: 'ScenarioLogic') -> None:
        self.scenario = scenario
        self.logic = scenario.logic
        self.economy = scenario.economy

    def every_route(self) -> tuple[EconomyRoute, ...]:
        return (*self.ungated_routes(), *self.gated_routes())

    @built_once
    def ungated_routes(self) -> tuple[EconomyRoute, ...]:
        return (
            *self.villager_routes_of_some(),
            *self.lumberjack_routes_at_scale(),
            *self.relic_routes(),
            *self.renewable_routes(),
            *self.trade_routes(),
            *self.market_routes(),
            *self.scenario_routes(),
            *self.housing_routes(),
        )

    def gated_routes(self) -> list[EconomyRoute]:
        return [
            *self.villager_routes_at_scale(),
            *self.boat_routes(),
        ]

    def scenario_specific_routes(self) -> list[EconomyRoute]:
        return [
            *self.villager_routes_of_some(),
            *self.lumberjack_routes_at_scale(),
            *self.relic_routes(),
            *self.renewable_routes(),
            *self.trade_routes(),
            *self.gated_routes(),
        ]

    # -- what a route reads of the scenario's regions -----------------------------------------

    def has_building(self, building: Age2BuildingData) -> Rule:
        return self.scenario.has_building(building)

    def has_advanced(self, age: Age2AgeData) -> Rule:
        return self.scenario.ages.can_advance(age)

    def at(self, building: Age2BuildingData) -> str:
        return f"at {a_or_an(building.building_name)} {building.building_name}"

    # -- villagers gathering some -------------------------------------------------------------

    def villager_routes_of_some(self) -> list[EconomyRoute]:
        lumberjacks = [
            EconomyRoute(
                name=f"Lumberjacks {self.at(dropsite)}",
                yields={Resource.WOOD: Strength.SOME},
                leaf=self.economy.chops_some_at(self.has_building(dropsite)),
            )
            for dropsite in LUMBERJACK_DROPSITES
        ]
        gatherers = [
            EconomyRoute(
                name=f"{gatherer.name} {self.at(dropsite)}",
                yields={gatherer.resource: Strength.SOME},
                leaf=self.economy.gathers_some_at(
                    self.has_building(dropsite),
                    gatherer.job,
                    gatherer.count,
                ),
            )
            for gatherer in GATHERERS_OF_SOME
            for dropsite in gatherer.dropsites
        ]
        return [*lumberjacks, *gatherers]

    # -- lumberjacks at scale -----------------------------------------------------------------

    def has_lumberjacks_with_a_base(self) -> Rule:
        return (
            self.scenario.has_vils()
            & self.economy.has_job(Job.LUMBERJACK_MALE)
            & self.scenario.has_base()
        )

    def lumberjack_routes_at_scale(self) -> list[EconomyRoute]:
        return [
            EconomyRoute(
                name="Lumberjacks with a Base",
                yields={Resource.WOOD: Strength.AT_SCALE},
                leaf=(
                    self.has_lumberjacks_with_a_base()
                    & Or(
                        self.has_building(Age2BuildingData.LUMBER_CAMP),
                        self.has_building(Age2BuildingData.MULE_CART),
                    )
                ),
                needs={Resource.FOOD: Strength.SOME, RouteResource.HOUSING: Strength.AT_SCALE},
            ),
            EconomyRoute(
                name="Lumberjacks with a Base at a second Town Center",
                yields={Resource.WOOD: Strength.AT_SCALE},
                leaf=(
                    self.has_lumberjacks_with_a_base()
                    & self.scenario.buildings.can_build_tc_as_camp()
                    & self.has_advanced(Age2AgeData.CASTLE)
                ),
                needs=SECOND_TOWN_CENTER_NEEDS,
            ),
        ]

    # -- relics -------------------------------------------------------------------------------

    def relic_routes(self) -> list[EconomyRoute]:
        monastery = self.has_building(Age2BuildingData.MONASTERY)
        castle = self.has_advanced(Age2AgeData.CASTLE)
        return [
            EconomyRoute(
                name="Relics at a Monastery",
                yields={Resource.GOLD: Strength.SOME},
                leaf=self.economy.can_collect_relics(monastery, self.economy.trained_monk()) & castle,
                needs={RouteResource.HOUSING: Strength.SOME},
            ),
            EconomyRoute(
                name="Relics with a standing Monk at a Monastery",
                yields={Resource.GOLD: Strength.SOME},
                leaf=self.economy.can_collect_relics(monastery, self.economy.standing_monk()) & castle,
            ),
        ]

    # -- food that grows back -----------------------------------------------------------------

    def renewable_routes(self) -> list[EconomyRoute]:
        return [
            EconomyRoute(
                name="Farmers",
                yields={Resource.FOOD: Strength.AT_SCALE},
                leaf=self.economy.can_farm(),
                needs={
                    Resource.WOOD: Strength.AT_SCALE,
                    Resource.FOOD: Strength.SOME,
                    RouteResource.HOUSING: Strength.AT_SCALE,
                },
            ),
            EconomyRoute(
                name="Fish Traps",
                yields={Resource.FOOD: Strength.AT_SCALE},
                leaf=self.economy.can_work_fish_traps() & self.has_advanced(Age2AgeData.FEUDAL),
                needs={Resource.WOOD: Strength.AT_SCALE, RouteResource.HOUSING: Strength.AT_SCALE},
            ),
        ]

    # -- trade --------------------------------------------------------------------------------

    def trade_routes(self) -> list[EconomyRoute]:
        dock_seed = frozenset({Age2BuildingData.DOCK.seed_item.item_name})
        banked_gold = self.logic.resources.has_amount(Resource.GOLD, TRADE_SEED_GOLD)
        banked_wood = self.logic.resources.has_amount(
            Resource.WOOD,
            TRADE_SEED_WOOD_AT_SEA,
            excluding=dock_seed,
        )
        feudal = self.has_advanced(Age2AgeData.FEUDAL)
        cogs = self.economy.can_run_trade_cogs(self.has_building(Age2BuildingData.DOCK)) & feudal
        carts = self.economy.can_run_trade_carts() & feudal
        cog_yields = {Resource.WOOD: Strength.AT_SCALE, Resource.GOLD: Strength.AT_SCALE}
        cart_yields = {Resource.GOLD: Strength.AT_SCALE}
        return [
            EconomyRoute(
                name="Trade Cogs",
                yields=cog_yields,
                leaf=cogs,
                needs={
                    Resource.WOOD: Strength.SOME,
                    Resource.GOLD: Strength.SOME,
                    RouteResource.HOUSING: Strength.AT_SCALE,
                },
            ),
            EconomyRoute(
                name="Trade Cogs on banked wood",
                yields=cog_yields,
                leaf=cogs & banked_wood,
                needs={Resource.GOLD: Strength.SOME, RouteResource.HOUSING: Strength.AT_SCALE},
            ),
            EconomyRoute(
                name="Trade Cogs on banked gold",
                yields=cog_yields,
                leaf=cogs & banked_gold,
                needs={Resource.WOOD: Strength.SOME, RouteResource.HOUSING: Strength.AT_SCALE},
            ),
            EconomyRoute(
                name="Trade Cogs on banked wood and gold",
                yields=cog_yields,
                leaf=cogs & banked_wood & banked_gold,
                needs={RouteResource.HOUSING: Strength.AT_SCALE},
            ),
            EconomyRoute(
                name="Trade Carts",
                yields=cart_yields,
                leaf=carts,
                needs={
                    Resource.WOOD: Strength.AT_SCALE,
                    Resource.GOLD: Strength.SOME,
                    RouteResource.HOUSING: Strength.AT_SCALE,
                },
            ),
            EconomyRoute(
                name="Trade Carts on banked gold",
                yields=cart_yields,
                leaf=carts & banked_gold,
                needs={Resource.WOOD: Strength.AT_SCALE, RouteResource.HOUSING: Strength.AT_SCALE},
            ),
        ]

    def market_routes(self) -> list[EconomyRoute]:
        return [
            EconomyRoute(
                name="Market Trade",
                yields={
                    Resource.WOOD: Strength.AT_SCALE,
                    Resource.FOOD: Strength.AT_SCALE,
                    Resource.GOLD: Strength.AT_SCALE,
                    Resource.STONE: Strength.AT_SCALE,
                },
                leaf=self.economy.can_trade_at_market(self.has_building(Age2BuildingData.MARKET)),
                needs={Resource.WOOD: Strength.AT_SCALE},
            ),
        ]

    # -- what the scenario brings -------------------------------------------------------------

    def scenario_routes(self) -> list[EconomyRoute]:
        starting_state = self.scenario.starting_state
        its_own = [
            EconomyRoute(
                name=f"its own {resource.name.lower()}",
                yields={resource: Strength.AT_SCALE},
                leaf=starting_state.easy_resource_sources[resource],
            )
            for resource in Resource
        ]
        a_little_of_its_own = [
            EconomyRoute(
                name=f"a little of its own {resource.name.lower()}",
                yields={resource: Strength.SOME},
                leaf=starting_state.some_resource_sources[resource],
            )
            for resource in Resource
        ]
        return [*its_own, *a_little_of_its_own]

    def housing_routes(self) -> list[EconomyRoute]:
        builds_houses = self.scenario.civilization.can_build(Age2BuildingData.HOUSE)
        return [
            EconomyRoute(
                name="Houses",
                yields={RouteResource.HOUSING: Strength.AT_SCALE},
                leaf=self.has_building(Age2BuildingData.HOUSE),
            ),
            EconomyRoute(
                name="Builds no Houses",
                yields={RouteResource.HOUSING: Strength.AT_SCALE},
                leaf=False_() if builds_houses else True_(),
            ),
            EconomyRoute(
                name="its own housing",
                yields={RouteResource.HOUSING: Strength.AT_SCALE},
                leaf=self.scenario.starting_state.housing[Strength.AT_SCALE],
            ),
            EconomyRoute(
                name="a little of its own housing",
                yields={RouteResource.HOUSING: Strength.SOME},
                leaf=self.scenario.starting_state.housing[Strength.SOME],
            ),
        ]

    # -- villagers at scale -------------------------------------------------------------------

    def has_villagers_at_scale(self, gathering: str, sources: tuple[Term, ...]) -> Rule:
        return (
            SufficientRawResources(
                sources=sources,
                needed=getattr(self.economy.demand, gathering),
                resource=gathering,
            )
            & self.scenario.has_base()
        )

    def villager_routes_at_scale(self) -> list[EconomyRoute]:
        gatherings: tuple[tuple[str, Resource, SourcesAt, tuple[Age2BuildingData, ...]], ...] = (
            ("food", Resource.FOOD, self.economy.villager_food, FOOD_CAMPS),
            ("gold", Resource.GOLD, self.economy.villager_gold, GOLD_CAMPS),
            ("stone", Resource.STONE, self.economy.villager_stone, STONE_CAMPS),
        )
        routes: list[EconomyRoute] = []
        for gathering, resource, sources_at, camps in gatherings:
            routes.append(EconomyRoute(
                name=f"Villagers gathering {gathering} with a Base at a second Town Center",
                yields={resource: Strength.AT_SCALE},
                leaf=(
                    self.has_villagers_at_scale(
                        gathering,
                        sources_at(
                            Age2BuildingData.TOWN_CENTER,
                            self.scenario.buildings.can_build_tc_as_camp(),
                        ),
                    )
                    & self.has_advanced(Age2AgeData.CASTLE)
                ),
                needs=SECOND_TOWN_CENTER_NEEDS,
            ))
            routes.extend(
                EconomyRoute(
                    name=f"Villagers gathering {gathering} with a Base {self.at(camp)}",
                    yields={resource: Strength.AT_SCALE},
                    leaf=self.has_villagers_at_scale(gathering, sources_at(camp, self.has_building(camp))),
                    needs={Resource.FOOD: Strength.SOME, RouteResource.HOUSING: Strength.AT_SCALE},
                )
                for camp in camps
            )
        return routes

    # -- boats --------------------------------------------------------------------------------

    def boat_routes(self) -> list[EconomyRoute]:
        boat_needs = {Resource.WOOD: Strength.AT_SCALE, RouteResource.HOUSING: Strength.AT_SCALE}
        villager_and_boat_needs = {**boat_needs, Resource.FOOD: Strength.SOME}
        second_town_center_needs = {**villager_and_boat_needs, Resource.STONE: Strength.SOME}
        castle = self.has_advanced(Age2AgeData.CASTLE)
        return [
            EconomyRoute(
                name="Fishing Ships gathering food",
                yields={Resource.FOOD: Strength.AT_SCALE},
                leaf=SufficientRawResources(
                    sources=self.economy.boat_food(),
                    needed=self.economy.demand.food,
                    resource="food",
                ),
                needs=boat_needs,
            ),
            EconomyRoute(
                name="Fishing Ships gathering gold",
                yields={Resource.GOLD: Strength.AT_SCALE},
                leaf=SufficientRawResources(
                    sources=self.economy.boat_gold(),
                    needed=self.economy.demand.gold,
                    resource="gold",
                ),
                needs=boat_needs,
            ),
            EconomyRoute(
                name="Villagers and Fishing Ships gathering food",
                yields={Resource.FOOD: Strength.AT_SCALE},
                leaf=self.has_villagers_at_scale("food", self.economy.villager_and_boat_food()),
                needs=villager_and_boat_needs,
            ),
            EconomyRoute(
                name="Villagers and Fishing Ships gathering food at a second Town Center",
                yields={Resource.FOOD: Strength.AT_SCALE},
                leaf=(
                    self.has_villagers_at_scale(
                        "food",
                        self.economy.villager_and_boat_food_at_a_second_town_center(),
                    )
                    & castle
                ),
                needs=second_town_center_needs,
            ),
            EconomyRoute(
                name="Villagers and Fishing Ships gathering gold",
                yields={Resource.GOLD: Strength.AT_SCALE},
                leaf=self.has_villagers_at_scale("gold", self.economy.villager_and_boat_gold()),
                needs=villager_and_boat_needs,
            ),
            EconomyRoute(
                name="Villagers and Fishing Ships gathering gold at a second Town Center",
                yields={Resource.GOLD: Strength.AT_SCALE},
                leaf=(
                    self.has_villagers_at_scale(
                        "gold",
                        self.economy.villager_and_boat_gold_at_a_second_town_center(),
                    )
                    & castle
                ),
                needs=second_town_center_needs,
            ),
        ]
