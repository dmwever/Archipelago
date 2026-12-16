from ..items.Items import (
    SCENARIO_TO_ITEMS,
    TRAP_NAMES,
    Age2ItemData,
    Building,
    Tech,
    UnitBuilding,
    UnitLine,
    UnitUpgrade,
    VillagerProfession,
)
from .Ages import SHUFFLED_AGES, Age2AgeData
from .Buildings import Age2BuildingData
from .Civilizations import Age2CivData
from .Locations import SCENARIO_TO_SCENARIO_LOCATIONS
from .Scenarios import Age2ScenarioData
from .Techs import Age2TechData
from .UnitLines import Age2UnitLineData
from .Units import Age2UnitData
from .VillagerJobs import Age2VillagerJobData
from .connections.CivilizationTechs import CIV_TO_TECHS
from .connections.CivilizationUnits import CIV_TO_UNITS
from .connections.UnitLineUnits import LINE_TO_UNITS

type Groups = dict[str, set[str]]

TECH_GROUP = "Tech"
UNIT_GROUP = "Unit"
BUILDING_GROUP = "Building"

ITEM_GROUP_OF_TYPE: dict[type, str] = {
    Tech: TECH_GROUP,
    UnitLine: UNIT_GROUP,
    UnitUpgrade: UNIT_GROUP,
    UnitBuilding: UNIT_GROUP,
    VillagerProfession: UNIT_GROUP,
    Building: BUILDING_GROUP,
}


def age_group(age: Age2AgeData) -> str:
    return f"{age.item.item_name} Unlocks"


def scenario_groups(scenario: Age2ScenarioData) -> tuple[str, str]:
    return f"{scenario.campaign.short_name} {scenario.chapter}", scenario.scenario_name


def trained_lines(civ: Age2CivData) -> list[Age2UnitLineData]:
    trained = set(CIV_TO_UNITS[civ])
    return [line for line, units in LINE_TO_UNITS.items() if trained & set(units)]


def _add(groups: Groups, name: str, members) -> None:
    members = set(members)
    if members:
        groups.setdefault(name, set()).update(members)


def _item_groups() -> Groups:
    groups: Groups = {"Traps": set(TRAP_NAMES)}
    unlocks = [item for item in Age2ItemData if item.type_data in ITEM_GROUP_OF_TYPE]

    for scenario in Age2ScenarioData:
        names = [item.item_name for item in SCENARIO_TO_ITEMS[scenario]]
        _add(groups, scenario.campaign.campaign_name, names)
        for group in scenario_groups(scenario):
            _add(groups, group, names)

    for group in (TECH_GROUP, UNIT_GROUP, BUILDING_GROUP):
        _add(groups, group, (item.item_name for item in unlocks
                             if ITEM_GROUP_OF_TYPE[item.type_data] == group))

    for age in SHUFFLED_AGES:
        _add(groups, age_group(age), (item.item_name for item in unlocks
                                      if getattr(item.type, "age", None) is age))

    for civ in Age2CivData:
        _add(groups, civ.campaign_name, [tech.item.item_name for tech in CIV_TO_TECHS[civ]]
             + [line.item.item_name for line in trained_lines(civ)])
    return groups


def _location_groups() -> Groups:
    groups: Groups = {}

    for scenario in Age2ScenarioData:
        names = [location.global_name() for location in SCENARIO_TO_SCENARIO_LOCATIONS[scenario]]
        _add(groups, scenario.campaign.campaign_name, names)
        for group in scenario_groups(scenario):
            _add(groups, group, names)

    _add(groups, TECH_GROUP, (tech.location_name for tech in Age2TechData))
    _add(groups, UNIT_GROUP, [unit.location_name for unit in Age2UnitData]
         + [line.location_name for line in Age2UnitLineData]
         + [job.location_name for job in Age2VillagerJobData])
    _add(groups, BUILDING_GROUP, (building.location_name for building in Age2BuildingData))

    for age in SHUFFLED_AGES:
        _add(groups, age_group(age),
             [tech.location_name for tech in Age2TechData if tech.age is age]
             + [unit.location_name for unit in Age2UnitData if unit.age is age]
             + [line.location_name for line in Age2UnitLineData if line.head.age is age]
             + [building.location_name for building in Age2BuildingData if building.age is age])

    for civ in Age2CivData:
        _add(groups, civ.campaign_name, [tech.location_name for tech in CIV_TO_TECHS[civ]]
             + [unit.location_name for unit in CIV_TO_UNITS[civ]]
             + [line.location_name for line in trained_lines(civ)])
    return groups


ITEM_NAME_GROUPS: Groups = _item_groups()
LOCATION_NAME_GROUPS: Groups = _location_groups()
