# Verify Genghis 6 onagers and Genghis 4 Kamandaran in game

Type: task
Status: resolved
Blocked by: 05

## Question

[Trigger handling per scenario difficulty](05-trigger-handling-per-difficulty.md) left two fire sets
disputed. Settle them in game, at the lobby levels each one needs.

- **Genghis 6 "Additional Siege Onagers" (18).** Conditions: `timer 3 ∧ inverted q=2 ∧ inverted q=1 ∧
  inverted q=0`. The rule measured in *Verify Difficulty Level condition direction in game* says it
  fires on Extreme only; the maintainer expects it to fire on Hard. Run AP_Genghis_6 on Hard and on
  Extreme. By second 3, do 2 P1 Siege Onagers appear at (143,94) / (143,103), and does P1 have Onager
  and Siege Onager researched?
- **Genghis 4 "Not Easy Mode" (24).** Condition: inverted AI Signal 202. Effect: P4 (Persians)
  researches Kamandaran (tech 488). The probe saw an inverted signal fire at second 1 on every level.
  Run AP_Genghis_4 on Standard and on Hard. Does P4 have Kamandaran?

Record the fire sets you observe. They decide the Genghis 6 entry in `DIFFICULTY_DEPENDENT_GRANTS`
and the fire set the install rewrite gives Genghis 4 trigger 24. If trigger 24 fires everywhere, the
maintainer chooses when resolving: keep it that way, or make it fire on medium, hard and legendary as
its name says.

HITL: the human plays the scenarios (or drives the XsTesting rig). The agent prepares the checks and
records the results.

## Progress

- 2026-11-13: triggers re-read from the live scenarios (identical md5 in both repos). Genghis 6 (18):
  Create Object Siege Onager (588) for P1 at (143,94) and (143,103), Task Object to (133,96), Research
  Onager (257) and Siege Onager (320) for P1. Genghis 4 (24): Research Kamandaran (488) for P4; signal
  202 is sent by **P2**'s AI under `(difficulty == normal)` ("EASY MODE" block), `disable-self`.
  Checks run through the XS injector in standalone mode (live `AP.xs` include uncommented, slot
  unconfigured so `AP_Write` never writes); requests in
  [`../assets/verify10/`](../assets/verify10/). Revert the `AP.xs` include afterwards.
- 2026-11-17: Ageipelago now on `0.3.0` with slot 8 configured (techsanity mode 3), so `AP_Write`
  writes the `.xsdat` file. Re-set up in **host mode** (all three `AP.xs` lines uncommented, fresh
  cores from the injector at `e32c125`). Under techsanity, P1's Onager/Siege Onager research may
  have its effect withheld (state still reads done, per *Verify Difficulty Level condition
  direction*); the Siege Onager count is the main signal. Kamandaran is P4's, so techsanity doesn't
  touch it. Revert the three `AP.xs` lines afterwards.
- 2026-11-17, run 1, Genghis 6 on Hard: `xsGetDifficulty` 1, game time 47 s. P1 Siege Onagers
  (588) **0**, Onager (257) state 1, Siege Onager (320) state 0 (neither researched; done = 3).
  **Trigger 18 did not fire on Hard.**
- 2026-11-17: compared with the original: `4_Genghis_6.aoe2scenario` pulled from the game's
  `cam4.aoe2campaign` (Genghis) with `campaign/CampaignReader.py`. Trigger 18 is identical there,
  at the same index (`timer 3 ∧ ¬q2 ∧ ¬q1 ∧ ¬q0`, same five effects), and it is the only Difficulty
  Level trigger in either copy. The Extreme-only condition is the game's own authoring, not
  something the AP build introduced.
