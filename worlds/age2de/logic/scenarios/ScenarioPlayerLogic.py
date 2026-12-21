from __future__ import annotations

from typing import TYPE_CHECKING

from rule_builder.rules import False_, Has, Or, Rule, True_

from ...Options import PartnerTrade
from ...locations.Buildings import Age2BuildingData
from ...locations.Players import Age2PlayerData, Side, TradeAccess

if TYPE_CHECKING:
    from ..ScenarioLogic import ScenarioLogic

class ScenarioPlayerLogic:
    """What P1 can do about the scenario's other players: defeat them, and trade with them."""

    def __init__(self, scenario: 'ScenarioLogic'):
        self.scenario = scenario
        self.logic = scenario.logic
        self.world = scenario.logic.world
        self._defeats: dict[Age2PlayerData, Rule] | None = None
        self._guards: dict[tuple[Age2PlayerData, Age2BuildingData], Rule] | None = None

    # -- defeat -------------------------------------------------------------------------------

    def defeats(self, player: Age2PlayerData) -> Rule:
        if self._defeats is None:
            self._defeats = self._build_defeats()
        return self._defeats[player]

    def _build_defeats(self) -> dict[Age2PlayerData, Rule]:
        players = self.scenario.scenario.players
        written = self.scenario.starting_state.defeat_rules(self.scenario)
        mismatched = [player.name for player in players
                      if player.defeatable != (player in written)]
        if mismatched:
            raise ValueError(f"{self.scenario.scenario.name}: defeatable in the players table "
                             f"disagrees with the defeat rules written for {mismatched}")
        defeats: dict[Age2PlayerData, Rule] = {}
        for player in players:
            if player in written:
                defeats[player] = self.scenario.named(
                    f"can defeat {player.player_name}", written[player])
            else:
                defeats[player] = False_()
        return defeats

    def has_defeated(self, player: Age2PlayerData) -> Rule:
        return Has(player.defeat_event(self.scenario.scenario.scenario_name))

    # -- guarding a trade route ---------------------------------------------------------------

    def guards(self, player: Age2PlayerData, building: Age2BuildingData) -> Rule:
        if self._guards is None:
            guard_rules = self.scenario.starting_state.trade_guard_rules(self.scenario)
            self._guards = {}
            for (owner, guarded), rule in guard_rules.items():
                self._guards[(owner, guarded)] = self.scenario.named(
                    f"can guard the route to {owner.name_as_owner} "
                    f"{guarded.building_name.lower()}", rule)
        return self._guards[(player, building)]

    def has_guarded(self, player: Age2PlayerData, building: Age2BuildingData) -> Rule:
        return Has(player.guard_event(self.scenario.scenario.scenario_name, building))

    # -- trade --------------------------------------------------------------------------------

    def can_reach_partner(self, building: Age2BuildingData) -> Rule:
        """A trade partner's market or dock, as far as the yaml lets the logic count on one."""
        partner_trade = self.world.options.partner_trade
        if partner_trade == PartnerTrade.option_none:
            return False_()
        gates = [
            self._partner_gate(player, building) for player in self.scenario.scenario.players
                if player.side is Side.ALLY
                    or partner_trade == PartnerTrade.option_allies_and_enemies
        ]
        gates = [gate for gate in gates if not isinstance(gate, False_)]
        if not gates:
            return False_()
        return Or(*gates)

    def _partner_gate(self, player: Age2PlayerData, building: Age2BuildingData) -> Rule:
        """What stands between P1 and this player's market or dock."""
        access = player.trade_access(building)
        if access is TradeAccess.OPEN:
            return True_()
        if access is TradeAccess.ONCE_DEFEATED:
            return self.has_defeated(player)
        if access is TradeAccess.GUARDED:
            return self.has_defeated(player) | self.has_guarded(player, building)
        return False_()
