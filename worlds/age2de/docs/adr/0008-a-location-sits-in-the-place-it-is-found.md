---
status: accepted
---

# A location sits in the place it is found

A location sits in the region where it is found, and the rules sit on the entrances into regions:
the ways P1 gets there, asking about P1's items and prices (DavidWever/home#304, #336). The reason
is clarity, not speed: regions fill no faster than the tuned rules (DavidWever/home#303).

Buildings come first (DavidWever/home#348). Each scenario has one region per building it can have,
`Attila 1: Barracks`, entered by `Attila 1: Barracks standing`, `Attila 1: Barracks paid for` and,
where the options seed it, `Attila 1: Barracks seeded`. Global `Barracks` and `Built Barracks` sit
above them for the locations that mean "anywhere": `Barracks in Attila 1` leads to the first freely,
and `Built Barracks in Attila 1` to the second only when the Barracks was paid for or seeded, so a
standing one never counts. A Build location sits in its global built region, a Research
location in its own `<Tech> researched` region, entered from the building that researches it and,
for a handed-over tech, from the scenario that hands it over. One scenario opens the next through
`Complete <Scenario>`.

Ages come next (DavidWever/home#349), in the same shape. A scenario has one region per age,
`Attila 1: Castle Age`, entered by `Attila 1: Started in Castle Age` where the scenario starts in or
past it, and otherwise by `Attila 1: Advance to Castle Age`, paying the advance; never both. Global
`Castle Age` and `Advanced to Castle Age` sit above them, and the age location sits in its global
advanced region, which only an advance leads to.

The economy follows (DavidWever/home#350). A scenario has a region per resource and strength,
`Attila 1: Some Wood` and `Attila 1: Wood at Scale`. ~~Until one economy a second set for the
routes that need no defence, `Attila 1: Wood at Scale, needing no defence`.~~ Gone with one economy
(DavidWever/home#353): a defence, every *some* price and housing read the one set. A
route is an entrance from the scenario into each region it yields, `Attila 1: Wood at Scale from
Lumberjacks with a Base`, asking its leaf and the regions of its needs; `Attila 1: Some Wood from
Wood at Scale` leads down a strength. A route reads the building it works at and the age it needs
as their regions, so its standing, built, started-in and advanced-to copies fold into one route:
Attila 1 goes from 132 routes to 72. The sweep settles what `EconomyRoutes` worked out by hand
(ADR-0003).

Units close the map (DavidWever/home#351). A scenario has a region per unit tier, hero and escort
it can have, `The Scourge of God: Mangudai`, with one entrance per way in: `trained at <Building>`
from that scenario's building region, `at the start`, `granted` for every hand-over by item or
trigger, and `from the first Town Center`. Global `Mangudai` holds `Own Mangudai`, entered by
`Mangudai in The Scourge of God`; under caveman `Militia with caveman` enters `Militia` from the
start. A line, `Militia Line`, holds `Own Militia Line` and is entered from each of its tiers'
global regions.

## Considered Options

- **A second region per scenario for what P1 built or advanced to** (`Attila 1: Built Barracks`,
  `Attila 1: Advanced to Castle Age`), as first written in DavidWever/home#336. Replaced in #349:
  the rule on the way into the global built region does the same, and an age is either started in
  or advanced to, never both, so it needs no rule at all.

- **Rules on locations** (today before 0.4.0). Rejected: one question is a deep tree that repeats
  the same building, age and economy questions wherever it is asked.
- **Tech regions.** First rejected (DavidWever/home#304), then taken as one region per tech
  (DavidWever/home#348): a handed-over tech needs a way in from its scenario beside its building,
  and a location sits in one region.
- **Location regions**, a region per location. Rejected: no place a player is found in.
- **Folded single-way units**, a unit with one way in folded into the rules that ask for it.
  Rejected (DavidWever/home#334): every unit stays a region, so the spoiler shows its path.

## Consequences

- A region is reached only once its scenario opens, so in a locked scenario every region line of
  /explain reads False (DavidWever/home#327, class 7).
- A scenario has a building region only where today's rule for having it could hold; asking for
  any other building is `False_`, as the question was always false before.
- Local Start narrows its candidates by walking back from a target over entrances, regions and
  event locations (DavidWever/home#332).
- On a region reach the rule graph clears every cached False above that region.
- An age counts for its location only where P1 advanced to it: a scenario that starts in or past
  the age, or whose cap is below it, has no `Advanced to <Age> in <Scenario>` entrance. ~~The cap is
  not asked of the scenario's own age region, because the advance it stands in for never asked it.~~
  Reversed by DavidWever/home#368: the unpaid `has_reached` asked the cap beside every paid age, so
  with it gone the scenario's age region has no advance past the cap, and `can_advance` above it is
  false.
- Only the paid age is a region. ~~The unpaid one the economy asks (`has_reached`) stays a rule while
  the economy does, since a paid age asks the economy (DavidWever/home#350).~~ Every price now asks
  the paid age, a building bought with *some* and a defence as well as a seeded building; ~~the
  unpaid `has_reached` stays a rule only for what can be built or trained at all
  (DavidWever/home#350).~~ Struck by DavidWever/home#368: nothing is asked unpaid, and
  `has_reached` is deleted.
- A route's advance is its age region, which pays for the age-up buildings and asks no other wood: a
  scenario whose age-up buildings stand advances with no wood at all (DavidWever/home#336, ruling of
  2026-12-23).
- ~~A route that needs no defence and reads `<Scenario>: Castle Age` pays that advance as the region
  does, out of the whole economy's easy food: a small part of one economy arrives before
  DavidWever/home#353.~~ Superseded by DavidWever/home#353: there is one economy, and a defence,
  every *some* price and housing read it, so a defence can pay a defence.
- A guard is a rule, not an event (DavidWever/home#350, R5). The loop it closes, guard to navy to
  economy to trade, settles in the sweep: an economy question asked while it is still being
  answered answers with its region.
- A scenario with a fixed force has no resource regions, as it has no building or age regions.
- Fielding and countering never read the unit regions: a unit handed over counts for its Own
  location, but fields no army (DavidWever/home#351).
- A unit with one way in is still a region, so the spoiler shows its path.
- A `trained at` entrance leaves the building's region, which pays for the building; its own rule
  asks the unit's *some* price, housing and age.
- A villager handed over or standing at the start counts for Own Villager of its sex, as one
  trained does (DavidWever/home#336, ruling of 2026-12-24). A villager job's location stays a rule,
  in the menu region, until DavidWever/home#367.
