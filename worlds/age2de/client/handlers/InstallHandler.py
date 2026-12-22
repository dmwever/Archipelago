import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from .FolderHandler import FolderHandler

from ...generation import Identity, SlotData
from ...generation.pools.CivilizationPool import CivilizationPool
from ...items.Items import Age2ItemData
from ...Options import ExistingTechs, ScenarioBranching, Techsanity, Unitsanity
from ...campaign import CampaignWriter, ScenarioParser
from ...campaign.CampaignReader import Campaign
from ...generation import Identity, SlotData
from ...locations.Ages import Age2AgeData
from ...locations.Campaigns import Age2CampaignData
from ...locations.Civilizations import Age2CivData
from ...locations.Locations import (TYPE_TO_LOCATIONS, Age2LocationType,
                                   Age2ScenarioLocationData)
from ...locations.Scenarios import Age2ScenarioData
from ...locations.FillerLocations import Age2FillerLocationData
from ...locations.Techs import Age2TechData
from ...locations.UnitLines import Age2UnitLineData
from ...locations.Units import Age2UnitData
from ...locations.UnitLocations import UnitLocation, unit_location
from ...locations.Scenarios import CAMPAIGN_TO_SCENARIOS
from .FolderHandler import FolderHandler
from .install.FillerData import FillerData
from .install.TechData import TechData
from .install.UnitData import UnitData

logger = logging.getLogger("Client")

CAMPAIGN_SUBPATH = "resources/_common/campaign"
SCENARIO_SUBPATH = "resources/_common/scenario"
XS_SUBPATH = "resources/_common/xs"
SLOT_DATA_FILE = "SlotData.xs"
TECH_DATA_FILE = "TechData.xs"
UNIT_DATA_FILE = "UnitData.xs"
FILLER_DATA_FILE = "FillerData.xs"

class InstallError(Exception):
    pass

@dataclass
class IncludedCampaign:
    data: Age2CampaignData
    display_name: str
    write_name: str

