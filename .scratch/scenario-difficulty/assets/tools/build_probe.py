"""Load the difficulty probe into the XsTesting rig for the ticket
"Verify Difficulty Level condition direction in game".

Edits <profile>/resources/_common/scenario/XsTesting.aoe2scenario in place (script name stays `Test`)
and writes <profile>/resources/_common/xs/Test.xs from ../probe/probe.xs with the tower unit ids filled in.
Play it with the editor's Test button; results land in <profile>/profile/default1.xsdat.
../probe/types.txt is the --types list for `kit xsdat decode`.

Trigger variable map (each probe sets its variable to 1; XS records value + first game second seen):
  0..11  Difficulty Level q = 4,3,2,1,0,-1; even = plain, odd = inverted
  12     AI Signal 5 (plain)        13  AI Signal 5 (inverted); P2's AI sends 5 at game-time 10
  14     unconditional trigger (first trigger pass marker)
  15     unconditional Research Technology Loom + Murder Holes for P1 (mirrors Attila 1 trigger 80)
Towers (P2-owned Watch Towers, XS sets U0..U2 to 50 HP in main):
  U0/U1/U2  Change Object HP +100 at t>=3 s, source P0 / P1 / P2 (P2 is the owner, the control)
  U3/U4/U5  Remove Object (object_state 2) at t>=3 s, source P0 / P1 / P2

Run from the Archipelago repo root: py -3 .scratch/scenario-difficulty/assets/tools/build_probe.py
Refuses to run twice on the same XsTesting (it would duplicate the probe).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "worlds" / "age2de"))
from AoE2ScenarioParser import settings  # noqa: E402

settings.PRINT_STATUS_UPDATES = False
settings.NOTIFY_UNKNOWN_BYTES = False
settings.ALLOW_OVERWRITING_SOURCE = True  # XsTesting is edited in place, no copy
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario  # noqa: E402
from AoE2ScenarioParser.datasets.players import PlayerId  # noqa: E402
from AoE2ScenarioParser.datasets.trigger_lists import DiplomacyState  # noqa: E402

PROFILE = pathlib.Path(r"C:/Users/dmwev/Games/Age of Empires 2 DE/76561199655318799/resources/_common")
SCENARIO = PROFILE / "scenario" / "XsTesting.aoe2scenario"
TEST_XS = PROFILE / "xs" / "Test.xs"
PROBE = pathlib.Path(__file__).resolve().parents[1] / "probe"
WATCH_TOWER = 79
LOOM, MURDER_HOLES = 22, 322
SET = 1  # Change Variable operation: Set

AI = """
(defrule (true) => (disable-self))
(defrule (game-time >= 10) => (set-signal 5) (disable-self))
"""

sc = AoE2DEScenario.from_file(str(SCENARIO))
pm, um, tm = sc.player_manager, sc.unit_manager, sc.trigger_manager
if any(t.name.startswith("Probe ") for t in tm.triggers):
    sys.exit("XsTesting already holds the probe")
assert sc.xs_manager.script_name == "Test", sc.xs_manager.script_name

p2 = pm.players[PlayerId.TWO]
p2.human = False
p2.set_custom_ai("DifficultyProbe.ai", AI)  # embedded AIs need the .ai suffix (cf. "Attila-scn1 player 2.ai")
pm.players[PlayerId.ONE].set_player_diplomacy(2, DiplomacyState.ALLY)
p2.set_player_diplomacy(1, DiplomacyState.ALLY)

towers = [um.add_unit(PlayerId.TWO, WATCH_TOWER, 40.5 + 3 * i, 25.5).reference_id for i in range(6)]


def setvar(trigger, var):
    trigger.new_effect.change_variable(quantity=1, operation=SET, variable=var)


for j, q in enumerate([4, 3, 2, 1, 0, -1]):
    for inv in (0, 1):
        t = tm.add_trigger(f"Probe difficulty q={q}{' inverted' if inv else ''}")
        t.new_condition.difficulty_level(quantity=q, inverted=inv)
        setvar(t, 2 * j + inv)

for var, inv in ((12, 0), (13, 1)):
    t = tm.add_trigger(f"Probe AI signal 5{' inverted' if inv else ''}")
    t.new_condition.ai_signal(ai_signal=5, inverted=inv)
    setvar(t, var)

t = tm.add_trigger("Probe first pass")
setvar(t, 14)

# Mirrors AP_Attila_1 trigger 80: no force flag set.
t = tm.add_trigger("Probe research Loom + Murder Holes")
t.new_effect.research_technology(source_player=1, technology=LOOM)
t.new_effect.research_technology(source_player=1, technology=MURDER_HOLES)
setvar(t, 15)

# Mirrors AP_Attila_1 trigger 80 Change Object HP (q 100, operation unset) and Remove Object (state 2).
t = tm.add_trigger("Probe foreign-owned selected objects")
t.new_condition.timer(timer=3)
for i, src in enumerate((0, 1, 2)):
    t.new_effect.change_object_hp(quantity=100, source_player=src, selected_object_ids=[towers[i]])
for i, src in enumerate((0, 1, 2)):
    t.new_effect.remove_object(source_player=src, selected_object_ids=[towers[3 + i]], object_state=2)

sc.write_to_file(str(SCENARIO))

xs = (PROBE / "probe.xs").read_text(encoding="utf-8")
for i, uid in enumerate(towers):
    xs = re.sub(rf"const int U{i} = -?\d+;", f"const int U{i} = {uid};", xs)
TEST_XS.write_text(xs, encoding="utf-8")

types = ["int"] * 7 + ["float"] + ["int"] * 6 + ["float"] + ["int", "int"] * 16 + ["int", "int", "float"] * 6 + ["int"]
(PROBE / "types.txt").write_text(",".join(types), encoding="utf-8")
print("towers", towers)
