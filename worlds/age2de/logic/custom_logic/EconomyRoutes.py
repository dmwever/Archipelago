from __future__ import annotations

import dataclasses
import enum
from typing import TYPE_CHECKING, Callable, Iterable, Mapping, cast, override

from BaseClasses import CollectionState
from NetUtils import JSONMessagePart

from rule_builder.rules import False_, Or, Rule, True_

from ...items.Items import Resource
from ..built_once import ResolvedOnce

if TYPE_CHECKING:
    from ... import Age2World


class Strength(enum.IntEnum):
    SOME = 1
    AT_SCALE = 2


class RouteResource(enum.Enum):
    HOUSING = 5


Yield = Resource | RouteResource


@dataclasses.dataclass(frozen=True, eq=False)
class EconomyRoute(ResolvedOnce):
    name: str
    yields: Mapping[Yield, Strength]
    leaf: Rule
    needs: Mapping[Yield, Strength] = dataclasses.field(default_factory=dict)

    def is_yielding_resource_at_strength(self, resource: Yield, strength: Strength) -> bool:
        return resource in self.yields and self.yields[resource] >= strength

    def resolved(self, world: "Age2World") -> ResolvedEconomyRoute:
        return self.resolved_once(world, lambda: ResolvedEconomyRoute(
            name=self.name,
            yields=dict(self.yields),
            leaf=self.leaf.resolve(world),
            needs=dict(self.needs),
        ))


@dataclasses.dataclass(frozen=True, eq=False)
class ResolvedEconomyRoute:
    name: str
    yields: Mapping[Yield, Strength]
    leaf: Rule.Resolved
    needs: Mapping[Yield, Strength]

    def is_yielding_resource_at_strength(self, resource: Yield, strength: Strength) -> bool:
        return resource in self.yields and self.yields[resource] >= strength


YIELD_SLOTS: dict[Yield, int] = {made: slot for slot, made in enumerate((*Resource, *RouteResource))}


@dataclasses.dataclass(frozen=True, eq=False)
class SlottedRoute:
    index: int
    route: ResolvedEconomyRoute
    needs: tuple[tuple[int, int], ...]
    yields: tuple[tuple[int, int], ...]

    @classmethod
    def of(cls, index: int, route: ResolvedEconomyRoute) -> SlottedRoute:
        return cls(
            index,
            route,
            tuple((YIELD_SLOTS[need], int(strength)) for need, strength in route.needs.items()),
            tuple((YIELD_SLOTS[made], int(strength)) for made, strength in route.yields.items()),
        )

    def is_short(self, supplied: list[int]) -> bool:
        for slot, strength in self.needs:
            if supplied[slot] < strength:
                return True
        return False

    def supply(self, supplied: list[int]) -> bool:
        raised = False
        for slot, strength in self.yields:
            if supplied[slot] < strength:
                supplied[slot] = strength
                raised = True
        return raised