class InstallHandler(FolderHandler):
    _user_folder: str = ''
    _tag: str = ''
    _player_slot: int = -1

    def __init__(self):
        self._included_campaigns: list[IncludedCampaign] = []
        self._slot_data: dict = {}
        self._scenarios: list[Age2ScenarioData] = []
        self._civs: list[Age2CivData] = []
        self._techs: list[Age2TechData] = []
        self._fillers: list[Age2FillerLocationData] = []
        self._unit_places: list[UnitLocation] = []
        self._disabled_triggers: dict[Age2ScenarioData, list[Age2ScenarioLocationData]] = {}
        self._parsed = 0
        self._to_parse = 0
        self.installing = False
        self.report: Callable[[str], None] = logger.info
        super().__init__()

    def setup(self, campaigns: list[Age2CampaignData], slot: int, tag: str, player_name: str,
              slot_data: dict = None, location_ids: Iterable[int] = ()):
        self._included_campaigns = [
            IncludedCampaign(
                data=cpn,
                display_name=Identity.file_stem(cpn.file_stem, tag, player_name),
                write_name=Identity.campaign_file_name(cpn.file_stem, tag, player_name),
            )
            for cpn in campaigns
        ]
        self._player_slot = slot
        self._tag = tag
        self._slot_data = dict(slot_data or {})
        self._scenarios = [scenario for campaign in campaigns
                           for scenario in CAMPAIGN_TO_SCENARIOS[campaign]]
        self._civs = CivilizationPool(self._scenarios).included
        self._techs = [Age2TechData(id) for id in location_ids
                                if id in Age2TechData]
        self._unit_places = [place for place in map(unit_location, location_ids)
                             if place is not None]
        self._fillers = [Age2FillerLocationData(id) for id in location_ids
                                if id in Age2FillerLocationData]
        self._disabled_triggers = self.branching_triggers()

    def branching_triggers(self) -> dict[Age2ScenarioData, list[Age2ScenarioLocationData]]:
        if ScenarioBranching.internal_name not in self._slot_data:
            return {}

        excluded_locations: list[Age2ScenarioLocationData]
        if int(self._slot_data[ScenarioBranching.internal_name]) == ScenarioBranching.option_all:
            excluded_locations = TYPE_TO_LOCATIONS[Age2LocationType.OBJECTIVE_BRANCHING_ANY]
        else:
            excluded_locations = TYPE_TO_LOCATIONS[Age2LocationType.OBJECTIVE_BRANCHING_ALL]

        triggers: dict[Age2ScenarioData, list[Age2ScenarioLocationData]] = {}
        for location in excluded_locations:
            if location.scenario in self._scenarios:
                triggers.setdefault(location.scenario, []).append(location)
        return triggers

    def campaign_dir(self) -> Path:
        return Path(self._user_folder, CAMPAIGN_SUBPATH)

    def scenario_dir(self) -> Path:
        return Path(self._user_folder, SCENARIO_SUBPATH)

    def xs_dir(self) -> Path:
        return Path(self._user_folder, XS_SUBPATH)

    def slot_data_path(self) -> Path:
        return self.xs_dir() / SLOT_DATA_FILE

    def tech_data_path(self) -> Path:
        return self.xs_dir() / TECH_DATA_FILE

    def unit_data_path(self) -> Path:
        return self.xs_dir() / UNIT_DATA_FILE

    def filler_data_path(self) -> Path:
        return self.xs_dir() / FILLER_DATA_FILE

    def options(self) -> dict[str, int]:
        return SlotData.options(self._slot_data)

    def scenario_needs_age_up(self) -> bool:
        options = self.options()
        if options[SlotData.US_CAVEMAN]:
            return True
        return (options[SlotData.TS_MODE] != Techsanity.option_none
                and TechData.rebases(options[SlotData.TS_EXISTING]))

    def grant_age(self) -> Age2AgeData:
        """The deepest age an installed scenario starts in, or None if none was rebased."""
        if not self.scenario_needs_age_up():
            return None
        if self.options()[SlotData.TS_EXISTING] == ExistingTechs.option_start_in_dark_age:
            return None
        ages = [scenario.vanilla_age for scenario in self._scenarios]
        return max(ages) if ages else None

    def scenario_path(self, scenario: Age2ScenarioData) -> Path:
        return self.scenario_dir() / f"{scenario.file_stem}.aoe2scenario"

    def scenario_paths(self, campaign: IncludedCampaign) -> list[Path]:
        return [self.scenario_path(scenario)
                for scenario in CAMPAIGN_TO_SCENARIOS[campaign.data]]

    def install_path(self, campaign: IncludedCampaign) -> Path:
        return self.campaign_dir() / campaign.write_name

    def install(self, full: bool = False) -> list[Path]:
        if not self._user_folder:
            raise InstallError("No Age2 user folder is set.")

        missing = [path for campaign in self._included_campaigns
                   for path in self.scenario_paths(campaign) if not path.is_file()]
        if missing:
            raise InstallError(
                "Could not find " + ", ".join(path.name for path in missing) +
                f" in {self.scenario_dir()}. Install the Ageipelago files into your "
                "Age2 user folder first.")

        if not self.xs_dir().is_dir():
            raise InstallError(
                f"Could not find {self.xs_dir()}. Install the Ageipelago files into your "
                "Age2 user folder first.")

        rebuild = [campaign for campaign in self._included_campaigns
                   if full or not self.install_path(campaign).is_file()]
        for campaign in self._included_campaigns:
            if campaign not in rebuild:
                self.report(f"{campaign.display_name} is already installed for this seed.")

        stems = {data.file_stem for campaign in rebuild
                 for data in CAMPAIGN_TO_SCENARIOS[campaign.data]}
        self._parsed = 0
        self._to_parse = sum(1 for data in self._scenarios
                             if data.file_stem in stems and self.steps_for(data))
        written = [self._install_campaign(campaign) for campaign in rebuild]
        written.append(self._write_slot_data())
        written.append(self._write_tech_data())
        written.append(self._write_unit_data())
        written.append(self._write_filler_data())
        return written

    def scenario_data(self, file_name: str) -> Age2ScenarioData:
        stem = Path(file_name).stem
        return next((data for data in self._scenarios if data.file_stem == stem), None)

    def steps_for(self, data: Age2ScenarioData) -> list[ScenarioParser.Step]:
        """The edits this seed needs in this scenario, in one pass over it."""
        steps = []
        if (self.scenario_needs_age_up() and data is not None
                and data.vanilla_age > Age2AgeData.DARK):
            steps.append(ScenarioParser.rebase_to_dark)
        if data is not None and data in self._disabled_triggers:
            steps.append(ScenarioParser.disable_triggers(self._disabled_triggers[data]))
        return steps

    def _install_campaign(self, included: IncludedCampaign) -> Path:
        campaign = Campaign.from_scenarios(included.display_name, [
            (path.name, path.read_bytes()) for path in self.scenario_paths(included)])
        for scenario in campaign.scenarios:
            data = self.scenario_data(scenario.file_name)
            steps = self.steps_for(data)
            name = data.scenario_name if data else Path(scenario.file_name).stem
            scenario.body = ScenarioParser.apply(
                scenario.body, steps, name, (self._parsed, self._to_parse), self.report)
            if steps:
                self._parsed += 1
        target = self.install_path(included)
        CampaignWriter.write(campaign, target, included.display_name)
        return target

    def _write_slot_data(self) -> Path:
        target = self.slot_data_path()
        target.write_text(
            SlotData.render(SlotData.slot_fields(self._player_slot, self._tag, self._slot_data)),
            encoding="utf-8")
        return target

    def _write_unit_data(self) -> Path:
        target = self.unit_data_path()
        options = self.options()
        if options[SlotData.US_MODE] == Unitsanity.option_none:
            target.write_text(UnitData().render(), encoding="utf-8")
            return target
        data = UnitData(self._unit_places, self._civs, options[SlotData.US_MODE],
                        options[SlotData.US_ITEMS], self._tag, options[SlotData.TS_MODE],
                        bool(options[SlotData.US_CAVEMAN]), self._techs)
        target.write_text(data.render(), encoding="utf-8")
        return target

    def _write_filler_data(self) -> Path:
        target = self.filler_data_path()
        if not self._fillers:
            target.write_text(FillerData().render(), encoding="utf-8")
            return target
        target.write_text(FillerData(self._fillers, self._tag).render(), encoding="utf-8")
        return target

    def _write_tech_data(self) -> Path:
        target = self.tech_data_path()
        if self.options()[SlotData.TS_MODE] == Techsanity.option_none:
            target.write_text(TechData().render(), encoding="utf-8")
            return target
        data = TechData(self._techs, self.grant_age(), self._civs, self._tag)
        target.write_text(data.render(), encoding="utf-8")
        return target
