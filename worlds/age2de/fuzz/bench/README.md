# age2de benchmark

Measure each code version **once**, store its results, compare against what is stored. Never re-run
an old version to get a baseline.

The fixed seed set is the 100 YAMLs in `../fuzz_output_3b3762449/yamls/` (full shuffle, all
three campaigns; see `../_full_shuffle.yaml`). It rolls `partner_trade` too - 34 seeds `none`, 38
`allies`, 28 `allies_and_enemies` - so a trade ruling needs no separate set. Always run at `-j 6`. This is a laptop and it may
sleep mid-run: if it did, ignore that run's times (spheres, sphere 1 and order sizes are still
valid).

**Changing the seed set retires every run stored against it.** A run is only comparable with runs
on the same seeds, so a new set starts the table from nothing and needs its own baseline measured
before anything can be gated against it. Do it rarely, and only when the set cannot see something
it has to: #30 is the case that forced this one, and `## Retired sets` below records what went.

From `worlds/age2de/fuzz/bench/`:

    # 1. Measure the current checkout on the fixed seeds. Resumable: rerun to finish a stopped run.
    python replay.py ../../../.. ../fuzz_output_3b3762449/yamls ../fuzz_output_3b3762449/replay_<commit>.jsonl 6

    # 2. Compare against any stored run.
    python compare.py ../fuzz_output_3b3762449/replay_<old>.jsonl ../fuzz_output_3b3762449/replay_<new>.jsonl ../fuzz_output_3b3762449/timings.jsonl

**Measuring an old commit in a worktree: copy `host.yaml` in first.**

    cp host.yaml <worktree>/host.yaml     # before the first replay against it

`host.yaml` is gitignored, so a fresh worktree has none, and at `-j 6` all six jobs race to create
it through the same `host.yaml.tmp`. The losers die with `PermissionError [WinError 32]` or
`FileNotFoundError [WinError 2]` on that path and are recorded as `ok: false`. They are harness
contention, not fill failures, and they will read as a baseline that the branch then "fixes" - five
of them did exactly that on the first #30 Genghis baseline. The main checkout never shows this
because it has had a `host.yaml` for ages. Resume skips by seed whatever its `ok`, so drop the bad
rows before rerunning.

Each result row: seed, ok, seconds, spheres, sphere0/sphere1 sizes, order_kept/order_pruned.

## The fill gate

A playtest ticket that changes the logic asks for a **fill gate**: the failure count must not rise.
Run it here, not from a path copied into the ticket.

1. **Before** is a stored run, not a fresh one. Pick the newest row below whose code predates your
   change; if none does, measure the base commit once and store it, which is step 3 for the next
   person.
2. **After** is this checkout, measured the same way: `replay.py` as above, written to
   `replay_<commit-or-branch>.jsonl` beside the others.
3. **Commit the `.jsonl`.** A run nobody stores is a run the next ticket has to repeat, which is
   how the discipline at the top of this file lapses.
4. Compare with `compare.py`. **The failure count must not rise.** If it does, stop: record which
   seeds newly fail and the fill error, and hand back. Do not loosen a rule to make the fill pass.
5. Report `ok` counts always; report times only if the laptop stayed awake for both runs.
   Rows in runs stored before 2026-10-26 carry
   `AttributeError: 'ScenarioLogic' object has no attribute 'budget'` in their `error` field even
   where `ok` is true: `replay_one.py` collected a metric off the since-removed budget, and the
   generation had already succeeded. Read `ok`. Those runs also lack `order_kept` / `order_pruned`,
   which `compare.py` now reports as "not recorded on both sides" rather than dying on.

## Reachability recording

The fill gate shows whether a seed still fills. The reachability recording shows whether the logic
still answers the same: a standing record of what today's rules reach, so a logic rework can prove
it is 1-1 (zero differences) and a deliberate logic change can trace every difference it makes.
After each deliberate change, record again; that recording becomes the new baseline.