@dataclasses.dataclass()
class EconomyRoutes(Rule["Age2World"], game="Age Of Empires II: Definitive Edition"):
    routes: tuple[EconomyRoute, ...] = ()
    label: str = ""

    @override
    def _instantiate(self, world: "Age2World") -> Rule.Resolved:
        routes = tuple(route.resolved(world) for route in self.routes)
        return self.Resolved(
            routes,
            self.label,
            player=world.player,
            caching_enabled=getattr(world, "rule_caching_enabled", False),
        )

    @override
    def __str__(self) -> str:
        return f"EconomyRoutes({', '.join(route.name for route in self.routes)})"

    class Resolved(Rule.Resolved):
        routes: tuple[ResolvedEconomyRoute, ...]
        label: str
        possible: frozenset[int] = dataclasses.field(init=False, repr=False, compare=False)
        certain: frozenset[int] = dataclasses.field(init=False, repr=False, compare=False)
        yielding: dict[tuple, Rule.Resolved] = dataclasses.field(
            init=False,
            repr=False,
            compare=False,
        )
        running_rules: dict[int, Rule.Resolved] = dataclasses.field(
            init=False,
            repr=False,
            compare=False,
        )
        walked: dict[str, dict[str, set[int]]] = dataclasses.field(
            init=False,
            repr=False,
            compare=False,
        )

        waiting: tuple[SlottedRoute, ...] = dataclasses.field(init=False, repr=False, compare=False)

        def __post_init__(self) -> None:
            super().__post_init__()
            slotted = tuple(SlottedRoute.of(index, route) for index, route in enumerate(self.routes))
            possible = self._least_fixpoint(slotted, lambda route: not route.leaf.always_false)
            certain = self._least_fixpoint(slotted, lambda route: route.leaf.always_true)
            object.__setattr__(self, "possible", possible)
            object.__setattr__(self, "certain", certain)
            object.__setattr__(self, "yielding", {})
            object.__setattr__(self, "running_rules", {})
            object.__setattr__(self, "walked", {})
            object.__setattr__(self, "waiting", tuple(route for route in slotted if route.index in possible))

        def _least_fixpoint(
            self,
            candidates: Iterable[SlottedRoute],
            holds: Callable[[ResolvedEconomyRoute], bool],
        ) -> frozenset[int]:
            running: list[int] = []
            supplied = [0] * len(YIELD_SLOTS)
            waiting = list(candidates)
            changed = True
            while changed and waiting:
                changed = False
                short: list[SlottedRoute] = []
                for candidate in waiting:
                    if candidate.is_short(supplied):
                        short.append(candidate)
                    elif holds(candidate.route):
                        running.append(candidate.index)
                        changed = candidate.supply(supplied) or changed
                waiting = short
            return frozenset(running)

        def supplied_by(self, running: Iterable[int]) -> dict[Yield, Strength]:
            supplied: dict[Yield, Strength] = {}
            for index in running:
                for resource, strength in self.routes[index].yields.items():
                    if resource not in supplied or supplied[resource] < strength:
                        supplied[resource] = strength
            return supplied

        def are_needs_met(
            self,
            route: ResolvedEconomyRoute,
            supplied: Mapping[Yield, Strength],
        ) -> bool:
            return all(
                resource in supplied and supplied[resource] >= strength
                for resource, strength in route.needs.items()
            )

        def running(self, state: CollectionState) -> frozenset[int]:
            return self._least_fixpoint(self.waiting, lambda route: route.leaf(state))

        def remember(self, state: CollectionState, running: frozenset[int]) -> None:
            if not self.caching_enabled:
                return
            player_results = cast(dict[int, bool], state.rule_builder_cache[self.player])
            for index, rule in self.running_rules.items():
                player_results[id(rule)] = index in running

        def route_running(self, index: int) -> Rule.Resolved:
            if index not in self.running_rules:
                self.running_rules[index] = EconomyRouteRunning.Resolved(
                    self,
                    index,
                    player=self.player,
                    caching_enabled=self.caching_enabled,
                )
            return self.running_rules[index]

        def yields(
            self,
            resource: Yield,
            strength: Strength,
            among: frozenset[str] | None = None,
        ) -> Rule.Resolved:
            key = (resource, strength, among)
            if key in self.yielding:
                return self.yielding[key]
            producers = [
                index for index in sorted(self.possible)
                if self.routes[index].is_yielding_resource_at_strength(resource, strength)
                and (among is None or self.routes[index].name in among)
            ]
            if any(index in self.certain for index in producers):
                answer = True_.Resolved(player=self.player, caching_enabled=self.caching_enabled)
            elif not producers:
                answer = False_.Resolved(player=self.player, caching_enabled=self.caching_enabled)
            elif len(producers) == 1:
                answer = self.route_running(producers[0])
            else:
                answer = Or.Resolved(
                    tuple(self.route_running(index) for index in producers),
                    player=self.player,
                    caching_enabled=self.caching_enabled,
                )
            self.yielding[key] = answer
            return answer

        @override
        def _evaluate(self, state: CollectionState) -> bool:
            running = self.running(state)
            self.remember(state, running)
            return bool(running)

        def asked_rules(self) -> tuple[Rule.Resolved, ...]:
            return tuple(route.route.leaf for route in self.waiting)

        def dependencies(self, kind: str) -> dict[str, set[int]]:
            if kind in self.walked:
                return self.walked[kind]
            for index in self.possible:
                self.route_running(index)
            siblings = {id(self), *(id(rule) for rule in self.running_rules.values())}
            combined: dict[str, set[int]] = {}
            for index in self.possible:
                leaf = self.routes[index].leaf
                for name, ids in getattr(leaf, f"{kind}_dependencies")().items():
                    combined.setdefault(name, set()).update(ids, siblings)
            self.walked[kind] = combined
            return combined

        @override
        def item_dependencies(self) -> dict[str, set[int]]:
            return self.dependencies("item")

        @override
        def region_dependencies(self) -> dict[str, set[int]]:
            return self.dependencies("region")

        @override
        def location_dependencies(self) -> dict[str, set[int]]:
            return self.dependencies("location")

        @override
        def entrance_dependencies(self) -> dict[str, set[int]]:
            return self.dependencies("entrance")

        @override
        def explain_str(self, state: CollectionState | None = None) -> str:
            return self.label

        @override
        def __str__(self) -> str:
            return self.label


