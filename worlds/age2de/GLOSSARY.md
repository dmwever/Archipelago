# Ageipelago (age2de)

The Archipelago world for Age of Empires II: DE campaigns. This glossary covers how the logic
reasons about a scenario: what P1 can field, what beats what, and what the map yields.

## What logic models

A rule exists where reaching something costs an **item**. A condition P1 can meet with what it
already has - walking somewhere, seeing something, standing in an area - is free and gets no rule.

So when a scenario trigger carries a condition beyond the item, ask what item meeting it costs.
Water costs a Transport, the Ungirrads cost the Kereyids, a relic costs a Monk. Where the answer is
none, the item stays bare: clearing the units standing in front of a camp costs nothing, because
the scenario already handed P1 a force to do it with. Defeating a **player** is the different
thing, and it has its own defeat rules.

## Language

### Logic

**Rule**:
One condition the logic asks, and the `Rule` object that holds it: a leaf such as `Has`, or a tree
of them joined by `&` and `|`, usually under a `Named` label. Where several are Or'd together each
one is a rule - in prose, in docstrings, and in the identifiers holding them (`rules`, never
`ways`). /explain shows them as the lines a question opens to.
_Avoid_: way, ways

### Scenario

**P1**:
The scenario slot the person playing controls.
_Avoid_: the player, the human, the protagonist

**Player**:
Any other slot in a scenario, P2 to P8, named for what the campaign calls it (a faction or a
colour). Each is an ally or an enemy of P1, or is neutral and ignored by the logic.
_Avoid_: faction, side, player number or colour (as an identity), AP slot (the Archipelago sense)

**Scenario difficulty**:
How hard the seed's scenarios play, one of five levels named as the trap difficulties are:
easiest, standard, moderate, hard, legendary. Chosen per seed; the **lobby difficulty** no longer
decides it.
_Avoid_: AI difficulty, game difficulty, tier

**Lobby difficulty**:
The difficulty the person picks in the game's own menu before starting a scenario. Distinct from
the **scenario difficulty**, which overrides it for the AIs and triggers the seed controls.
_Avoid_: difficulty (unqualified)

**Seeded AI**:
A scenario AI script whose difficulty tests install has settled for the seed's **scenario
difficulty**, so the **lobby difficulty** no longer changes how it plays.
_Avoid_: baked AI, built AI, AI template

**AI override**:
A hand-written change to one scenario AI script at one **scenario difficulty**: a rule replaced,
removed or added. It is how a **seeded AI** plays differently from what its own difficulty tests
would give.
_Avoid_: AI patch, AI tweak, scaling

**Difficulty grant**:
Something a scenario gives **P1** only at some **scenario difficulties**: a tech, a unit, a
building or a change of diplomacy. Logic counts it as part of the scenario's starting state at the
difficulties that grant it.
_Avoid_: easy-mode bonus, tier grant

**Difficulty-dependent location**:
A location that exists only at some **scenario difficulties**, because a harder one removes what
it checks. Absent from the seed at the others, as a branch's locations are under the other
branching mode.
_Avoid_: tier-dependent location

**Difficulty trigger**:
A scenario trigger that fires only at some **scenario difficulties**: either it tests the
difficulty itself, or it waits for a **difficulty signal**. The seed's scenario difficulty
decides it, never the **lobby difficulty**.
_Avoid_: difficulty-conditional trigger, tier trigger

**AP difficulty trigger**:
A named trigger that stands in for one or more original **difficulty triggers** in an AP
scenario. It tests neither the difficulty nor a **difficulty signal**: the seed's **scenario
difficulty** keeps it or drops it, and sets its timer where it has one. As shipped, it plays as
standard.
_Avoid_: vanilla difficulty trigger (that is the original it replaces), AP trigger (unqualified)

**Difficulty header**:
The trigger that heads the **AP difficulty triggers** in an AP scenario. Every AP scenario has one,
even with no AP difficulty trigger under it. It lists the seed's **scenario difficulty** first in
the game's Objectives screen, so the person always sees which level they are playing.
_Avoid_: difficulty objective, difficulty banner

**Difficulty signal**:
A signal a scenario's AI sends only because of the difficulty, from a rule that tests nothing
else. A signal the AI sends at every difficulty, with only its timing changed, is not one.
_Avoid_: easy-mode signal, hard-mode signal

