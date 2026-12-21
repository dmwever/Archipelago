from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..Options import Goal

from .goal_logic import GoalLogic

from ..locations.Buildings import Age2BuildingData
from ..locations.connections import ScenarioDataLogic
from .ScenarioLogic import ScenarioLogic
from .age_logic import AgeLogic
from .building_logic import BuildingLogic
from .filler_logic import FillerLogic
from .resource_logic import ResourceLogic
from .unit_logic import UnitLogic
from rule_builder.rules import False_, Or, Rule

from ..locations.Ages import Age2AgeData
from ..locations.Techs import Age2TechData


if TYPE_CHECKING:
    from .. import Age2World


class Logic:
    resources: ResourceLogic
    buildings: BuildingLogic
    ages: AgeLogic
    goal: GoalLogic
    units: UnitLogic
    filler: FillerLogic
    scenarios: list[ScenarioLogic]

    def __init__(self, world: Age2World):
        self.world = world
        self.scenarios = []

        self.scenario_answers: dict[tuple, Rule.Resolved] = {}
        """Resolved answers to the scenario questions, one per seed. See logic/custom_logic."""
        self.scenario_answers_open: set[tuple] = set()
        """Questions still being answered, so a cycle fails loudly rather than hanging."""

        self.built_rules: dict[tuple, Any] = {}

        self._can_research: dict[Age2TechData, Or] = {}

        self.resources = ResourceLogic(self, world)
        self.buildings = BuildingLogic(self, world)
        self.units = UnitLogic(self, world)
        self.ages =  AgeLogic(self, world)
        self.filler = FillerLogic(self)
        
        for campaign in world.pool.campaigns.enabled:
            for scenario in world.pool.scenarios.in_campaign(campaign):
                self.scenarios.append(ScenarioLogic(self, scenario.logic(self), scenario))
    
        for tech in Age2TechData:
            self._can_research[tech] = Or(*[
                scenario.is_unlocked() & scenario.techs.can_research(tech)
                for scenario in self.scenarios])
        
        self._by_scenario = {logic.scenario: logic for logic in self.scenarios}
        self.ages.set_can_reach_age(self.scenarios)
        
        self.goal = GoalLogic(self, world)

    def forget_answers(self) -> None:
        self.scenario_answers.clear()
        self.built_rules.clear()

    def is_impossible(self, rule: Rule) -> bool:
        """Whether the rule could never be true in this world."""
        return rule.resolve(self.world).always_false

    def for_scenario(self, scenario) -> ScenarioLogic:
        return self._by_scenario[scenario]

    def has_goal(self) -> Rule:
        if self.world.options.goal == Goal.option_campaign_completion:
            return self.goal.completed_all_campaigns()
        return False_()


    def can_reach_age_anywhere(self, age: Age2AgeData) -> Rule:
        return self.ages.can_reach_age[age]


    def can_research_anywhere(self, tech: Age2TechData) -> Rule:
        return self._can_research[tech]

    def hands_over_anywhere(self, tech: Age2TechData) -> bool:
        return any(tech in scenario.starting_state.obtains_tech for scenario in self.scenarios)

    def starts_with_building_anywhere(self, building: Age2BuildingData) -> Rule:
        return Or(*[scenario.is_unlocked() & scenario.starting_state.starts_with_building[building]
                    for scenario in self.scenarios])

    def can_build_anywhere(self, building: Age2BuildingData) -> Rule:
        """The Build location: putting it up, paid for."""
        return Or(*[scenario.is_unlocked() & scenario.buildings.can_build(building)
                    for scenario in self.scenarios])
