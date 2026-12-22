from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from rule_builder.rules import And, CanReachRegion, NestedRule, Rule, WrapperRule

from .custom_logic.EconomyRoutes import EconomyRoutes

if TYPE_CHECKING:
    from BaseClasses import CollectionState


@runtime_checkable
class AsksRules(Protocol):
    def asked_rules(self) -> tuple[Rule.Resolved, ...]: ...


class RuleGraph:
    def __init__(self) -> None:
        self.leaves: dict[str, list[Rule.Resolved]] = {}
        self.askers: dict[int, list[int]] = {}
        self.uncached: set[int] = set()
        self.item_leaves: set[int] = set()
        self.conjunctions: dict[int, tuple[Rule.Resolved, ...]] = {}

    def add(self, rule: Rule.Resolved) -> None:
        if id(rule) in self.askers:
            return
        self.askers[id(rule)] = []
        if isinstance(rule, EconomyRoutes.Resolved) or not rule.caching_enabled:
            self.uncached.add(id(rule))
        asked = self.asked_by(rule)
        if isinstance(rule, And.Resolved) and rule.caching_enabled:
            self.conjunctions[id(rule)] = rule.children
        if not asked:
            self._add_leaf(rule)
        for child in asked:
            self.add(child)
            self.askers[id(child)].append(id(rule))

    def asked_by(self, rule: Rule.Resolved) -> tuple[Rule.Resolved, ...]:
        if isinstance(rule, NestedRule.Resolved):
            return rule.children
        if isinstance(rule, WrapperRule.Resolved):
            return (rule.child,)
        if isinstance(rule, AsksRules):
            return rule.asked_rules()
        return ()

    def _add_leaf(self, rule: Rule.Resolved) -> None:
        if isinstance(rule, CanReachRegion.Resolved):
            return
        self.item_leaves.add(id(rule))
        if rule.region_dependencies() or rule.location_dependencies() or rule.entrance_dependencies():
            raise NotImplementedError(f"{rule} asks about the map, and only items are followed here")
        for item_name in rule.item_dependencies():
            self.leaves.setdefault(item_name, []).append(rule)

    def collected(self, item_name: str, state: CollectionState, answers: dict[int, bool]) -> None:
        if item_name not in self.leaves:
            return
        to_climb: list[int] = []
        for leaf in self.leaves[item_name]:
            if leaf.caching_enabled:
                if id(leaf) not in answers or answers[id(leaf)] or not leaf._evaluate(state):
                    continue
                del answers[id(leaf)]
            elif not leaf._evaluate(state):
                continue
            to_climb.extend(self.askers[id(leaf)])
        climbed_uncached: set[int] = set()
        while to_climb:
            rule_id = to_climb.pop()
            if rule_id in answers:
                if answers[rule_id]:
                    continue
                if rule_id in self.conjunctions and self._has_false(rule_id, state, answers):
                    continue
                del answers[rule_id]
            elif rule_id not in self.uncached or rule_id in climbed_uncached:
                continue
            else:
                climbed_uncached.add(rule_id)
            to_climb.extend(self.askers[rule_id])

    def _has_false(self, rule_id: int, state: CollectionState, answers: dict[int, bool]) -> bool:
        for child in self.conjunctions[rule_id]:
            if child.caching_enabled:
                if id(child) in answers and not answers[id(child)]:
                    return True
            elif id(child) in self.item_leaves and not child._evaluate(state):
                return True
        return False

    def removed(self, item_name: str, answers: dict[int, bool]) -> None:
        if item_name not in self.leaves:
            return
        to_climb = [id(leaf) for leaf in self.leaves[item_name]]
        climbed: set[int] = set()
        while to_climb:
            rule_id = to_climb.pop()
            if rule_id in climbed:
                continue
            climbed.add(rule_id)
            if rule_id in answers:
                del answers[rule_id]
            to_climb.extend(self.askers[rule_id])
