from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ..locations.Buildings import Age2BuildingData
from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.Heroes import Age2HeroData
from ..locations.Techs import Age2TechData
from ..locations.Units import Age2UnitData
from ..locations.VillagerJobs import Age2VillagerJobData
from ..locations.connections.ScenarioResources import COUNT_FIELDS

from rule_builder.rules import CanReachRegion, False_, Has, Or, Rule, True_

from ..items.Items import Age2ItemData, Resource
from .built_once import built_once
from .custom_logic.EconomyRoute import Strength
from .custom_logic.Named import Named
from .custom_logic.ScenarioQuestions import a_or_an
from ..locations.Players import Age2PlayerData
from ..regions.scenarios.ScenarioBuildingRegions import ScenarioBuildingRegion

if TYPE_CHECKING:
    from ..locations.Scenarios import Age2ScenarioData
    from .Logic import Logic

@dataclass
class ScenarioStartingState:
    is_unlocked: Rule = field(default_factory=lambda: False_())
    meets_additional_base_requirements: Rule = field(default_factory=lambda: True_())
    starts_with_building: dict[Age2BuildingData, Rule] = field(default_factory=lambda: { building: False_() for building in Age2BuildingData })
    first_town_center_builders: Rule | None = None
    obtains_unit: dict[Age2UnitData | Age2HeroData | Age2EscortUnitData, Rule] = field(default_factory=dict)
    obtains_tech: dict[Age2TechData, Rule] = field(default_factory=dict)
    job_available: dict[Age2VillagerJobData, Rule] = field(
        default_factory=lambda: {job: True_() for job in Age2VillagerJobData})
    job_site_provided: dict[Age2VillagerJobData, Rule] = field(
        default_factory=lambda: {job: False_() for job in Age2VillagerJobData})
    must_steal_base: Rule = field(default_factory=lambda: False_())
    resource_reachable: dict[str, Rule] = field(
        default_factory=lambda: {name: True_() for name in COUNT_FIELDS})
    easy_resource_sources: dict[Resource, Rule] = field(
        default_factory=lambda: {resource: False_() for resource in Resource})
    some_resource_sources: dict[Resource, Rule] = field(
        default_factory=lambda: {resource: False_() for resource in Resource},
    )
    housing: dict[Strength, Rule] = field(
        default_factory=lambda: {strength: False_() for strength in Strength},
    )

    def defeat_rules(self, scenario_logic: 'ScenarioLogic') -> dict[Age2PlayerData, Rule]:
        return {}

    def trade_guard_rules(
        self,
        scenario_logic: 'ScenarioLogic',
    ) -> dict[tuple[Age2PlayerData, Age2BuildingData], Rule]:
        return {}