- 2026-11-17: Subotai trigger compared. Original `[Obj] [D4] Subotati comes!` (4; 2400 s ∧ P1 not
  defeated) creates Subotai (698) and 2 Hunting Wolves (700), activates 5 (looping saboteur/Khan
  spawn), 6 (stops 5 after 5 s), 7, 16 and **18**, and drops a flare. Trigger 18 spawns its onagers at
  the same east spot as Subotai's army ((143,94)/(143,103)), so it is the Extreme-only part of that
  reinforcement. In the AP copy, 4 keeps only Activate 6/7/16/**18**, the chat line, the flag and the
  flare. `AP Subotai Arrives` (21) checks location 30601 at the same moment, and `AP Give Subotai's
  Army` (23; `HasGenghis6SubotaisArmy()` ∧ 2400 s ∧ P1 alive) creates Subotai, the wolves and 5
  Saboteurs + 5 Khans, which replaces trigger 5's loop. Nothing activates 5 any more. **Activate 18
  stayed on the location trigger, not on the item**, so on Extreme the onagers arrive whether or not
  the Subotai's Army item has been received. Trigger 18's starting state is enabled in both copies, so
  its 3 s timer can also fire at game start.
- 2026-11-17, maintainer: the editor shows trigger 18's three conditions as inverted *Moderate*,
  *Hard* and *Hardest*, so the author meant "fire on Easiest or Standard" (an easy-mode helper,
  which fits the onagers being added to Subotai's army). The measured rule (`q=N` true at level ≥ N)
  turns those conditions into Extreme only, so in DE the intent is broken. Next run is changed to
  **Genghis 6 on Standard**, which settles it: the author's intent says it fires, the measured rule
  says it doesn't. Extreme is the confirming run.
- 2026-11-17, run 2, Genghis 6 with "Standard" selected: `xsGetDifficulty` **4** (the probe measured
  Standard as 3 and Easiest as 4), game time 19 s. Siege Onagers 0, Onager state 1, Siege Onager
  state 0. **Trigger 18 did not fire at level 4.** The author's "Easiest or Standard" intent says it
  should; the measured rule says it can't (`q=2` is true at 4).
- 2026-11-17: the maintainer confirms run 2's lobby was **Easiest** (level 4 matches the probe).
- 2026-11-17, run 3, Genghis 6 on Extreme: `xsGetDifficulty` −1. At 24 s Onager (257) and Siege Onager
  (320) are both state **3 (done)**. **Trigger 18 fired.** P1 Siege Onager (588) count 0, Onager (550)
  0, but at 43 s P1 has **2 Mangonels (280)** and 2 siege-class (913) objects. The scenario places no
  P1 siege units, so these are the trigger's two Siege Onagers coming out as Mangonels. Under
  techsanity (slot 8, mode 3) that's presumably the mod withholding the upgrades until the items
  arrive. The mechanism isn't traced, so treat it as inferred.
- 2026-11-17, run 4, Genghis 4 on Standard: `xsGetDifficulty` 3, game time 31 s. P4 civ 8 (Persians).
  Kamandaran (488) state **3 (done)**. Either trigger 24 fired or P4's AI researched it itself; at
  31 s the trigger is the likely source.
- 2026-11-17, run 5, Genghis 4 on Hard: `xsGetDifficulty` 1, game time 10 s. Kamandaran state **3
  (done)**. Trigger 24 fires on Standard and on Hard. That fits the probe's finding that an inverted
  AI Signal passes in the first trigger pass, before P2's AI can send 202.

## Answer

Measured in game on 2026-11-17 (Ageipelago `0.3.0`, slot 8, techsanity mode 3), read live through the XS
injector. Requests are in [`../assets/verify10/`](../assets/verify10/); per-run values are in Progress above.

**Observed fire sets**

| Trigger | Easiest (4) | Standard (3) | Hard (1) | Extreme (−1) |
|---|---|---|---|---|
| Genghis 6 "Additional Siege Onagers" (18) | ✘ | not run | ✘ | ✔ |
| Genghis 4 "Not Easy Mode" (24) | not run | ✔ | ✔ | not run |

- **Genghis 6 (18) fires on Extreme only**, as the measured rule predicts. The editor shows its
  conditions as "not Moderate / not Hard / not Hardest", so the author meant Easiest or Standard.
  The original campaign copy (`cam4.aoe2campaign`) has the same trigger, so DE itself breaks the
  intent; the AP build doesn't. On Extreme both techs reached state 3. The two Siege Onagers showed
  up as **Mangonels**, presumably because techsanity withholds the upgrades. Inferred: not traced,
  and not part of this effort.
- **Genghis 4 (24) fires on Standard and on Hard.** The inverted AI Signal 202 passes in the first
  trigger pass, before P2's `(difficulty == normal)` rule can send 202. So today it fires
  everywhere.

**Decisions (maintainer, 2026-11-17)**

- **Genghis 6 onagers: author intent.** The install rewrite gives trigger 18 the fire set
  **easiest, standard**. Its `DIFFICULTY_DEPENDENT_GRANTS` entry (2 Siege Onagers plus Onager and
  Siege Onager research for P1) applies on those two tiers.
- **Genghis 6 hook: follow Attila 1's Scythian Mangudai pattern.** There, the AP item gates the
  *original* trigger with a Script Call condition (`Mangudai Factory` (87) gets
  `HasAttila1ScythianMangudai()`) and keeps the original effects and chain. Genghis 6 instead copies
  Subotai's army into a new `AP Give Subotai's Army` (23), which drops trigger 5's saboteur loop and
  leaves `Activate 18` on the location side. The maintainer calls trigger 23 "not working as
  intended". Under the Mangudai pattern, `[Obj] [D4] Subotati comes!` (4) carries
  `HasGenghis6SubotaisArmy()` and keeps its original effects, so trigger 18 comes with the item.
  Agent's follow-on, open for the maintainer to correct: trigger 18 should start disabled, so its
  3 s timer can't fire at game start and the item is the only way in.
- **Genghis 4 Kamandaran: as named.** The install rewrite gives trigger 24 the fire set **medium,
  hard, legendary**, not easiest or standard.
