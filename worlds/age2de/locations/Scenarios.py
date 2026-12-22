
import enum
from typing import TYPE_CHECKING

from .Ages import Age2AgeData
from .Campaigns import Age2CampaignData
from .Civilizations import Age2CivData
from .EscortUnits import Age2EscortUnitData
from .Heroes import Age2HeroData
from .Units import Age2UnitData
type ScenarioUnit = Age2UnitData | Age2HeroData | Age2EscortUnitData

if TYPE_CHECKING:
    from ..rules.ScenarioRules import ScenarioRules
    from ..logic.ScenarioLogic import ScenarioStartingState
    from .Players import Age2PlayerData
    from .connections.ScenarioResources import (ScenarioResourceCount,
                                                ScenarioResourceDemand, Tier)

class Age2ScenarioData(enum.IntEnum):
    def __new__(cls, name: str, file_stem: str, xsdat_write_name: str, campaign: Age2CampaignData, chapter: int, civ: Age2CivData,
                vanilla_age: Age2AgeData, max_age: Age2AgeData, fixed_force: bool):
        value = campaign.value * 100 + chapter
        obj = int.__new__(cls, value)
        obj._value_ = value
        return obj

    def __init__(
        self, name: str, file_stem: str, xsdat_write_name: str, campaign: Age2CampaignData, chapter: int, civ: Age2CivData,
        vanilla_age: Age2AgeData, max_age: Age2AgeData, fixed_force: bool
    ) -> None:
        self.id = self.value
        self.scenario_name = name
        self.file_stem = file_stem
        self.xsdat_write_name = xsdat_write_name
        self.campaign = campaign
        self.chapter = chapter
        self.civ = civ
        self.vanilla_age = vanilla_age
        self.max_age = max_age
        """The last age the scenario can reach."""
        self.fixed_force = fixed_force
        """Fought with what it hands you: no base, no economy and no age to advance to."""
        self.rules: 'ScenarioRules' = None
        self.logic: 'ScenarioStartingState' = None
        self.startup_units: list[ScenarioUnit] = []
        self.trigger_units: list[ScenarioUnit] = []
        self.trigger_techs: list['Age2TechData'] = []
        self.starting_buildings: list['Age2BuildingData'] = []
        self.caveman_exempt_units: list['Age2UnitData'] = []
        self.excluded_buildings: list['Age2BuildingData'] = []
        self.excluded_units: list['Age2UnitData'] = []
        self.excluded_techs: list['Age2TechData'] = []
        self.has_water_access: bool = True
        self.resources: dict['Tier', 'ScenarioResourceCount'] = {}
        self.demand: 'ScenarioResourceDemand' = None
        self.players: list['Age2PlayerData'] = []
        """Its allies and enemies, from connections/ScenarioPlayers."""
    
    AP_ATTILA_1 =           "The Scourge of God", "AP_Attila_1", "ATT1.xsdat", Age2CampaignData.ATTILA, 1, Age2CivData.HUNS, Age2AgeData.DARK, Age2AgeData.CASTLE, False
    AP_ATTILA_2 =               "The Great Ride", "AP_Attila_2", "ATT2.xsdat", Age2CampaignData.ATTILA, 2, Age2CivData.HUNS, Age2AgeData.CASTLE, Age2AgeData.CASTLE, False
    AP_ATTILA_3 =  "The Walls of Constantinople", "AP_Attila_3", "ATT3.xsdat", Age2CampaignData.ATTILA, 3, Age2CivData.HUNS, Age2AgeData.CASTLE, Age2AgeData.CASTLE, False
    AP_ATTILA_4 =        "A Barbarian Betrothal", "AP_Attila_4", "ATT4.xsdat", Age2CampaignData.ATTILA, 4, Age2CivData.HUNS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, False
    AP_ATTILA_5 =        "The Catalunian Fields", "AP_Attila_5", "ATT5.xsdat", Age2CampaignData.ATTILA, 5, Age2CivData.HUNS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, False
    AP_ATTILA_6 =             "The Fall of Rome", "AP_Attila_6", "ATT6.xsdat", Age2CampaignData.ATTILA, 6, Age2CivData.HUNS, Age2AgeData.IMPERIAL, Age2AgeData.IMPERIAL, False
    
    AP_JOAN_1 =          "An Unlikely Messiah", "AP_Joan_1", "JOAN1.xsdat", Age2CampaignData.JOAN, 1, Age2CivData.FRANKS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, True
    AP_JOAN_2 =          "The Maid of Orleans", "AP_Joan_2", "JOAN2.xsdat", Age2CampaignData.JOAN, 2, Age2CivData.FRANKS, Age2AgeData.FEUDAL, Age2AgeData.CASTLE, False
    AP_JOAN_3 =   "The Cleansing of the Loire", "AP_Joan_3", "JOAN3.xsdat", Age2CampaignData.JOAN, 3, Age2CivData.FRANKS, Age2AgeData.FEUDAL, Age2AgeData.CASTLE, False
    AP_JOAN_4 =                   "The Rising", "AP_Joan_4", "JOAN4.xsdat", Age2CampaignData.JOAN, 4, Age2CivData.FRANKS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, False
    AP_JOAN_5 =           "The Siege of Paris", "AP_Joan_5", "JOAN5.xsdat", Age2CampaignData.JOAN, 5, Age2CivData.FRANKS, Age2AgeData.IMPERIAL, Age2AgeData.IMPERIAL, True
    AP_JOAN_6 =             "A Perfect Martyr", "AP_Joan_6", "JOAN6.xsdat", Age2CampaignData.JOAN, 6, Age2CivData.FRANKS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, False

    # Ages read from the scenarios themselves (player 1's starting age), not from the wiki.
    AP_GENGHIS_1 =                   "Crucible", "AP_Genghis_1", "GEN1.xsdat", Age2CampaignData.GENGHIS, 1, Age2CivData.MONGOLS, Age2AgeData.DARK, Age2AgeData.IMPERIAL, True
    AP_GENGHIS_2 =          "A Life of Revenge", "AP_Genghis_2", "GEN2.xsdat", Age2CampaignData.GENGHIS, 2, Age2CivData.MONGOLS, Age2AgeData.DARK, Age2AgeData.CASTLE, False
    AP_GENGHIS_3 =                 "Into China", "AP_Genghis_3", "GEN3.xsdat", Age2CampaignData.GENGHIS, 3, Age2CivData.MONGOLS, Age2AgeData.FEUDAL, Age2AgeData.IMPERIAL, False
    AP_GENGHIS_4 =       "The Horde Rides West", "AP_Genghis_4", "GEN4.xsdat", Age2CampaignData.GENGHIS, 4, Age2CivData.MONGOLS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, False
    AP_GENGHIS_5 =                "The Promise", "AP_Genghis_5", "GEN5.xsdat", Age2CampaignData.GENGHIS, 5, Age2CivData.MONGOLS, Age2AgeData.CASTLE, Age2AgeData.IMPERIAL, False
    AP_GENGHIS_6 =              "Pax Mongolica", "AP_Genghis_6", "GEN6.xsdat", Age2CampaignData.GENGHIS, 6, Age2CivData.MONGOLS, Age2AgeData.IMPERIAL, Age2AgeData.IMPERIAL, False

scenario_from_id = {_scenario.id: _scenario for _scenario in Age2ScenarioData}
scenario_names: list[Age2ScenarioData] = [scn.scenario_name for scn in Age2ScenarioData]
CAMPAIGN_TO_SCENARIOS: dict[Age2CampaignData, list[Age2ScenarioData]] = {_campaign: [] for _campaign in Age2CampaignData}
for _scenario in Age2ScenarioData:
    CAMPAIGN_TO_SCENARIOS[_scenario.campaign].append(_scenario)