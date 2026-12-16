# Verify Difficulty Level condition direction in game

Type: task
Status: resolved
Blocked by:

## Question

Is the Difficulty Level trigger condition (id 19) with `quantity` N true when the game is at level
N *or easier* (numeric level ≥ N), as the scenario authors' trigger names imply, or N *or harder*,
or exactly N? And how does `inverted` combine with it? See
[Audit difficulty-conditional triggers](02-audit-difficulty-triggers.md): Attila 4's
Moderate/Hard triggers only work under "N or easier", while Genghis 6 "Additional Siege Onagers"
then fires only on extreme.

Two more engine behaviours from the same audit, checked in the same scenario:

- **Inverted AI Signal at game start.** Does an AI Signal condition with `inverted` = 1 fire in
  the first trigger pass, before the AI has run and sent anything? Genghis 4 "Not Easy Mode"
  depends on this.
- **Selected objects owned by another player.** When an effect names a source player but its
  `selected_object_ids` point at a unit another player owns, does the effect still apply? Attila 1
  (Change Object HP on Attila, Remove Object on a Watch Tower), Attila 2 (Remove Object on two
  Mangonels) and Genghis 2 (Remove Object on five units) depend on this.
- **Research Technology on a withheld tech.** Does a trigger's Research Technology effect
  research a tech the mod withholds until its AP item arrives (Loom, Murder Holes under
  techsanity), and does it tick the matching *Research X* location? Logic assumes the item is still
  needed ([Does the scenario difficulty touch logic or locations?](06-difficulty-logic-impact.md)).

HITL: the agent builds a throwaway test scenario through `aoe2-modding` containing:
- one trigger per `quantity` 4…-1, plain and inverted, each showing a chat message;
- an AI player whose script sends a signal after a short delay, plus a trigger on that signal
  with `inverted` = 1 that shows a message (and notes the game time it fires);
- a P2-owned unit hit by Change Object HP and a second P2-owned unit by Remove Object, both
  effects with source player P0 and the unit selected by id, plus a matching pair with source
  player P1.

The human plays it at two or three lobby difficulties and reports which messages appear and
which units changed. Record the truth table and the two behaviours as the answer.

## Progress

- 2026-11-13: probe loaded into the documented XsTesting rig (`XsTesting.aoe2scenario` edited in place,
  script `Test.xs`, results in `profile/default1.xsdat`) by
  [`../assets/tools/build_probe.py`](../assets/tools/build_probe.py), whose docstring holds the
  trigger-variable and tower map. XS template [`../assets/probe/probe.xs`](../assets/probe/probe.xs), decode
  types `../assets/probe/types.txt`. Each run's `default1.xsdat` is kept as `../assets/probe/run-<level>.xsdat`
  (easiest and standard were run from an earlier standalone build of the same probe).

## Answer

Measured in game (engine-verified), one run per lobby difficulty in the XsTesting rig. Raw sidecars
`../assets/probe/run-{easiest,standard,moderate,hard,extreme}.xsdat`, decoded with
`kit xsdat decode --types "$(cat ../assets/probe/types.txt)"`.

**Difficulty Level (condition 19) is true when the game level ≥ `quantity`, i.e. "N or easier".**
`inverted` is a plain negation (in every run exactly one of each plain/inverted pair fired).
Lobby levels, from `xsGetDifficulty()`: Easiest 4, Standard 3, Moderate 2, Hard 1, **Extreme −1**.
Hardest is level 0 (per the maintainer). It was not run: it is skipped for this effort.

| Lobby (level) | q=4 | q=3 | q=2 | q=1 | q=0 | q=−1 |
|---|---|---|---|---|---|---|
| Easiest (4)  | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Standard (3) | ✘ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Moderate (2) | ✘ | ✘ | ✔ | ✔ | ✔ | ✔ |
| Hard (1)     | ✘ | ✘ | ✘ | ✔ | ✔ | ✔ |
| Extreme (−1) | ✘ | ✘ | ✘ | ✘ | ✘ | ✔ |

By the same rule, `q=0` is Hardest and easier, and `¬q=0` is Extreme only. The audit's inferred
reading holds: Attila 4's Moderate/Hard triggers work as named, and Genghis 6 "Additional Siege
Onagers" (`¬q2 ∧ ¬q1 ∧ ¬q0`) fires **only on Extreme**.

**Inverted AI Signal fires in the first trigger pass.** On every difficulty the `inverted` AI Signal
trigger fired by game second 1. The plain one fired at second 11, after the AI's `(set-signal 5)` at
`game-time >= 10`. So Genghis 4 "Not Easy Mode" (¬202) fires on every difficulty, at game start.

**Selected objects owned by another player are affected regardless of the effect's source player.**
With P2-owned Watch Towers selected by id, Remove Object from source P0, P1 and P2 (the owner,
control) all removed their tower. Change Object HP +100 (operation unset, as in Attila 1) gave the same
result from all three sources: towers set to 50 HP ended at 55.88. That fits the effect raising max HP
by 100 (850 → 950) and scaling current HP with it. The max-HP reading is inferred (max HP not read
directly), but that all three sources acted alike is measured. So the Attila 1, Attila 2 and Genghis 2
owner/source mismatches are live, not no-ops.

**Research Technology (no force flag) researches the tech outright, even out of age.** Loom and
Murder Holes both reached tech state 3 (done) in Dark Age, and P1's `cAttributeResearchCount` rose by 2.
XS `main()` ran before the first trigger pass: at `main()` Loom was not yet done and the trigger
markers were unset, though the triggers have no conditions.

Consequence for techsanity (inferred from `Techsanity.xs`, not run under AP): `InitAP` → `InitTechsanity`
runs in `main()`, so it strips Loom / Murder Holes to the no-op effect and registers their locations
**before** the easy-mode trigger researches them. `TechsanityUpdate` then sees the research count rise,
checks the *Research Loom* / *Research Murder Holes* location, and withholds the effect until the AP item
arrives. Net: on easiest/easy, Attila 1–5 give those locations free (early, at second ~1) while the
items are still needed. That matches what logic assumes in
[Does the scenario difficulty touch logic or locations?](06-difficulty-logic-impact.md).
