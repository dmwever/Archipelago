# Scenario difficulty

Label: wayfinder:map

## Destination

A locked spec, `worlds/age2de/docs/spec-scenario-difficulty.md`, covering the `scenario_difficulty`
option, how each tier maps onto AI behaviour and difficulty triggers, the AI builder's source format,
and the install-time injection, ready to slice into implementation tickets.

## Notes

- Domain: age2de apworld (Archipelago) + Ageipelago mod repo. Consult the `ageipelago` and
  `aoe2-modding` skills; read scenarios through `aoe2-modding`, ids from the vendored
  `worlds/age2de/AoE2ScenarioParser/datasets/`.
- Glossary: **Scenario difficulty** and **Lobby difficulty** in `worlds/age2de/CONTEXT.md`.
- Branches: `scenario-difficulty` in both repos (Archipelago off `v0.4.0`, Ageipelago off `0.4.0`).
- Standing decisions from charting (2026-11-11):
  - New yaml Choice `scenario_difficulty`, separate from `trap_difficulty`, same five names
    (easiest/standard/medium/hard/legendary), default `standard`.
  - Tier is baked in at install; the lobby difficulty stops governing AP AIs.
  - Tier → AI branch: easiest = easy branch with build caps lowered; standard = easy; medium =
    moderate; hard = hard; legendary = hard branch with build caps raised.
  - Difficulty-conditional scenario triggers are in scope: the tier drives them too.
  - Only scripts that branch on `difficulty` are built; non-combat / placeholder AIs
    (PromiDE, Promisory, Joan-noncombat, RandomGame, _ajl, Fe Immobile AI, Greg's Peaceful) pass
    through unchanged.
- Known facts: 18 AP scenarios embed 127 per-player AI scripts, readable via the parser's
  `player_manager.players[i].ai_script`; the parser can write them with
  `Player.set_custom_ai(name, ai_script)`. Install edits scenarios through `ScenarioParser.apply`
  steps chosen in `InstallHandler.steps_for`.

## Decisions so far

- [Inventory difficulty branches in embedded AIs](issues/01-inventory-ai-difficulty-branches.md):
  75 of 127 scripts are live; 44 branch at runtime (407 rules, incl. difficulty-scaled
  `cc-add-resource` cheats), 4 (Mongols-scn1) at compile time via `#load-if-defined DIFFICULTY-*`,
  27 not at all; `== normal`/`== standard` validity open.
- [Audit difficulty-conditional triggers](issues/02-audit-difficulty-triggers.md): 30 Difficulty
  Level triggers plus 8 fired by AI difficulty signals; Genghis 1 hard removes the Wolf Relic
  location's relic, easy gives P1 free techs (Loom, Murder Holes) and Attila 6 buildings;
  condition direction (level N or easier) inferred, not verified.
- [Does the scenario difficulty touch logic or locations?](issues/06-difficulty-logic-impact.md): yes, narrowly. P1
  grants and the Genghis 1 relic removal are kept; logic sees the difficulty only via starting-state
  grants and difficulty-dependent locations (Wolf Relic absent on hard/legendary, like branching),
  both tabled in new `connections/ScenarioDifficulty.py`.
- [Verify Difficulty Level condition direction in game](issues/09-verify-difficulty-condition-direction.md):
  measured in game: `q=N` true at level ≥ N, `inverted` negates; levels Easiest 4 … Hard 1, Hardest 0
  (skipped), Extreme −1; inverted AI Signal fires at game start; foreign-owned selected objects are affected;
  trigger research runs after XS `main()`, so under techsanity it checks the location, not the item.

- [Trigger handling per scenario difficulty](issues/05-trigger-handling-per-difficulty.md):
  install rewrites every difficulty test (Difficulty Level conditions and difficulty signals) into a
  constant for the seed's level (easiest 4 … hard 1, legendary −1). Fire sets are tabled per
  trigger. P1 grants on easiest and standard, the Wolf Relic gone on hard and legendary. Genghis 6
  onagers and Genghis 4 trigger 24 were settled by the Genghis verify ticket below.

- [Verify Genghis 6 onagers and Genghis 4 Kamandaran in game](issues/10-verify-genghis-6-onagers-and-genghis-4-kamandaran.md):
  measured, Genghis 6 onagers fire on Extreme only (DE breaks the author's "not Moderate/Hard/Hardest"
  intent) and Genghis 4 Kamandaran fires on every level. Decided: onagers on easiest and standard,
  activated through the Subotai's Army item (Attila 1 Mangudai pattern); Kamandaran on medium, hard
  and legendary.

## Not yet specified

- **Legendary harder, easiest easier on the trigger side.** At the baseline levels, no trigger tests
  `q=4`, so easiest plays like standard. Legendary (−1) skips every plain `q=1` trigger, so Attila
  4's Roman waves never stop and Attila 6's wonder timer never starts. Open: which triggers to add
  or extend, per scenario, so each end moves the right way.

- **Playtesting a tier.** How a tier gets verified in game (which scenarios, what counts as
  "harder"), and whether any automated check covers the built scripts.
- **Option interactions.** Which yaml options (techsanity, building shuffle, branching, …) change
  behaviour or logic under a given scenario difficulty; unknown until the trigger and AI tickets
  settle.

## Out of scope

- **Reworking Genghis 6's `AP Give Subotai's Army` to the Mangudai pattern** (gate the original
  Subotai trigger on the item rather than copying its effects). It's a scenario-build fix, not a
  difficulty decision. The spec only relies on trigger 18 riding with that item. See
  [Verify Genghis 6 onagers and Genghis 4 Kamandaran in game](issues/10-verify-genghis-6-onagers-and-genghis-4-kamandaran.md).
