from __future__ import annotations

import dataclasses
import enum
from typing import Mapping

from rule_builder.rules import Rule

from ...items.Items import Resource


class Strength(enum.IntEnum):
    SOME = 1
    AT_SCALE = 2


class RouteResource(enum.Enum):
    HOUSING = 5


Yield = Resource | RouteResource

YIELDS: tuple[Yield, ...] = (*Resource, *RouteResource)


@dataclasses.dataclass(frozen=True, eq=False)
class EconomyRoute:
    name: str
    yields: Mapping[Yield, Strength]
    leaf: Rule
    needs: Mapping[Yield, Strength] = dataclasses.field(default_factory=dict)

    def is_yielding_resource_at_strength(self, resource: Yield, strength: Strength) -> bool:
        return resource in self.yields and self.yields[resource] >= strength

    def supplies(self) -> set[tuple[Yield, Strength]]:
        return {
            (made, weaker)
            for made, strength in self.yields.items()
            for weaker in Strength
            if weaker <= strength
        }

    def are_needs_met(self, supplied: set[tuple[Yield, Strength]]) -> bool:
        return all((made, strength) in supplied for made, strength in self.needs.items())
