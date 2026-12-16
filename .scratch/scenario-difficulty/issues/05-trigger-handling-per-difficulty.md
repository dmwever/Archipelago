# Trigger handling per scenario difficulty

Type: grilling
Status: resolved
Blocked by: 02, 09

## Question

How does the scenario difficulty drive the difficulty-conditional triggers found in the audit?
Rewrite or replace the difficulty condition at install, enable/disable whole triggers per tier,
or something else? What do easiest and legendary do where the scenario only distinguishes
easy/moderate/hard?

Inputs from the audit ([Audit difficulty-conditional triggers](02-audit-difficulty-triggers.md)):
eight triggers fire on AI signals the AI sends from `(difficulty …)` rules, so they follow the
built AI script rather than any trigger condition. Decide whether those stay coupled to the AI
tier resolution (*AI source format and how the scenario difficulty resolves*) or get their own condition. Also
decide what to do with the anomalies the audit lists (Genghis 6 onagers, Genghis 4 inverted
signal, source-player/owner mismatches, empty Joan 3 "Hard").

Constraint from [Does the scenario difficulty touch logic or locations?](06-difficulty-logic-impact.md): triggers that
grant P1 things (techs, buildings, units) and Genghis 1's relic removal are kept, not stripped;
logic follows them. The answer here must state, per trigger, which scenario difficulties fire it,
since `DIFFICULTY_DEPENDENT_GRANTS` / `DIFFICULTY_DEPENDENT_LOCATIONS` take their sets from it.

Measured in [Verify Difficulty Level condition direction in game](09-verify-difficulty-condition-direction.md):
`q=N` is true at game level ≥ N; the lobby levels are Easiest 4 / Standard 3 / Moderate 2 / Hard 1 /
Hardest 0 (unmeasured, skipped) / Extreme −1, so Genghis 6's onagers fire on Extreme only. The Genghis 4 inverted signal
fires on every difficulty at game start. Owner/source mismatches are live, not no-ops. Trigger Research
Technology researches out of age, and under techsanity it checks the location for free while the item
stays withheld.

## Answer

**Install rewrites the difficulty test in every difficulty trigger into a constant**, worked out from
the seed's scenario difficulty. The lobby difficulty then has no say. Glossary: **Difficulty trigger**
and **Difficulty signal** added to `worlds/age2de/CONTEXT.md`.

- **Mechanism.** One generic install step in `InstallHandler.steps_for`, not a hand table. Each
  Difficulty Level condition (id 19) becomes `q=−1` if it is true at the seed's level (always true)
  or `inverted q=−1` if it is false (never true). Structure, enabled flags, timers and
  activate/deactivate chains stay as they are. A difficulty test can't change mid-game, so the
  scenario plays exactly as it would at that level. None of the 30 triggers uses an OR condition
  (checked: they combine only id 19 and timer id 10).
- **Levels.** easiest 4, standard 3, medium 2 (Moderate), hard 1, legendary −1 (Extreme). Hardest
  (0) is unused. Plain `q=N` is true at level ≥ N, and `inverted` negates it (measured).
- **Difficulty signals are rewritten as difficulty tests too.** Eight AI-signal triggers wait for a
  signal that is sent only from a lone `(difficulty …)` rule. Their AI Signal condition is rewritten
  to the same kind of constant, using the fire sets below. They stop following the built AI, so they
  no longer wait on the `== normal` question. Joan 6 P3's signal 30 ("attacking now") is sent at
  every difficulty and only its time changes (2100 / 1700 / 1400 s), so it isn't a difficulty signal
  and stays with the AI. Every other signal in the 127 scripts comes from game events.
- **Joan 3 "Hard" (32).** Read from the file: it has no conditions and no effects, and no other
  trigger refers to it. It does nothing and is ignored.
- **Owner/source mismatches.** Measured live. No handling needed.

### Fire sets

E easiest, S standard, M medium, H hard, L legendary. "Fires on" lists the levels where the test
holds. A later trigger in a chain can be deactivated by an earlier one; that's noted.