**What it holds.** 10,000 generations, each built up to the fill and asked 300 random item sets: a
random share of the pool, or every third set the full pool minus 0-12 items. For each set, every
location and event location is answered by name. Item sets are stored as item names (the pool, and
a bitmask over it per set), so a world whose own pool rolls differently is asked the same sets. Its
starting items are a separate list: the precollected items and what Local Start would pick.

**The 100** are a greedy cover of every scenario and option value in the 10,000, filled up to 100
at random (`pick_100.py`; ranges such as `trap_percentage` and the weights in `trap_distribution`
are left out of the cover). They record
more: per location the smallest item set found by dropping items until the location shuts
(irreducible, not a proven minimum), each near miss (that set minus one item), and the inner
questions, every rule that carries a label today (`Named`, the scenario questions, the economy and
its routes), answered on every set.

**The YAMLs** live in Home, `ageipelago/.scratch/region-logic/recording/yamls/`, with the list of
the 100 beside them as `the-100.txt`. They were rolled once, and roll again identically, with
`_valid_10k.yaml`, `PYTHONHASHSEED=0` and `seeding_hook.py`, which seeds the roll and saves each
YAML under seed `<run> + 1` without generating it. The meta excludes every combination
`inspect_options` rejects and keeps the ones it corrects with a warning. From an empty folder:

    PYTHONHASHSEED=0 PYTHONPATH="<checkout>;<checkout>/worlds/age2de/fuzz/bench;<checkout>/worlds/age2de/fuzz" \
        python <checkout>/worlds/age2de/fuzz/fuzz.py -r 10000 -j 18 -g age2de -n 1 \
        -m <checkout>/worlds/age2de/fuzz/_valid_10k.yaml -t 90 --skip-output --hook seeding_hook:Hook

**The recording** is local and gitignored, under `../recordings/<commit>/`; it regenerates from its
commit. `record.py` sets `PYTHONHASHSEED=0` itself and is resumable. From
`worlds/age2de/fuzz/bench/`, with `<yamls>` the Home folder above:

    # 1. Record the baseline, the 100 deep.
    python record.py ../../../.. <yamls> ../recordings/<commit> 18 --deep-list <yamls>/../the-100.txt
    python replay.py ../../../.. <yamls> ../recordings/<commit>/replay.jsonl 18

    # 2. Record the change, asking the baseline's item sets.
    python record.py ../../../.. <yamls> ../recordings/<change> 18 --sets-from ../recordings/<commit>
    python replay.py ../../../.. <yamls> ../recordings/<change>/replay.jsonl 18

    # 3. Compare.
    python compare_reach.py ../recordings/<commit> ../recordings/<change> --report ../recordings/<change>/report.json

To choose the 100 again, after a fresh 10,000 recording: `python pick_100.py ../recordings/<commit>
<yamls>/../the-100.txt`, then rerun step 1, which records only the 100 deep.

**The 10,000 fill replay is a start-and-end check**, a sanity check after many changes (the
baseline, and once a rework lands), not a per-step gate. A step's fill gate is the 100-YAML bench
fill above; its comparison here runs with `--no-fill`, on all 10,000.

**Pass:** zero different answers, zero fill failures in `replay.jsonl`, zero labels without an
answer, and no location on one side only. An event location on one side only goes in the `added`
or `removed` list, and a generation whose starting items differ goes in the "start differs" list,
a Local Start finding; neither fails. `--no-fill` skips the fill check for a quick look at part of
a recording. The comparer prints, per differing location and label, how many sets opened and
closed it, which is where tracing a difference starts.