class ScenarioLogic:
    starting_state: ScenarioStartingState

    def __init__(self, logic: 'Logic', data: ScenarioStartingState,
                 scenario: 'Age2ScenarioData'):
        self.logic = logic
        self.scenario = scenario
        self.starting_state = data
        from .scenarios.ScenarioAgeLogic import ScenarioAgeLogic
        from .scenarios.ScenarioBuildingLogic import ScenarioBuildingLogic
        from .scenarios.ScenarioCivilizationLogic import ScenarioCivilizationLogic
        from .scenarios.ScenarioMilitaryLogic import ScenarioMilitaryLogic
        from .scenarios.ScenarioPlayerLogic import ScenarioPlayerLogic
        from .scenarios.ScenarioTechLogic import ScenarioTechLogic
        from .scenarios.ScenarioResourceLogic import ScenarioResourceLogic
        from .scenarios.ScenarioRoutesLogic import ScenarioRoutesLogic
        from .scenarios.ScenarioUnitLogic import ScenarioUnitLogic
        self.civilization = ScenarioCivilizationLogic(self)
        self.ages = ScenarioAgeLogic(self)
        self.buildings = ScenarioBuildingLogic(self)
        self.military = ScenarioMilitaryLogic(self)
        self.techs = ScenarioTechLogic(self)
        self.units = ScenarioUnitLogic(self)
        self.economy = ScenarioResourceLogic(self)
        self.routes = ScenarioRoutesLogic(self)
        self.player_logic = ScenarioPlayerLogic(self)

    @built_once
    def has_vils(self) -> Rule:
        return self.named("has villagers",
                          self.units.is_granted(Age2UnitData.VILLAGER_MALE)
                          | self.units.is_granted(Age2UnitData.VILLAGER_FEMALE))

    @built_once
    def has_male_vils(self) -> Rule:
        return self.named("has male villagers",
                          self.units.is_granted(Age2UnitData.VILLAGER_MALE))

    @built_once
    def has_female_vils(self) -> Rule:
        return self.named("has female villagers",
                          self.units.is_granted(Age2UnitData.VILLAGER_FEMALE) | self.has_base())

    def has_builders(self) -> Rule:
        """Villagers who can put a building up. With professions shuffled, only once the Builder
        profession arrives: without it a villager can never swap into a Builder."""
        return self.has_vils() & self.logic.units.has_profession_item(Age2VillagerJobData.BUILDER_MALE)

    @built_once
    def has_base(self) -> Rule:
        """A base, paid for: a Town Center standing or built, the ground to stand it on, the
        Villager Line and the villagers' food. Paid by the items that seed it, never by an easy
        source - the easy sources ask for a base themselves."""
        return self.named("has a base", self._has_base())

    def _has_base(self) -> Rule:
        return (self.has_building(Age2BuildingData.TOWN_CENTER)
                & self.starting_state.meets_additional_base_requirements
                & self.logic.units.has_villager_item()
                & Has(Age2ItemData.STARTING_VILLAGER_FOOD.item_name))

    def has_water_access(self) -> Rule:
        return True_() if self.scenario.has_water_access else False_()

    def starts_with_any_building(self) -> Rule:
        return Or(*self.starting_state.starts_with_building.values())

    def job_available(self, job: Age2VillagerJobData) -> Rule:
        return self.starting_state.job_available[job]

    def obtains_unit(self, unit: Age2UnitData | Age2HeroData | Age2EscortUnitData) -> Rule:
        authored = self.starting_state.obtains_unit.get(unit)
        if authored is not None:
            return authored
        return False_()

    @built_once
    def builds_first_tc(self) -> Rule:
        state = self.starting_state
        can_build_tc = self.buildings.can_build(Age2BuildingData.TOWN_CENTER)
        if state.first_town_center_builders is not None:
            return self.named("builds the first Town Center",
                              state.first_town_center_builders & can_build_tc)
        if isinstance(state.starts_with_building[Age2BuildingData.TOWN_CENTER], False_):
            return self.named("builds the first Town Center", can_build_tc)
        # Left unnamed, so /explain drops a scenario that can never build the first one.
        return False_()

    def named(self, asks: str, rule: Rule) -> Rule:
        """A rule of this scenario under a name - `asks` is how it reads after the scenario's name,
        "can hunt". It holds exactly when `rule` does; /explain shows it as one line."""
        return Named(rule, label=f"{self.scenario.scenario_name} {asks}")

    def obtains_tech(self, tech: Age2TechData) -> Rule:
        authored = self.starting_state.obtains_tech.get(tech)
        if authored is not None:
            return authored
        return False_()

    @built_once
    def has_building_unpaid(self, building: Age2BuildingData) -> Rule:
        return self.named(f"has {a_or_an(building.building_name)} {building.building_name}, "
                          "standing or buildable",
                          self._has_building_unpaid(building))

    def _has_building_unpaid(self, building: Age2BuildingData) -> Rule:
        return (self.starting_state.starts_with_building[building]
                | self.buildings.can_build_unpaid(building))

    def is_seeded(self, building: Age2BuildingData) -> bool:
        return building.seed_item in self.logic.world.pool.resources.seeds

    @built_once
    def has_seeded_building(self, building: Age2BuildingData) -> Rule:
        return self.named(f"has {a_or_an(building.building_name)} {building.building_name}, "
                          "standing or seeded",
                          self._has_seeded_building(building))

    def _has_seeded_building(self, building: Age2BuildingData) -> Rule:
        return (
            self.starting_state.starts_with_building[building]
            | (self.buildings.can_build_unpaid(building)
               & self.can_pay_with_seed(building)
               & self.ages.can_advance(building.age))
        )

    def can_pay_with_seed(self, building: Age2BuildingData) -> Rule:
        seed = building.seed_item
        banked = {
            resource: amount for resource, amount in building.cost.items()
            if resource not in seed.type.resources
        }
        return Has(seed.item_name) & self.logic.resources.has_amounts(banked)

    @built_once
    def has_building(self, building: Age2BuildingData) -> Rule:
        name = building.building_name
        label = f"{self.scenario.scenario_name} has {a_or_an(name)} {name}, standing or paid for"
        if not self.logic.world.pool.buildings.can_stand(self.scenario, building):
            return Named(False_(), label=label)
        return Named(CanReachRegion(ScenarioBuildingRegion.region_name(self.scenario, building)), label=label)

    @built_once
    def has_building_paid_for_some(self, building: Age2BuildingData) -> Rule:
        return self.named(
            f"has {a_or_an(building.building_name)} {building.building_name}, "
            "standing or paid for some",
            self._has_building_paid_for_some(building),
        )

    def _has_building_paid_for_some(self, building: Age2BuildingData) -> Rule:
        return (
            self.starting_state.starts_with_building[building]
            | (self.buildings.can_build_unpaid(building)
               & self.can_pay_some_for(building)
               & self.ages.can_advance(building.age))
        )

    def can_pay_some_for(self, building: Age2BuildingData) -> Rule:
        if building is Age2BuildingData.CASTLE:
            return self.economy.has_easy_source(Resource.STONE)
        return self.can_buy(building)

    def can_buy(self, building: Age2BuildingData) -> Rule:
        if self.is_seeded(building):
            return self.economy.can_pay_some(building.cost) | self.can_pay_with_seed(building)
        return self.economy.can_pay_some(building.cost)

    def is_unlocked(self) -> Rule:
        return self.starting_state.is_unlocked