"""A part of a scenario's rules under the name a player knows it by: "The Scourge of God can hunt".
It holds exactly when the rule it wraps does, so naming a rule never changes logic - only how it
reads in /explain, where it is one line with the rule behind its marker.

Equal named rules still resolve to one shared object, and CachedRuleBuilderWorld caches its
result per state like any other rule."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import TYPE_CHECKING, override

from BaseClasses import CollectionState
from NetUtils import JSONMessagePart

from rule_builder.rules import False_, Rule, WrapperRule

from ..built_once import ResolvedOnce

if TYPE_CHECKING:
    from ... import Age2World

_SOUNDS_LIKE_YOU = ("Uni", "Use", "Usu", "Eu")


def a_or_an(name: str) -> str:
    """"an Archery Range", "a University": by the sound, not just the letter."""
    vowel = name[:1] in "AEIOU" and not name.startswith(_SOUNDS_LIKE_YOU)
    return "an" if vowel else "a"


@dataclass
class Named(WrapperRule["Age2World"], ResolvedOnce, game="Age Of Empires II: Definitive Edition"):
    label: str = ""
    """What it asks, scenario first: "The Scourge of God can hunt"."""

    @override
    def _instantiate(self, world: "Age2World") -> Rule.Resolved:
        return self.resolved_once(world, lambda: self.Resolved(
            self.child.resolve(world),
            self.label,
            *self._resolved_beside_label(world),
            player=world.player,
            caching_enabled=getattr(world, "rule_caching_enabled", False),
        ))

    def _resolved_beside_label(self, world: "Age2World") -> tuple[Rule.Resolved, ...]:
        return ()

    @override
    def __str__(self) -> str:
        return f"{self.label}[{self.child}]"

    class Resolved(WrapperRule.Resolved):
        label: str

        @property
        def always_true(self) -> bool:
            return self.child.always_true

        @property
        def always_false(self) -> bool:
            return self.child.always_false

        @property
        def description(self) -> str:
            """The label, read as a scenario question's description is."""
            return self.label

        @property
        def answer(self) -> Rule.Resolved:
            """The rule it names, read as a scenario question's answer is."""
            return self.child

        @override
        def explain_json(self, state: CollectionState | None = None) -> list[JSONMessagePart]:
            return [{"type": "color", "color": "green" if state and self(state) else "salmon",
                     "text": self.label}]

        @override
        def explain_str(self, state: CollectionState | None = None) -> str:
            return self.label


@dataclass
class RouteRuns(Named, game="Age Of Empires II: Definitive Edition"):
    leaf: Rule = dataclasses.field(default_factory=False_)

    @override
    def _resolved_beside_label(self, world: "Age2World") -> tuple[Rule.Resolved, ...]:
        return (self.leaf.resolve(world),)

    class Resolved(Named.Resolved):
        leaf: Rule.Resolved

        @property
        def answer(self) -> Rule.Resolved:
            return self.leaf


def _named_identity(self: Named.Resolved) -> int:
    return hash((type(self).__module__, self.rule_name, self.player, self.label, id(self.child)))


Named.Resolved.__hash__ = _named_identity
RouteRuns.Resolved.__hash__ = _named_identity
