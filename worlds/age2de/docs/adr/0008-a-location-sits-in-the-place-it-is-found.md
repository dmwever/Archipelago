---
status: accepted
---

# A location sits in the place it is found

A location sits in the region where it is found, and the rules sit on the entrances into regions:
the ways P1 gets there, asking about P1's items and prices (DavidWever/home#304, #336). The reason
is clarity, not speed: regions fill no faster than the tuned rules (DavidWever/home#303).

Buildings come first (DavidWever/home#348). Each scenario has a region per building it can have,
`Attila 1: Barracks`, entered by `Attila 1: Barracks standing` and `Attila 1: Barracks built`; the
built one, `Attila 1: Built Barracks`, by `Attila 1: Barracks paid for` and, where the options seed
it, `Attila 1: Barracks seeded`. Global `Barracks` and `Built Barracks` sit above them for the
locations that mean "anywhere": a Build location sits in its global built region, a Research
location in its own `<Tech> researched` region, entered from the building that researches it and,
for a handed-over tech, from the scenario that hands it over. One scenario opens the next through
`Complete <Scenario>`.

## Considered Options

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
- On a region reach the rule graph clears every cached False above that region, including an
  economy's remembered route answers.
