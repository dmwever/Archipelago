from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, override

from BaseClasses import CollectionState
from NetUtils import JSONMessagePart

from rule_builder.rules import Or, Rule

from .AgeUpRequirement import AGE_UP_BUILDINGS, AgeUpRequirement
from .EconomyRoutes import EconomyRoutesYield, RouteResource, Strength

from ...items.Items import Resource
from ...locations.Ages import Age2AgeData
from ...locations.Buildings import Age2BuildingData
from ...locations.Scenarios import Age2ScenarioData
from ...locations.Techs import Age2TechData
from ...locations.Units import Age2UnitData

_SOUNDS_LIKE_YOU = ("Uni", "Use", "Usu", "Eu")


def a_or_an(name: str) -> str:
    """"an Archery Range", "a University": by the sound, not just the letter."""
    vowel = name[:1] in "AEIOU" and not name.startswith(_SOUNDS_LIKE_YOU)
    return "an" if vowel else "a"


if TYPE_CHECKING:
    from ... import Age2World
    from ...logic.ScenarioLogic import ScenarioLogic


@dataclass
class ScenarioQuestion(Rule["Age2World"], game="Age Of Empires II: Definitive Edition"):
    """A question about one scenario, answered once per seed and shared by everything that asks."""

    scenario: Age2ScenarioData

    def key(self) -> tuple:
        """Unresolved rules are unhashable - rule_builder's dataclasses set eq and so drop
        __hash__ - so the cache is keyed on the fields rather than on the rule."""
        return (type(self).__name__, self.scenario)

    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        """The real rule, built from that scenario's own logic."""
        raise NotImplementedError

    def describe(self, scenario: Age2ScenarioData) -> str:
        """One line for the logic explanation, instead of the whole subtree behind it."""
        raise NotImplementedError

    def answered(self, world: 'Age2World') -> Rule.Resolved:
        """The cache lives on Logic, which is the per-seed rule-building context."""
        logic = world.rules.logic
        key = self.key()
        answer = logic.scenario_answers.get(key)
        if answer is None:
            if key in logic.scenario_answers_open:
                raise RecursionError(f"{key} asks itself; the rule would never terminate")
            logic.scenario_answers_open.add(key)
            try:
                answer = self.answer(logic.for_scenario(self.scenario)).resolve(world)
            finally:
                logic.scenario_answers_open.discard(key)
            logic.scenario_answers[key] = answer
        return answer

    @override
    def _instantiate(self, world: 'Age2World') -> Rule.Resolved:
        return self.Resolved(
            self.answered(world),
            self.describe(self.scenario),
            player=world.player,
            caching_enabled=getattr(world, "rule_caching_enabled", False),
        )

    class Resolved(Rule.Resolved):
        answer: Rule.Resolved
        description: str
        @property
        def always_true(self) -> bool:
            return self.answer.always_true

        @property
        def always_false(self) -> bool:
            return self.answer.always_false

        @override
        def _evaluate(self, state: CollectionState) -> bool:
            return self.answer(state)

        def asked_rules(self) -> tuple[Rule.Resolved, ...]:
            return (self.answer,)

        def mine(self, dependencies: dict[str, set[int]]) -> dict[str, set[int]]:
            """The child's dependencies, and this wrapper's own id alongside them."""
            return {name: ids | {id(self)} for name, ids in dependencies.items()}

        def _walked(self, kind: str, walk) -> dict[str, set[int]]:
            cache = getattr(self, "_walked_cache", None)
            if cache is None:
                cache = {}
                object.__setattr__(self, "_walked_cache", cache)
            found = cache.get(kind)
            if found is None:
                found = cache[kind] = self.mine(walk())
            return found

        @override
        def item_dependencies(self) -> dict[str, set[int]]:
            return self._walked("item", self.answer.item_dependencies)

        @override
        def region_dependencies(self) -> dict[str, set[int]]:
            return self._walked("region", self.answer.region_dependencies)

        @override
        def location_dependencies(self) -> dict[str, set[int]]:
            return self._walked("location", self.answer.location_dependencies)

        @override
        def entrance_dependencies(self) -> dict[str, set[int]]:
            return self._walked("entrance", self.answer.entrance_dependencies)

        @override
        def explain_json(self, state: CollectionState | None = None) -> list[JSONMessagePart]:
            return [{
                "type": "color",
                "color": "green" if state and self(state) else "salmon",
                "text": self.description,
            }]

        @override
        def explain_str(self, state: CollectionState | None = None) -> str:
            return self.description


@dataclass
class ScenarioCanBuild(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):
    """Whether this scenario can put this building up."""

    building: Age2BuildingData

    _WATER_BUILDINGS = frozenset({
        Age2BuildingData.DOCK,
        Age2BuildingData.HARBOR,
        Age2BuildingData.FISH_TRAP,
    })

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.building)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        buildings = scenario.logic.buildings
        rule = (buildings.has_building_item(self.building)
                & self._has_builders(scenario)
                & scenario.ages.has_reached(self.building.age))
        prerequisite = buildings.prerequisite(self.building)
        if prerequisite is not None:
            rule = rule & scenario.has_building_structurally(prerequisite)
        if self.building in self._WATER_BUILDINGS:
            rule = rule & scenario.has_water_access()
        return rule

    def _has_builders(self, scenario: 'ScenarioLogic') -> Rule:
        if self.building is Age2BuildingData.FISH_TRAP:
            return scenario.economy.has_fishing_ships()
        return scenario.has_builders()

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        building = self.building.building_name
        return f"{scenario.scenario_name} can build {a_or_an(building)} {building}"