**Fixed-force scenario**:
A scenario fought only with what it hands P1: no base, no villagers, no economy and no age to
advance to. A villager job never counts one.
_Avoid_: no-economy scenario, army scenario

**Completed**:
A scenario P1 has beaten in game. Only winning the scenario completes it: a checked **Victory
location** does not, whoever checked it. Completed is set once and never undone. It opens the
door to the next scenario, counts toward the goal, and lets every later run of that scenario
declare victory. Only a scenario is completed; a location is **checked**.
_Avoid_: beaten (as a status), won, done, finished

**Victory location**:
The location a scenario sends when it is won. Like any location it can be **checked** without
being won: released, collected, or sent from another run. It never makes a scenario
**completed**.
_Avoid_: victory (alone, when the location is meant), goal

**Scenario item**:
An item that hands P1 objects already placed on the scenario's map. Objects the original campaign
leaves to Gaia stay Gaia's until it arrives, cannot be captured, and are never counted as any
**player**'s.
_Avoid_: grant, gift, reinforcement, granted (in this sense)

**Item group**:
A named set of items a player can type in place of item names: in hints, and in yaml options that
accept groups, such as `local_items` and plando (`start_inventory` does not). An item can sit in
several. The Tech, Unit and Building groups also
prefix their items' names. Unit covers unit lines, unit upgrades, unit buildings and villager
professions.
_Avoid_: item kind, category

**Location group**:
A named set of locations, used the same way as an _Item Group_ for location hints and yaml options such as
`exclude_locations`.

**Mercenary**:
An item that, inside its own scenario, is a **scenario item**: it hands P1 units already in the
scenario, and those units are cavemanified like any other P1 unit (the villagers excepted). This
is the only sense in which a mercenary counts in logic.
_Avoid_: muster (that is the pavilion spawn, below)

**Muster**:
The one-time spawn a mercenary's **seat** at the pavilion produces. It is never counted in logic,
and the units it spawns are kept from being cavemanified.
_Avoid_: mercenary (when the spawn is meant), mercenary units (when counting what logic can rely
on)

**Seat**:
One of the pavilion's four buttons that offers a mercenary; researching it musters that mercenary.
_Avoid_: camp

### Economy

**Villager job**:
The form a villager takes while working: Shepherd, Hunter, Lumberjack, Repairer and so on. P1
owns one by having a villager start that work in a scenario, which needs the villagers and the
thing worked in that same scenario. Sheep count only in the base or the open; every other
resource counts wherever it is. The item that permits a job is its **profession**.
_Avoid_: profession (when the job or its location is meant), gatherer type

**Resource scan**:
The count of each resource a scenario's map holds, by area: gold, stone, hunt, sheep, berry
bushes, shore fish, deep fish, oysters, whales and relics. It alone says whether a scenario has a
resource. It counts no trees, so every scenario is taken to have wood; a per-scenario wood limit
means adding a tree count to the scan.
_Avoid_: resource flags, starting resource flags

**Economy route**:
One route by which P1 brings a resource in: a **producer** (villagers on a job, Fishing Ships, Trade Cogs,
Trade Carts, or something a scenario provides) that **yields** one or more resources once its
**economy seed** is met. A route yields at one of two strengths: **some** (enough to pay an
economy seed once, such as a few villagers chopping with no base) or **at scale** (enough to keep
paying).
_Avoid_: economy (when one route is meant), income, source (unqualified)

**Easy source**:
A route yielding a resource at scale, with its economy seed met. Only an easy source pays a
location's price.
_Avoid_: income, steady supply

**Economy seed**:
Everything a route's producer needs before it starts yielding: resources gathered or banked,
buildings, access such as water or a trade partner's dock, villagers (any number), or a scenario's own
grant. A bundle, not a pile, and particular to its route. Its resources may come from any route
already yielding them, at either strength, so one route can seed the next. A route's needs are its
operating input and never its capital: they say what must already be yielding before the producer
runs, and never buy the building it stands in, which does not exist yet. That building is capital,
funded from outside the economy by a **seed item** or by _some_ wood. An age the producer waits on is
capital the same way, at the age's one price (see **Age price**).
_Avoid_: seed (alone: it is the Archipelago generation seed), seed resources, starting resources
(when the whole bundle is meant)