| Scenario | Trigger | Test | Fires on |
|---|---|---|---|
| Attila 1 | Easy Difficulty (80): **P1 Loom + Murder Holes** | q=3 | E S |
| Attila 1 | Moderate/Easy Difficulty (84) | q=2 | E S M |
| Attila 2 | Easy Difficulty (22): **P1 Murder Holes** | q=3 | E S |
| Attila 2 | Moderate Difficulty (23) | signal, `<= moderate` | M H L |
| Attila 2 | Hard Difficulty (36) | signal, `== hard` | H L |
| Attila 3 | Easy Difficulty (21): **P1 Murder Holes** | q=3 | E S |
| Attila 4 | Easy Difficulty (16): **P1 Murder Holes** | q=3 | E S |
| Attila 4 | TM - Stop Cavalry/Infantry Easy (17, 18) | q=3 | E S |
| Attila 4 | TM - Stop Cavalry/Infantry Moderate (4, 5) | q=2 ∧ ¬q=3 | M |
| Attila 4 | TM - Stop Cavalry/Infantry Hard (28, 29) | q=1 ∧ ¬q=3 ∧ ¬q=2 | H (on L no stop trigger fires, so the waves never stop; see fog) |
| Attila 5 | Easy Difficulty (6): **P1 Murder Holes** | q=3 | E S |
| Attila 6 | Easy Difficulty (9): **P1 Castle + 2 Mining Camps** | q=3 | E S |
| Attila 6 | Moderate Difficulty (22) | q=2 | E S M (9 deactivates it on E S) |
| Attila 6 | Hard Difficulty (23) | q=1 | E S M H (9/22 deactivate it on E S M; on L no wonder timer starts; see fog) |
| Genghis 1 | Easy difficulty (19) | q=3 | E S |
| Genghis 1 | Hard Difficulty (25): **Wolf Relic removed** | signal, `== hard` | H L |
| Genghis 2 | EASY MODE (19) | signal, `== easy` | E S |
| Genghis 4 | Easy Mode (19) | signal, `== normal` (taken as easy) | E S |
| Genghis 4 | Hard Mode (23) | signal, `== hard` | H L |
| Genghis 4 | Not Easy Mode (24): P4 Kamandaran | inverted signal | set by [Verify Genghis 6 onagers and Genghis 4 Kamandaran in game](10-verify-genghis-6-onagers-and-genghis-4-kamandaran.md) |
| Genghis 5 | EASY MODE (24) | signal, `== normal` (taken as easy) | E S |
| Genghis 5 | HARD MODE (25) | signal, `== hard` | H L |
| Genghis 6 | Additional Siege Onagers (18): **P1 2 Siege Onagers + Onager, Siege Onager** | timer ∧ ¬q=2 ∧ ¬q=1 ∧ ¬q=0 | L by the measured rule; disputed, set by the verify ticket |
| Joan 1 | Standard (30) | q=3 | E S |
| Joan 2 | Standard (22) | q=3 | E S |
| Joan 2 | Moderate (38) | q=2 | E S M (22 deactivates it on E S) |
| Joan 2 | Hard (39) | q=1 | E S M H (22/38 deactivate it on E S M) |
| Joan 3 | Standard (30) | q=3 | E S |
| Joan 3 | Moderate (31) | q=2 | E S M |
| Joan 5 | Standard/Moderate (13) | q=2 | E S M |
| Joan 5 | Standard (14): **P3 turns Neutral to P1** | q=3 | E S |
| Joan 6 | Easy (18) | q=3 | E S |
| Joan 6 | Extra Town Center (33) | q=1 ∧ ¬q=3 | M H |
| Joan 6 | Easy and Moderate (34) | q=2 | E S M |
| Joan 6 | Not Easy (46): GAIA siege removed | ¬q=3 | M H L |
| Joan 6 | Not Easy or Moderate (47): GAIA siege removed | ¬q=2 | H L |

**Feeds `connections/ScenarioDifficulty.py`.** Grants at {easiest, standard}: Loom (Attila 1),
Murder Holes (Attila 1–5), Castle and Mining Camp (Attila 6). The Wolf Relic is absent at
{hard, legendary}. The Genghis 6 grant waits on the verify ticket.

**Parked.** Making legendary harder and easiest easier on the trigger side goes to the map's fog.
