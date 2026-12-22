from __future__ import annotations

from typing import TYPE_CHECKING

from ...locations.Buildings import Age2BuildingData, BuildingOption
from ...locations.Scenarios import Age2ScenarioData
from ...locations.Techs import BUILDING_TO_TECHS
from ...locations.connections.UnitBuildings import BUILDING_TO_UNITS

if TYPE_CHECKING:
    from ...Options import Age2Options
    from .CivilizationPool import CivilizationPool


class BuildingPool:
    def __init__(self, options: 'Age2Options', civs: 'CivilizationPool') -> None:
        self._shuffle_buildings = options.shuffle_buildings
        self._civs = civs

    @property
    def shuffled(self) -> list[Age2BuildingData]:
        return [building for building in Age2BuildingData if self._is_shuffled(building)]

    @property
    def locations(self) -> list[Age2BuildingData]:
        return self.shuffled

    def can_stand(self, scenario: Age2ScenarioData, building: Age2BuildingData) -> bool:
        if building in scenario.starting_buildings:
            return True
        return (self._civs.civilization(scenario).builds(building)
                and building not in scenario.excluded_buildings
                and not scenario.fixed_force
                and building.age <= scenario.max_age)

    def hosts_locations(self, building: Age2BuildingData) -> bool:
        return (self._civs.builds(building)
                and bool(BUILDING_TO_TECHS[building] or BUILDING_TO_UNITS.get(building)))

    def _is_shuffled(self, building: Age2BuildingData) -> bool:
        if not self._civs.builds(building):
            return False   # nobody in this seed puts it up
        if BuildingOption.all in self._shuffle_buildings:
            return True
        if building.item.item_name in self._shuffle_buildings:
            return True    # named outright, which outranks the Unique gate
        if (BuildingOption.unique in building.building_options
                and BuildingOption.unique not in self._shuffle_buildings):
            return False   # uniques are out altogether, whatever their other category says
        return any(option in building.building_options for option in self._categories)

    @property
    def _categories(self) -> list[str]:
        return [option for option in self._shuffle_buildings if option != BuildingOption.unique]