**Age price**:
What reaching an age costs P1, the same wherever the age is asked, whether as a location or as
something another rule stands on: Feudal is _some_ food or its seed item, Castle is food at scale
and _some_ gold, Imperial is food and gold at scale. An age the scenario starts in or past costs
nothing, which is where a Castle Age economy opens. Nothing may ask an age without its price.
Reaching an age also pays for the advance into it: a Town Center, and the age-up requirement of the
age before, each standing or paid for. An age started in or past needs no advance.
_Avoid_: age cost (the in-game numbers), age-up requirement (the two buildings), climb (say advance)

**Seed item**:
An item granting the starting resources one building or age costs, so it is paid for from
outside the economy: the Town Center items and the villagers' food for the base, one wood item
each for the Lumber Camp, Mule Cart, Dock and Market - the buildings that can open an economy from
nothing - and the Feudal Age Food for the age trade, Fish Traps and market trade wait on. A building that only opens a resource inside an economy already running (Mining Camp,
Mill, Folwark, Monastery) has none; its route needs _some_ wood instead. A building standing at
the start asks for no seed item, and one is pooled only where a route under the seed's options can
use it. A building whose seed item is not pooled is funded like a Mill: a Dock with partner trade
off is a plain dropsite whose villager routes need _some_ wood.
_Avoid_: Town Center resources (when every seed item is meant), starting resources, seed (alone)

**Defence**:
What P1 builds or trains to hold resources out on the map: a wall with a tower, a strongpoint
(Castle, Fortified Church, Krepost, Donjon, or a second Town Center), a Dock on a shoreline, or,
on open ground only, an army of any land military line.
A route needs one only to work ground **at scale**; a route of _some_ walks out, takes what it
needs and comes home, so open ground costs it nothing. A defence pays for itself where it is
asked, out of _some_ of what it costs, so the stone on open ground can buy the wall that then
holds it. The Castle is the exception: it always needs easy stone, except where it holds stone,
which _some_ stone still buys. A defence of an age the scenario starts below also pays the advance
into it (see **Age price**), out of the economy that runs without a defence. An army pays _some_ of
a building to train it in, unless one stands. One standing at the start is no defence: what it guards is already the base's ground.
Nor is an army P1 starts with or is granted: that is the scenario's plan, not a garrison.
_Avoid_: fortification (when the paid build is meant), the base's Town Center as a strongpoint,
guard (that is the trade sense, below)

**Base**:
A Town Center P1 can turn out villagers from: one standing at the start, or one P1 puts up, paid
for by the starting Town Center resources and stood on ground P1 can reach. It also takes the food
to train the first villagers and the Villager Line, even where villagers already stand. The base
is the economy seed of villagers gathering at scale: one route's economy seed, not the economy
itself. Its Town Center is also a dropsite, so a route on the base never asks again for a dropsite
the Town Center already is. The base buys the first villagers only; training more is _some_ food that every route
standing on the base needs, and the room for them is **housing**.
_Avoid_: Town Center (when the base is meant), camp, having villagers, economy

**Housing**:
The room P1 has to field units past those already standing. It is a resource of the economy
routes, but never an item resource. _Some_ housing is room for a unit or a few, and only a
scenario grants it. Housing at scale comes from a Houses route, paying for buildable Houses with
_some_ wood, from a civilisation that builds no Houses, for nothing, or from a scenario grant that
fills the population limit. A fixed-force scenario trains nothing and asks none. A unit P1 trains needs
_some_ housing; units at scale need it at scale: a route whose producer is trained, and every
force P1 fields. A unit already standing needs none.
_Avoid_: House (when the room is meant), population, pop cap

**Trade partner**:
A player whose market or dock P1 can actually trade with: an ally, or an opponent whose market or
dock is left standing and is either undefended, guarded by ruling, or belongs to an opponent P1 can
defeat. A market that exists but is out of practical reach is not a trade partner's.
_Avoid_: trading ally (when an opponent may be meant)

**Guard**:
Holding the trade route to one opponent's market or dock open against its owner, instead of
defeating the owner first. Ruled per player and building, hand-written per scenario, and paid in
routes of _some_: a guard is never paid at scale, so it can open a route that has no base behind
it. A guarded building opens on its guard or on its owner's defeat, whichever comes first.
By ruling, a guard may instead be another way its owner lets P1 trade, such as an alliance; that
asks whatever the alliance costs, not routes of _some_.
_Avoid_: escort, protect, defend (when the trade route is meant)

