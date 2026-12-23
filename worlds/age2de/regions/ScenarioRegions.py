from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Entrance, MultiWorld, Region

from ..locations import Locations
from ..locations.Campaigns import Age2CampaignData
from ..locations.Players import TRADE_BUILDINGS
from ..locations.Scenarios import Age2ScenarioData
from .scenarios.ScenarioAgeRegions import ScenarioAgeRegions
from .scenarios.ScenarioBuildingRegions import ScenarioBuildingRegions
from .scenarios.ScenarioResourceRegions import ScenarioResourceRegions

if TYPE_CHECKING:
    from .Regions import Regions


class ScenarioRegion(Region):
    def __init__(self, player: int, multiworld: MultiWorld, scenario: Age2ScenarioData) -> None:
        super().__init__(scenario.scenario_name, player, multiworld)
        self.scenario = scenario


class ScenarioEntranceKind:
    unlock_campaign = "unlock campaign"
    complete = "complete"


class ScenarioEntrance(Entrance):
    def __init__(self, player: int, name: str, parent: Region, scenario: Age2ScenarioData,
                 via: Age2CampaignData | Age2ScenarioData, kind: str) -> None:
        super().__init__(player, name, parent)
        self.scenario = scenario
        self.via = via
        self.kind = kind


class ScenarioRegions:
    def __init__(self, regions: Regions) -> None:
        self.regions = regions
        self.world = regions.world
        self.scenario_regions: dict[Age2ScenarioData, ScenarioRegion] = {}
        self.ages = ScenarioAgeRegions(regions)
        self.buildings = ScenarioBuildingRegions(regions)
        self.resources = ScenarioResourceRegions(regions)

    def create(self) -> None:
        for campaign in self.world.pool.campaigns.enabled:
            source: Region = self.regions.origin
            for scenario in self.world.pool.scenarios.in_campaign(campaign):
                source = self.create_scenario_region(scenario, source)
        self.ages.create()
        self.buildings.create()
        self.resources.create()

    def create_scenario_region(self, scenario: Age2ScenarioData, source: Region) -> ScenarioRegion:
        region = self.regions.add_scenario_region(scenario)
        if isinstance(source, ScenarioRegion):
            self.add_complete_entrance(source, region)
        else:
            self.add_unlock_campaign_entrance(source, region)
        self.scenario_regions[scenario] = region
        self._add_scenario_locations(region)
        self._add_victory_event(region)
        self._add_player_events(region)
        return region

    def add_unlock_campaign_entrance(self, source: Region, target: ScenarioRegion) -> None:
        entrance = ScenarioEntrance(self.world.player, target.name, source, target.scenario,
                                    target.scenario.campaign, ScenarioEntranceKind.unlock_campaign)
        self.regions.add_entrance(entrance, target)

    def add_complete_entrance(self, source: ScenarioRegion, target: ScenarioRegion) -> None:
        name = f"Complete {source.name}"
        entrance = ScenarioEntrance(self.world.player, name, source, target.scenario,
                                    source.scenario, ScenarioEntranceKind.complete)
        self.regions.add_entrance(entrance, target)

    def _add_player_events(self, region: ScenarioRegion) -> None:
        scenario = region.scenario
        for player in scenario.players:
            if player.defeatable:
                self.regions.add_event(region, player.defeat_event(scenario.scenario_name),
                                       show_in_spoiler=False)
            for building in TRADE_BUILDINGS:
                if self.world.options.partner_trade.needs_guard_event(player, building):
                    self.regions.add_event(region, player.guard_event(scenario.scenario_name, building),
                                           show_in_spoiler=False)

    def _add_victory_event(self, region: ScenarioRegion) -> None:
        if region.name in Locations.VICTORY_SCENARIO_LOCATIONS:
            self.regions.add_event(region, "Complete " + region.name, region.name + ": Unlock Next Scenario",
                                   show_in_spoiler=False)

    def _add_scenario_locations(self, region: ScenarioRegion) -> None:
        for location in Locations.REGION_TO_LOCATIONS.get(region.name, ()):
            if self.world.pool.scenarios.includes_location(location):
                self.regions.add_location(region, location.global_name(), location.id)
