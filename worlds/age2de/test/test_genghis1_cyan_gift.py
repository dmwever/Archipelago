import unittest

from ..AoE2ScenarioParser.datasets.conditions import ConditionId
from ..AoE2ScenarioParser.datasets.effects import EffectId
from ..AoE2ScenarioParser.datasets.techs import TechInfo
from ..AoE2ScenarioParser.datasets.trigger_lists import Comparison
from ..AoE2ScenarioParser.datasets.units import UnitInfo
from .test_checked_triggers_clear import AGEIPELAGO, SEPARATORS, displayed, scenario

STEM = "AP_Genghis_1"
VANILLA_JOIN = "[Obj] [D1] Player 6 joins"
CHEMISTRY_MESSAGE = "[D1] Chemnistry"
CYAN_TASK_DONE_VARIABLE = 7
PLAYER_1 = 1
AI_PLAYERS = {3, 4, 6, 8}
CHEMISTRY = TechInfo.CHEMISTRY.ID
CAVALRY_ARCHER = UnitInfo.CAVALRY_ARCHER.ID
MANGUDAI = UnitInfo.MANGUDAI.ID


def triggers():
    return scenario(STEM).trigger_manager.triggers


def trigger_named(name: str):
    matches = [trigger for trigger in triggers() if trigger.name == name]
    assert len(matches) == 1, f"{len(matches)} triggers named {name!r}"
    return matches[0]


def displayed_effects(trigger) -> list:
    return [trigger.effects[index] for index in trigger.effect_order]


def is_chemistry(effect) -> bool:
    return effect.effect_type == EffectId.RESEARCH_TECHNOLOGY and effect.technology == CHEMISTRY


def is_player_1_attack_bonus(effect) -> bool:
    return effect.effect_type == EffectId.CHANGE_OBJECT_ATTACK and effect.source_player == PLAYER_1


def chemistry_researchers(trigger) -> list[int]:
    return [effect.source_player for effect in trigger.effects if is_chemistry(effect)]


def player_1_attack_bonuses(trigger) -> list[int]:
    return [effect.object_list_unit_id for effect in trigger.effects
            if is_player_1_attack_bonus(effect)]


def waits_for_the_uighurs_and_the_task(trigger) -> bool:
    conditions = displayed(trigger)
    asks_for_cyan_force = any(condition.condition_type == ConditionId.SCRIPT_CALL
                              and condition.xs_function.strip().rstrip("\x00")
                              == "HasGenghis1CyanForce();"
                              for condition in conditions)
    task_done = any(condition.condition_type == ConditionId.VARIABLE_VALUE
                    and condition.variable == CYAN_TASK_DONE_VARIABLE
                    and condition.comparison == Comparison.EQUAL
                    and condition.quantity == 1
                    for condition in conditions)
    has_separator = any(condition.condition_type in SEPARATORS for condition in conditions)
    return asks_for_cyan_force and task_done and not has_separator


@unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
class TestCyanGiftWaitsForTheUighurs(unittest.TestCase):

    def test_the_vanilla_join_gives_player_1_nothing(self):
        join = trigger_named(VANILLA_JOIN)
        self.assertNotIn(PLAYER_1, chemistry_researchers(join))
        self.assertEqual([], player_1_attack_bonuses(join))

    def test_the_ai_players_keep_their_chemistry(self):
        self.assertLessEqual(AI_PLAYERS, set(chemistry_researchers(trigger_named(VANILLA_JOIN))))

    def test_player_1_gets_the_gift_with_the_uighurs_and_the_task(self):
        gifts = [trigger for trigger in triggers()
                 if PLAYER_1 in chemistry_researchers(trigger)
                 or player_1_attack_bonuses(trigger)]
        self.assertEqual(1, len(gifts), [trigger.name for trigger in gifts])
        gift = gifts[0]
        self.assertEqual([PLAYER_1], chemistry_researchers(gift))
        self.assertEqual(sorted([CAVALRY_ARCHER, MANGUDAI]), sorted(player_1_attack_bonuses(gift)))
        self.assertTrue(gift.enabled, gift.name)
        self.assertTrue(waits_for_the_uighurs_and_the_task(gift), gift.name)

    def test_the_chemistry_message_waits_for_the_uighurs_too(self):
        [message] = [index for index, trigger in enumerate(triggers())
                     if trigger.name == CHEMISTRY_MESSAGE]
        activators = [trigger.name for trigger in triggers()
                      if any(effect.effect_type == EffectId.ACTIVATE_TRIGGER
                             and effect.trigger_id == message
                             for effect in trigger.effects)]
        self.assertEqual(["AP Give Cyan Tribe"], activators)

    def test_the_attack_bonus_lands_before_the_uighurs_change_hands(self):
        kinds = ["handover" if effect.effect_type == EffectId.CHANGE_OWNERSHIP
                 else "bonus" if is_player_1_attack_bonus(effect)
                 else "other"
                 for effect in displayed_effects(trigger_named("AP Give Cyan Tribe"))]
        self.assertIn("handover", kinds)
        self.assertLess(max(i for i, kind in enumerate(kinds) if kind == "bonus"),
                        kinds.index("handover"))
