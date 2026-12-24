from __future__ import annotations

from typing import TYPE_CHECKING

from ..regions.UnitRegions import UnitEntrance, UnitEntranceKind

if TYPE_CHECKING:
    from rule_builder.rules import Rule

    from ..locations.VillagerJobs import Age2VillagerJobData
    from .Rules import Rules


class UnitRules:

    def __init__(self, rules: Rules) -> None:
        self.rules = rules
        self.world = rules.world
        self.logic = rules.logic

    def set_rules(self) -> None:
        for entrance in self.world.multiworld.get_entrances(self.world.player):
            if isinstance(entrance, UnitEntrance):
                rule = self.rule_for(entrance)
                if rule is not None:
                    self.world.set_rule(entrance, rule)
        for job in self.world.pool.units.jobs:
            self.world.set_rule(self.world.get_location(job.location_name), self.location_rule(job))

    def rule_for(self, entrance: UnitEntrance) -> Rule | None:
        if entrance.kind in (UnitEntranceKind.tier, UnitEntranceKind.caveman):
            return None
        raise ValueError(f"{entrance.name} is of no known kind: {entrance.kind}")

    def location_rule(self, job: Age2VillagerJobData) -> Rule:
        return self.logic.units.can_do_job_anywhere(job)