@dataclasses.dataclass()
class EconomyRoutesYield(Rule["Age2World"], game="Age Of Empires II: Definitive Edition"):
    economy: Rule
    resource: Yield
    strength: Strength
    among: frozenset[str] | None = None

    @override
    def _instantiate(self, world: "Age2World") -> Rule.Resolved:
        economy = cast(EconomyRoutes.Resolved, self.economy.resolve(world))
        return economy.yields(self.resource, self.strength, self.among)

    @override
    def __str__(self) -> str:
        return f"{self.economy} yields {self.resource.name.lower()} at {self.strength.name.lower()}"


@dataclasses.dataclass()
class EconomyRouteRunning(Rule["Age2World"], game="Age Of Empires II: Definitive Edition"):

    class Resolved(Rule.Resolved):
        economy: EconomyRoutes.Resolved
        index: int

        @property
        def route(self) -> ResolvedEconomyRoute:
            return self.economy.routes[self.index]

        @property
        def description(self) -> str:
            return f"{self.economy.label} runs {self.route.name}"

        @property
        def answer(self) -> Rule.Resolved:
            return self.route.leaf

        @override
        def _evaluate(self, state: CollectionState) -> bool:
            running = self.economy.running(state)
            self.economy.remember(state, running)
            return self.index in running

        def asked_rules(self) -> tuple[Rule.Resolved, ...]:
            return (self.economy,)

        @override
        def item_dependencies(self) -> dict[str, set[int]]:
            return self.economy.dependencies("item")

        @override
        def region_dependencies(self) -> dict[str, set[int]]:
            return self.economy.dependencies("region")

        @override
        def location_dependencies(self) -> dict[str, set[int]]:
            return self.economy.dependencies("location")

        @override
        def entrance_dependencies(self) -> dict[str, set[int]]:
            return self.economy.dependencies("entrance")

        @override
        def explain_json(self, state: CollectionState | None = None) -> list[JSONMessagePart]:
            return [
                {
                    "type": "color",
                    "color": "green" if state and self(state) else "salmon",
                    "text": self.description,
                },
            ]

        @override
        def explain_str(self, state: CollectionState | None = None) -> str:
            return self.description

        @override
        def __str__(self) -> str:
            return self.description


def _economy_identity(self: EconomyRoutes.Resolved) -> int:
    return id(self)


def _route_running_identity(self: EconomyRouteRunning.Resolved) -> int:
    return hash((type(self).__module__, self.rule_name, self.player, id(self.economy), self.index))


EconomyRoutes.Resolved.__hash__ = _economy_identity
EconomyRouteRunning.Resolved.__hash__ = _route_running_identity
