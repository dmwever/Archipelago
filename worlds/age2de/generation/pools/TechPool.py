from functools import cached_property
from typing import Iterable

from ...Options import Age2Options, ExistingTechs, ShuffleUniqueTechs, Techsanity
from ...locations.Buildings import Age2BuildingData
from ...locations.Scenarios import Age2ScenarioData
from ...locations.Techs import Age2TechData, TechOption, BUILDING_TO_TECHS
from ...locations.connections.CivilizationTechs import CIV_TO_TECHS
from .AgePool import AgePool
from .CivilizationPool import CivilizationPool

MODE_TO_OPTION = {
    Techsanity.option_none: None,
    Techsanity.option_units: TechOption.units,
    Techsanity.option_generic: TechOption.generic,
    Techsanity.option_all: None
}

class TechPool:

    def __init__(self, options: Age2Options, ages: AgePool,
                 civs: CivilizationPool, scenarios: Iterable[Age2ScenarioData]):
        self._techsanity = options.techsanity
        self._shuffle_uniques = options.shuffle_unique_techs
        self._existing_techs_mode = options.existing_techs
        self._caveman = options.caveman
        self._ages = ages
        self._civs = civs
        # A technology some included scenario can research: its civilisation has it, the scenario
        # does not withhold it, and the scenario reaches its age. A fixed force researches nothing.
        self._researchable = {
            tech for scenario in scenarios if not scenario.fixed_force
                for tech in CIV_TO_TECHS[civs.civilization(scenario)]
                    if self._researchable_in(scenario, tech)
        }

    def _researchable_in(self, scenario: Age2ScenarioData, tech: Age2TechData) -> bool:
        if tech in scenario.excluded_techs or tech.age > scenario.max_age:
            return False
        if self.is_bonus_tech(scenario, tech):
            return self._ages.starts_before(scenario, tech.age)
        return True

    def trigger_grants(self, scenario: Age2ScenarioData, tech: Age2TechData) -> bool:
        return tech in scenario.trigger_techs

    def is_bonus_tech(self, scenario: Age2ScenarioData, tech: Age2TechData) -> bool:
        return not scenario.fixed_force and tech in self._civs.civilization(scenario).bonus_techs

    def researched_at_start(self, scenario: Age2ScenarioData, tech: Age2TechData) -> bool:
        if self.is_bonus_tech(scenario, tech):
            return self._starts_with_bonus_tech(scenario, tech)
        if tech.age >= scenario.vanilla_age:
            return False
        if not self.withheld_at_start(tech):
            return True
        return not self.includes(tech) and not self._ages.dark_start

    def _starts_with_bonus_tech(self, scenario: Age2ScenarioData, tech: Age2TechData) -> bool:
        if self._ages.starts_before(scenario, tech.age):
            return False
        if tech.age < scenario.vanilla_age:
            return True
        return self._existing_techs_mode != ExistingTechs.option_vanilla
    
    def in_mode(self, tech: Age2TechData) -> bool:
        """Techsanity. Units and Generic are disjoint halves of All."""
        wanted = MODE_TO_OPTION[self._techsanity]
        return wanted is None or wanted in tech.tech_options


    def is_unique_shuffled(self, tech: Age2TechData) -> bool:
        """Shuffle Unique Techs. A shared technology is never held back by it."""
        if TechOption.unique not in tech.tech_options:
            return True
        return self._shuffle_uniques != ShuffleUniqueTechs.option_unshuffled


    def withheld_at_start(self, tech: Age2TechData) -> bool:
        if self._caveman and TechOption.units in tech.tech_options:
            return True
        if self._existing_techs_mode == ExistingTechs.option_find_items:
            return True
        if self._existing_techs_mode == ExistingTechs.option_start_in_dark_age:
            return True
        return (self._existing_techs_mode == ExistingTechs.option_only_find_units
                and TechOption.units in tech.tech_options)


    def reachable(self, tech: Age2TechData) -> bool:
        """Existing Techs. A scenario auto-researches everything below the age it
        starts in, so unless this mode withholds it, a technology no scenario starts
        below is granted on load and never becomes a location the game can check."""
        if self.withheld_at_start(tech):
            return True
        return self._ages.earliest <= tech.age


    def includes(self, tech: Age2TechData) -> bool:
        """Whether this technology is one of the seed's locations."""
        if self._techsanity == Techsanity.option_none:
            return False
        if tech not in self._researchable:
            return False
        return (self.in_mode(tech) and self.is_unique_shuffled(tech)
                and self.reachable(tech))


    def by_building(self, building: Age2BuildingData) -> list[Age2TechData]:
        """The seed's tech locations this building researches. A technology whose
        research building is a unique replacement is listed under both, so it is
        placed only in the standard building it names first."""
        return [tech for tech in BUILDING_TO_TECHS[building]
                if building in tech.buildings and self.includes(tech)]

    @cached_property
    def _hosting(self) -> dict[Age2TechData, Age2BuildingData]:
        """Which building's region holds each technology's location.

        A technology researched at two buildings gets one location, in the first building that
        names it; the second reaches it by a ruleless entrance. Buildings are walked in enum
        order, and one nobody in this seed builds has no region to host anything.
        """
        hosts: dict[Age2TechData, Age2BuildingData] = {}
        for building in Age2BuildingData:
            if not self._civs.builds(building):
                continue
            for tech in self.by_building(building):
                hosts.setdefault(tech, building)
        return hosts

    @property
    def shuffled(self) -> list[Age2TechData]:
        """The seed's tech locations, in the order the regions are built."""
        return list(self._hosting)

    def host_building(self, tech: Age2TechData) -> Age2BuildingData:
        return self._hosting[tech]