**A label is answered only by the rule that carries it.** There is no key map (deleted with the
units step, DavidWever/home#351). A change that stops every rule carrying a label leaves it
unanswered, and the comparison fails. Check that the region now standing in for it answers the same
on every recorded set, write that down on the ticket, and record the change as the new baseline.
Compare later changes against that baseline. A recording from before #351 has ten of these:
`<Scenario> has a Market / Monastery / Stable, standing or paid for`, which only unit training
asked. They match `<Scenario>: <Building>` on all 209,475 recorded answers. Do not compare against
a recording from before #351.

**Cost**, on the desktop at `-j 18`: about 75 minutes and 145 MB for the 10,000, measured on
`d3b650057`; the 100 deep add 11 minutes and 16 MB. Plan about 2 hours for the fill replay.

## Stored runs

All on the current set, `../fuzz_output_3b3762449/yamls/`.

| file | code | notes |
| --- | --- | --- |
| `replay_cd39b473f.jsonl` | commit `cd39b473f` | 100/100 ok - the set's baseline, the parent of #30, measured in a detached worktree. First attempt scored 95/100; those 5 were the `host.yaml` race described above, dropped and rerun. |
| `replay_issue30-standing-camp-free.jsonl` | #30, commit `11c1dd008` | 100/100 ok - the #30 fill gate, against `replay_cd39b473f`. Spheres 93 of 100 unchanged (5 up, 2 down), sphere 1 94 unchanged (3 up, 3 down). **Slower on 93 of 100 seeds** (24.8s -> 29.6s median), which 53 -> 66 routes per scenario through the same fixpoint would explain; the baseline ran while the laptop was busy, so if anything that understates it. |
| `replay_d311c37f7.jsonl` | commit `d311c37f7` | 100/100 ok - the #27 baseline, measured in a detached worktree. `replay_issue30-standing-camp-free` was not usable: #26's dock rulings (`223061da3`) and `d311c37f7` both land between it and #27. |
| `replay_issue27-market-guards.jsonl` | #27, on `d311c37f7` | 100/100 ok - the #27 fill gate, against `replay_d311c37f7`. **Spheres and sphere 1 identical on all 100 seeds.** Times void: the run shared the laptop with the pre-commit test subset, which reads as all 100 seeds slower (32.1s -> 45.8s median) with every fill unchanged. |
| `replay_45bd16a3e.jsonl` | commit `45bd16a3e` | 100/100 ok - the #38 baseline, measured in a detached worktree with `host.yaml` copied in. Logic unchanged by `85f476ec`..`f963fcfa` (tickets only). Times void: the run shared the laptop with the pre-commit test subset. |
| `replay_issue42-paid-advance.jsonl` | #42 with #38, on `81a33fe0` (uncommitted) | 100/100 ok - the #42 fill gate (#38's work in the tree), against `replay_45bd16a3e`. Spheres 42 up, 31 down, 27 same; sphere 1 10 up, 30 down, 60 same (biggest drop 493843265, 29 -> 12). Times void: the run shared the laptop with test runs and two review agents. Even so, **slower on all 100 seeds** (8.8s -> 21.6s median), too uniform to be only contention, so remeasure on an idle laptop. |
| `replay_issue42-paid-advance-idle.jsonl` | #42 with #38, after #42's dead-code cuts (uncommitted) | 100/100 ok - the idle remeasure. Spheres and sphere 1 **identical on all 100 seeds** to `replay_issue42-paid-advance`, so the cuts changed no logic. Laptop idle, so times valid: **8.8s -> 15.9s median, 8.4s -> 22.6s mean against `replay_45bd16a3e`, slower on all 100 seeds**. That baseline's own times are void (shared laptop), which can only flatter it, so the real slowdown is at least this. |
| `replay_issue42-questions.jsonl` | #42 with #38, `has_building` and `can_advance` as scenario questions (uncommitted) | 100/100 ok - **#42's fill gate of record**, against `replay_45bd16a3e`. Spheres and sphere 1 identical on all 100 seeds to `replay_issue42-paid-advance-idle`, so the questions changed no logic. Laptop idle: **8.8s -> 7.3s median, 8.4s -> 7.2s mean, faster on 90 of 100 seeds**. The slowdown above was #38's (seed 448174193: 13.7s at `45bd16a3e`, 67.5s at `81a33fe0`): `has_building`, rebuilt as a `Named` on every call, ran 505k times in `set_rules`. |
| `replay_issue39-economy-capital.jsonl` | #39, on `05e6c1ba5` with the route wiring uncommitted | 100/100 ok - #39's fill gate, against `replay_issue42-questions`. Spheres 33 up, 44 down, 23 same; sphere 1 37 up, 27 down, 36 same (biggest drop 819534951, 60 -> 17). **Times void**: every seed read about 4.5x slower (7.3s -> 33.1s median), but the machine itself ran about 2x slower than when the baseline was stored. Back to back, single seeds, on the same machine against `f61e8ef66` (the commit before #39): 907521578 3.2s -> 3.55s, 972021640 12.6s -> 14.4s, so #39 costs about 10-15%. |
| `replay_issue40-second-tc.jsonl` | #40, on `b53b749ec` (uncommitted) | 100/100 ok - #40's fill gate, against `replay_issue39-economy-capital`. Spheres 31 up, 38 down, 31 same; sphere 1 17 up, 14 down, 69 same (biggest drop 96525717, 13 -> 4). **Times void**: the baseline's own times are void (see its row), so 33.1s -> 10.6s median says nothing about #40. |
| `replay_issue47-town-center-paid.jsonl` | #47, on `203cb8a80` (uncommitted) | 100/100 ok - #47's fill gate, against `replay_issue40-second-tc`. Spheres 5 up, 1 down, 94 same; sphere 1 1 up, 6 down, 93 same (biggest drop 79223273, 8 -> 6). Times void: the run shared the laptop with the pre-commit test subset and two review agents. |
| `replay_issue48-market-feudal.jsonl` | #48, on `148d15caf` (uncommitted) | 100/100 ok - #48's fill gate, against `replay_issue47-town-center-paid`. Spheres 2 up, 3 down, 95 same; sphere 1 identical on all 100 seeds. Times void: the run shared the laptop with test runs, `red_check.py` and two review agents. |
| `replay_issue49-armies-advance.jsonl` | #49, on `8aaea4c1b` (uncommitted) | 100/100 ok - #49's fill gate, against `replay_issue48-market-feudal`. Spheres 5 up, 3 down, 92 same; sphere 1 1 up, 2 down, 97 same (biggest drop 476945196, 8 -> 6). Times void: the run shared the laptop with the pre-commit test subset and touched test files. |
| `replay_issue49-no-imperial-in-economy.jsonl` | #49 follow-up on `de4b11f52` (uncommitted): `can_advance_in_economy` is False for Imperial | 100/100 ok, against `replay_issue49-armies-advance`. **Spheres and sphere 1 identical on all 100 seeds.** Times void: the run shared the laptop with test runs. |
| `replay_issue49-castle-trains-on-easy-stone.jsonl` | #49 follow-up on `84e021637` (uncommitted): a Castle that trains an army defence's line asks ungated easy stone, as the Castle as a strongpoint does | 100/100 ok, against `replay_issue49-no-imperial-in-economy`. **Spheres and sphere 1 identical on all 100 seeds.** The rule moved from unit logic into `ScenarioLogic._has_building_paid_for_some` during the run, with no change in behaviour. Times void: the run shared the laptop with test runs. |
| `replay_issue44-base-one-rule.jsonl` | #44, on `bf2e6dbe5` | 100/100 ok - #44's fill gate, against `replay_issue49-castle-trains-on-easy-stone`. Spheres 25 up, 27 down, 48 same; sphere 1 18 up, 18 down, 64 same (biggest drop 359109370, 20 -> 5). No stored run covers #43 or `aed875f95`, so the sphere movement is theirs and local start's item swap together. **Slower on all 100 seeds** (10.6s -> 45.6s median), but not #44's: seed 209475737 alone, back to back, ran 23.0s at `04e1b6021` (#44's parent) and 23.5s at `bf2e6dbe5`, with spheres and sphere 1 identical. The slowdown lands between `84e021637` and `04e1b6021`. |
| `replay_2b0ab6efd.jsonl` | commit `2b0ab6efd` | 100/100 ok - #55's baseline, measured in a detached worktree with `host.yaml` copied in. **Run at `-j 18`** on the desktop, not the laptop, so its times compare only with other `-j 18` runs. Machine otherwise idle. |
| `replay_issue55-standing-doors.jsonl` | #55, on `2b0ab6efd` (uncommitted) | 100/100 ok - #55's fill gate, against `replay_2b0ab6efd`, also `-j 18` and idle. Spheres 23 up, 57 down, 20 same; sphere 1 15 up, 5 down, 80 same (biggest drop 61612905, 17 -> 11). Times valid: **12.9s -> 13.0s median, 12.8s -> 13.1s mean**, slower on 75 of 100 seeds. |
| `replay_1a8002534.jsonl` | commit `1a8002534` | 100/100 ok - the baseline of #339 and #340 (`v0.4.0` plus the recorder, without #339's tuning), measured in a detached worktree with `host.yaml` copied in, `-j 18`, desktop otherwise idle. #340 measured it a second time at `-j 8` beside `replay_issue340-some-price`; that run's ok, spheres and sphere 1 matched this one on all 100 seeds, and only this one is kept. |
| `replay_issue339-rule-tuning.jsonl` | #339, commit `d28896dae` | 100/100 ok - #339's fill gate, against `replay_1a8002534`, `-j 18`, run straight after it. **Spheres and sphere 1 identical on all 100 seeds.** Times valid: **14.8s -> 2.0s median, 14.7s -> 2.0s mean, faster on all 100 seeds.** |
| `replay_issue340-some-price.jsonl` | #340, on `1a8002534` (uncommitted) | 100/100 ok - #340's fill gate, against `replay_1a8002534`. Spheres 26 up, 26 down, 48 same; sphere 1 11 up, 11 down, 78 same (biggest drop 359109370, 17 -> 5). Times void: the two runs shared the desktop at `-j 8` each. |
| `replay_b02f85f12.jsonl` | commit `b02f85f12` | 100/100 ok - the baseline of #341 (`regions-rework`: #339's tuning merged with #340), measured in a detached worktree with `host.yaml` copied in, `-j 18`. |
| `replay_issue341-unaffordable.jsonl` | #341, on `b02f85f12` (uncommitted) | 100/100 ok - #341's first pass (superseded by `replay_issue341-some-buys`), against `replay_b02f85f12`, `-j 18`. Spheres 6 up, 1 down, 93 same; sphere 1 2 up, 2 down, 96 same (biggest drop 50382397, 17 -> 12). Times valid: 2.09s -> 2.11s median. |
| `replay_issue341-some-buys.jsonl` | #341 second pass, on `2e303e8c2` plus the working tree | 100/100 ok - #341's fill gate of record, against `replay_b02f85f12`, `-j 18`. *Some* also buys a seeded building. Spheres 27 up, 32 down, 41 same; sphere 1 10 up, 12 down, 78 same (biggest drop 448174193, 10 -> 4). Times valid: 2.09s -> 2.07s median. |
| `replay_issue348-buildings-as-regions.jsonl` | #348, on `f1d212fb0` plus the working tree | 100/100 ok - #348's fill gate, against `replay_issue364-366-seeded-and-some-pay-age`, `-j 18`. Spheres 10 up, 5 down, 85 same; sphere 1 7 up, 6 down, 87 same (biggest drop 995858705, 18 -> 4): Build and Research locations moved regions, so the fill walks them in another order. Times void: red checks shared the desktop for part of the run (6.8s -> 4.4s mean). |
| `replay_issue350-economy-regions.jsonl` | #350, on `be5577f5f` plus the working tree | 100/100 ok - #350's fill gate, against `replay_issue349-reached`, `-j 18`. Spheres 1 up, 11 down, 88 same; sphere 1 0 up, 2 down, 98 same (biggest drop 685896697, 12 -> 9): the recorder sees logic only open (0 closings), so the drops are the fill placing differently. Times valid, desktop idle: 3.5s -> 3.3s median, faster on 57 of 100 seeds. |
| `replay_issue351-unit-regions.jsonl` | #351, on `851d2654a` plus the working tree | 100/100 ok - #351's fill gate, against `replay_issue350-economy-regions`, `-j 7` on the laptop. Units as regions, and handed-over villagers count (ruled 2026-12-24). Spheres 42 up, 37 down, 21 same; sphere 1 24 up, 36 down, 40 same (biggest drop 591782288, 22 -> 6). The recorder sees logic only open (0 closings), so the drops are the fill placing differently. A first run lost 6 rows to "No world found to handle game" (harness contention); they were dropped and rerun. Times void against the desktop baseline (3.3s -> 13.3s median is the laptop at `-j 7`). Five seeds run one at a time on the laptop, against `851d2654a`: 8-19% slower (448174193: 6.27s -> 7.44s). |
| `replay_issue363-far-shore.jsonl` | #363, on `12919ab89` plus the working tree | 100/100 ok - #363's fill gate, against `replay_issue351-unit-regions`, `-j 7` on the laptop. Joan 3's gold, stone, hunt, herd and berries ask the crossing. **Spheres and sphere 1 identical on all 100 seeds.** Times valid against that run, same machine and `-j`: 13.3s -> 13.2s median. |
| `replay_issue353-one-economy.jsonl` | #353, on `12919ab89` plus the working tree | 100/100 ok - #353's fill gate, against `replay_issue363-far-shore`, `-j 7` on the laptop. One economy: a defence, every *some* price and housing pay from the whole economy. **Spheres and sphere 1 identical on all 100 seeds.** Times valid against that run, same machine and `-j`: 13.2s -> 13.5s median. |
| `replay_issue368-unpaid-goes.jsonl` | #368, on `802336bd9` plus the working tree | 100/100 ok - #368's fill gate, against `replay_issue353-one-economy`, `-j 7` on the laptop. Unpaid goes: every entrance asks regions; upgraded tiers pay their upgrade; age regions stop at the scenario's cap. Spheres 2 up, 1 down, 97 same; sphere 1 1 up, 1 down, 98 same (biggest drop 106550370, 9 -> 7). Times: 13.5s -> 10.5s median, faster on 95 of 100 seeds, but other work shared the laptop, so treat them as rough. |

## Retired sets

A retired set is one nothing new should be gated against: its runs are only comparable with each
other. Kept on disk where its runs still back an open ticket, in git history otherwise. What is
worth keeping either way is why it went.

- **`fuzz_output_6f09d7ec6_enemy_trade`** - 100 seeds, full shuffle, **Genghis Khan held out** so
  that runs compared like with like. Carried the gates for #23, #24, #26, #28, #29 and #30's first
  pass, all 100/100 ok. Retired 2026-10-26: holding Genghis out meant Genghis 4 never generated,
  and #30 - which frees a standing Mining Camp and Monastery, both of them Genghis 4's - came out
  flat on all 100 seeds. A gate blind to the scenario a ticket touches is not a gate. Kept rather
  than dropped, under its enemy-trade name, because `replay_3b376244.jsonl` and
  `replay_issue26-dock-guards.jsonl` are #26's gate and #27 still leans on that work. Do not
  baseline new work against it.
- **`fuzz_output_lock_items`** - 63 generations behind the gates for #05, #17, #18, #19 and #22.
  Not retired on purpose: the whole of `fuzz_output_*` was gitignored then, so it was never
  committed and did not survive. That is what `fuzz/.gitignore` now prevents, tracking every
  `replay_*.jsonl`, `timings*.jsonl`, `report.json` and the `yamls/` a run was measured on, so a
  retired set is recoverable rather than lost.

A new seed set (new fuzz run) uses `timing_hook.py` with `../fuzz.py`, which saves every YAML for
reuse; `summarize.py` reads that run's `timings.jsonl`:

    PYTHONPATH="../../../..;.;.." python ../fuzz.py -r 100 -j 6 -g age2de -n 1 -m ../_full_shuffle.yaml -t 90 --skip-output --hook timing_hook:Hook