@dataclass
class ScenarioCanResearch(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):
    """Whether this scenario can research this tech."""

    tech: Age2TechData

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.tech)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        if scenario.logic.world.pool.techs.withheld_at_start(self.tech):
            age = scenario.ages.has_reached(self.tech.age)
        else:
            age = scenario.ages.can_reach_structurally(self.tech.age)
        return scenario.techs.available(self.tech, age)

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        tech = self.tech.location_name.removeprefix("Research ")
        return f"{scenario.scenario_name} can research {tech}"


@dataclass
class ScenarioCanTrain(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):
    """Whether this scenario can train this unit."""

    unit: Age2UnitData

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.unit)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        somewhere = Or(*[scenario.has_building_structurally(building)
                         for building in self.unit.logic_buildings
                         if scenario.civilization.can_build(building)])
        return (scenario.logic.units.has_unit_items(self.unit)
                & scenario.units.has_upgrade_tech(self.unit)
                & somewhere & scenario.ages.has_reached(self.unit.age))

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        return f"{scenario.scenario_name} can train {a_or_an(self.unit.unit_name)} {self.unit.unit_name}"


@dataclass
class ScenarioHasReached(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):
    """Whether this scenario is at or past this age."""

    age: Age2AgeData

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.age)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return scenario.ages.can_reach_structurally(self.age) | scenario.ages.start_past(self.age)

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        age = self.age.location_name.removeprefix("Reach ")
        return f"{scenario.scenario_name} has reached the {age}"


@dataclass
class ScenarioCanAdvance(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):

    age: Age2AgeData

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.age)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        castle = Age2BuildingData.CASTLE if self.age is Age2AgeData.IMPERIAL else None
        age_up = AgeUpRequirement.from_buildings(
            scenario.has_building,
            self.age,
            list(AGE_UP_BUILDINGS[self.age]),
            castle,
        )
        before = Age2AgeData(self.age.value - 1)
        return (
            scenario.logic.ages.has_age(self.age)
            & self._price(scenario)
            & scenario.has_building(Age2BuildingData.TOWN_CENTER)
            & age_up
            & scenario.ages.can_advance(before)
        )

    def _price(self, scenario: 'ScenarioLogic') -> Rule:
        economy = scenario.economy
        if self.age is Age2AgeData.FEUDAL:
            return economy.can_pay_some([Resource.FOOD]) | scenario.ages.has_seed_item(self.age)
        if self.age is Age2AgeData.CASTLE:
            return economy.can_sustain([Resource.FOOD]) & economy.can_pay_some([Resource.GOLD])
        return economy.can_pay(self.age.cost)

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        age = self.age.location_name.removeprefix("Reach ")
        return f"{scenario.scenario_name} can advance to the {age}"


@dataclass
class ScenarioHasBuilding(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):

    building: Age2BuildingData

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.building)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return (
            scenario.starting_state.starts_with_building[self.building]
            | scenario.buildings.can_build(self.building)
        )

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        building = self.building.building_name
        return f"{scenario.scenario_name} has {a_or_an(building)} {building}, standing or paid for"


@dataclass
class ScenarioHasEconomyRoutes(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return scenario.routes.economy_routes()

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        return scenario.scenario_name

    @override
    def _instantiate(self, world: 'Age2World') -> Rule.Resolved:
        return self.answered(world)


@dataclass
class ScenarioHasUngatedRoutes(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):
    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return scenario.routes.ungated_economy_routes()

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        return f"{scenario.scenario_name}, ungated"

    @override
    def _instantiate(self, world: 'Age2World') -> Rule.Resolved:
        return self.answered(world)


@dataclass
class ScenarioHasEasyResource(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):
    """Whether this scenario can bring a resource in freely: enough of it to keep paying."""

    resource: Resource

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.resource)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return EconomyRoutesYield(
            economy=scenario.economy.has_economy_routes(),
            resource=self.resource,
            strength=Strength.AT_SCALE,
        )

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        return f"{scenario.scenario_name} can easily gather {self.resource.name.lower()}"


@dataclass
class ScenarioHasSomeResource(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):

    resource: Resource

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.resource)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return EconomyRoutesYield(
            economy=scenario.economy.has_ungated_routes(),
            resource=self.resource,
            strength=Strength.SOME,
        )

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        return f"{scenario.scenario_name} can gather some {self.resource.name.lower()}"


@dataclass
class ScenarioHasHousing(ScenarioQuestion, game="Age Of Empires II: Definitive Edition"):

    strength: Strength

    @override
    def key(self) -> tuple:
        return (type(self).__name__, self.scenario, self.strength)

    @override
    def answer(self, scenario: 'ScenarioLogic') -> Rule:
        return EconomyRoutesYield(
            economy=scenario.economy.has_ungated_routes(),
            resource=RouteResource.HOUSING,
            strength=self.strength,
        )

    @override
    def describe(self, scenario: Age2ScenarioData) -> str:
        if self.strength is Strength.SOME:
            return f"{scenario.scenario_name} has some housing"
        return f"{scenario.scenario_name} has housing at scale"


def _question_identity(self: ScenarioQuestion.Resolved) -> int:
    """Hash a question by what it asks, not by the answer behind it."""
    return hash((type(self).__module__, self.rule_name, self.player, self.description,
                 id(self.answer)))


ScenarioQuestion.Resolved.__hash__ = _question_identity