**Basic guard**:
The guard that asks no counters to the owner's forces. For a dock, P1 can keep some navy on the
water, the same ability that protects P1's own boats at sea. For a market, P1 can hold open ground
with some army; fortifications do not count, since the carts' route moves. Either is paid in routes
of _some_.
_Avoid_: naval guard (when counters to the owner's navy are meant), escort

**Partner trade**:
Gold or wood earned by sending trade carts to a trade partner's market or trade cogs to its dock.
One thing whichever route it takes. Trade is not gathering and asks no base itself: cogs bring
their own wood home, and carts run on wood from any easy source.
_Avoid_: ally trade, trade cogs, trade carts (when both are meant), trading

**Market trade**:
Buying and selling resources at P1's own market.
_Avoid_: ally trade, bartering

### Combat

**Opponent**:
A player who is an enemy of P1.
_Avoid_: enemy faction

**Defeat**:
P1 can overcome an opponent's army and take its ground. A defeated opponent's buildings may still
be standing.
_Avoid_: beat, kill

**Counter**:
A unit line that the logic accepts as beating a target line on its own, by killing it, or for a
faith line by converting it.
_Avoid_: answer, check, beat

**Sponge**:
A unit that beats a target by soaking its fire rather than killing it; it counts only when
fielded alongside a military line that deals the damage. The **Ram** is the only sponge.
_Avoid_: tank, meat shield

**Ram**:
A building-breaker that cannot fight soldiers, only buildings and siege: the Battering Ram line,
or the Armored Elephant line that stands in for it among elephant civilisations.
_Avoid_: siege (when only the ram is meant)

**Faith line**:
A unit line that converts rather than kills: the Monk and the Missionary.
_Avoid_: monk line (when the Missionary is meant too), religious units

**Anti-unit siege**:
The clumsy siege that fights armies: the mangonel, bombard cannon and rocket cart lines. The
scorpion is deliberately not one; it is easy enough to use that it counts as an ordinary counter.
Distinct from building-breaking siege such as rams and trebuchets.
_Avoid_: siege (unqualified, when only anti-unit siege is meant)

### Locations

**Registered location**:
A location the current scenario can check: a scenario objective, or a global tech, building, unit
or age location that is still achievable in this scenario. A global location already granted at
start, or out of the civ's reach, is not registered here, even when another scenario checked it.
A checked location the server reports that is not registered is expected, not an error.
_Avoid_: existing location, known location

**Withheld tech**:
A tech below the age a scenario opens in that P1 does not start with, though vanilla would have
granted it. Find Items withholds every such tech that is a location, Only Find Units every such
upgrade tech that is a location, and caveman every such upgrade tech. Start In Dark Age withholds
everything. A tech that is not a location is withheld only by Start In Dark Age; otherwise P1
starts with it.
_Avoid_: locked at start, held back

**Bonus tech**:
A tech a civ bonus researches for free when P1 completes its age, on a real advance or one XS sets.
The civ cannot research it at a building. A scenario offers it only if the run advances into that
age; one that opens in it under Vanilla never obtains it, and one whose start state advances
through it starts with it researched. Only the Franks farm techs are bonus techs so far.
_Avoid_: free tech, age-up bonus tech

**Checked**:
A location the AP server records as collected. Global and permanent: it outlives the scenario that
checked it, and every later scenario sees it checked. The game holds it per **registered location**
as `scenarioComplete` (checked in the run now playing) or `serverComplete` (the client has
acknowledged it), and learns it from `locations.xsdat`.
_Avoid_: completed, done, collected

**Scouted**:
The client knows what item sits at a location and its classification (progression, useful, filler).
The client scouts every one of the slot's locations when it connects, so scouted says nothing about
hints.
_Avoid_: hinted, known

**Unlocked**:
The AP item for a thing has been received. Global and permanent like **checked**, and independent
of it: the item that unlocks a tech and the item sitting at that tech's location are two different
items, and either can arrive first.
_Avoid_: received (where the thing is meant rather than its item), owned

**Researched**:
P1 has researched a tech in the run now playing. Per-run, rebuilt from nothing by `initTech` at
every scenario start, so it is false for techs whose location is already **checked**. Checking a
tech location requires researching it; being **checked** does not mean it is researched here.
_Avoid_: checked, learned

**Active**:
A tech's effect is applied in the run now playing. Per-run like **researched**. It needs the tech
**unlocked**, and under Must Research or for any upgrade it needs it **researched** in this run as
well. Under Unitsanity Items Upgrades, a shuffled upgrade also needs the **unit row** of the tier
it upgrades into unlocked; until then it stays researchable and its effect waits (ADR 0007). A tech with no effect
counts as active, because there is nothing left to wait for.
_Avoid_: applied, granted, done

### Units

**Unit row**:
The entry the installed unit table holds for one unit: which location owning it checks, which
line it belongs to, which items unlock it, and whether any civilisation in the seed can train it.
One row per unit, not per line.
_Avoid_: unit entry, unit record

**Granted-only row**:
A unit row for a unit no civilisation in the seed can train, so only a scenario or a mercenary
muster hands one over. It has no line and no items, which makes it unlocked from the start;
owning one is still its own check. Heroes and escorts are always granted-only. Being granted-only
says nothing about whether the game has a train button for the unit, and a granted-only unit is
never one the player may train.
_Avoid_: hero row, untrainable row (that is the per-civ flag, a different thing)

**Cavemanify**:
What caveman does to a unit P1 owns: replace it with the best tier of its own line P1 has
unlocked, or a Militia if none is. Items for the line raise it again, but never past its
**original unit**. Every unit of P1's is subject to it, trained or not; a trained unit stays as it
is only because its items had to arrive before it could be trained. Which units are exempt is
**caveman-exempt**, below.
_Avoid_: knockdown, downgrade

**Original unit**:
The unit a cavemanified unit was before caveman replaced it. Items for its line raise it back up
to its original unit, never past it.
_Avoid_: ceiling

**Restore**:
Bring a cavemanified unit back to its **original unit**: its line's items have arrived and, when
the seed shuffles it, so has the upgrade tech that makes it. A unit the scenario hands P1 counts
toward a rule under caveman only once it can be restored.
_Avoid_: un-caveman, recover, survive (the code's `survives_caveman` is "caveman is off, or it can
be restored")

**Caveman-exempt**:
A unit row cavemanify leaves alone. Two code paths set it, and only one of them is named for it:
`UnitData.is_caveman_exempt` covers the villager lines, while `UnitData.owned_type_row` writes
`exempt=True` outright and never consults it — which is how heroes, escorts, the villager job
rows and the granted-only rows come to be exempt. Editing `is_caveman_exempt` therefore moves
only part of the set.

Measured, not inferred ([#46](../../.scratch/playtest/spikes/46/README.md) run 2, all 107 rows of
one seed's table probed on land and on water): 40 rows exempt — 22 villager rows and 18
granted-only rows — and a 41st left alone because it _is_ the target, the Militia. **No ship and
no cart is exempt.** Every other row becomes a Militia created on the tile the original stood on,
water included; nothing is destroyed.
_Avoid_: immune (that is the mercenary pavilion's separate protection, `MercenarySpawn.xs`)

**Scenario exemption**:
A unit type one scenario keeps out of caveman's reach, where the same type is cavemanified
everywhere else. `connections/ScenarioCavemanExemptions.py` names them per scenario;
`ScenarioUnitLogic.is_granted` drops the **restore** gate for them in that scenario, and
`/install` renders the matching `CavemanExemption()` into `UnitData.xs`, one
`if (scenarioId == …)` block calling `ExemptUnitTypeFromCaveman`. It is for a unit the scenario's
own objective _is_, not one its army merely wants: Joan 2's and Genghis 4's Trade Carts are
driven somewhere, and a Militia cannot be.
_Avoid_: caveman-exempt (that is the unit table's per-row flag, the same word for a wider set)

### Client

**Ping flag**:
One of the four booleans in the ping the client writes to `AP.xsdat`, each enabling a single XS
rule for that tick: Send Items `ReadItems`, Free Locations `MarkServerLocations`, Send Mercenaries
`ReadMercenaries`, Send Messages `ReadMessages`. All four rules end in `xsDisableSelf`, so a flag
buys one run and no more, and the handler owning that channel raises it again while the game has
not acknowledged the work. Three handlers derive theirs from outstanding state: `in_flight`,
`is_message_sending`, and `queue_serial` against the packet's `acked_queue_serial`.
`LocationHandler` stores a boolean instead, because what it wants back is a re-read of a file the
game already holds rather than a transfer. The completion bool written beside them is not one: it
calls `AnnounceVictory` and enables no rule.
_Avoid_: armed flag, arming (that is what a flag does to a rule, not a name for the flag)
