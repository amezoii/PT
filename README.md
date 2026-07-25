# Bodhi's Bricks

Load the LEGO sets you own, and get things to build out of everything in the pile.

Type in a set number and Bodhi's Bricks pulls the real part list from Rebrickable. Add
as many sets as you like — the parts are pooled into one combined inventory, and
every idea is matched against what you actually own. Each idea comes with a part
list (with photos and colours) and text build steps that name the specific bricks
to reach for.

Two idea engines:

- **Built-in build library** — 15 hand-written models (car, house, robot, plane,
  tower, dog, spaceship, boat, tree, furniture, bridge, mosaic, flower, chest,
  staircase) described in terms of *shapes* rather than part numbers, so they match
  against any collection. Free, offline, instant.
- **Claude** — sends a summary of your collection to the Claude API and gets back
  original models with step-by-step instructions, optionally themed
  ("space", "something for a five-year-old"). Costs a few cents per run.

Claude's ideas go through the same matcher as the built-in ones, so they also come
back with real part photos attached and are flagged if you're short a piece.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env     # then fill in your keys
./run.sh                 # http://127.0.0.1:8000
```

### Keys

| Variable | Needed for | Where to get it |
|---|---|---|
| `REBRICKABLE_API_KEY` | Looking up any real set | Free — [rebrickable.com/api](https://rebrickable.com/api/) → Account → API → generate key |
| `ANTHROPIC_API_KEY` | Claude-generated ideas | [console.anthropic.com](https://console.anthropic.com/) |

Neither is required to start. Without a Rebrickable key the app runs in **offline
mode** with three bundled sample sets (`demo1`, `demo2`, `demo3`) so you can try it
immediately. Without an Anthropic key the built-in build library still works, and
selecting the Claude engine falls back to it with a note explaining why.

## How it works

```
set number ──▶ Rebrickable ──▶ SQLite ──┐
                                        ├──▶ combined inventory ──▶ matcher ──▶ ideas
                          owned sets ───┘                             ▲
                                                        build library ┤
                                                        Claude ───────┘
```

The interesting part is the matcher. Rebrickable describes parts in free text
(`Brick 2 x 4`, `Plate Special 1 x 2 with Clip`, `Tyre 21mm D. x 12mm`), while a
build wants to say "four bricks of at least 8 studs". So:

1. **`partspec.py`** classifies each part name into a coarse shape — a `kind`
   (brick, plate, tile, slope, round, wheel, window, …) plus stud dimensions where
   they're meaningful. Specific kinds beat generic ones, so `Technic Brick 1 x 4`
   classifies as `technic` and `Plate Round 1 x 1` as `round`. Millimetre
   measurements on wheels and tyres are deliberately *not* read as stud dimensions.
2. **`builds.py`** describes each model as a list of shape requirements plus steps
   containing `{placeholder}` references to those requirements.
3. **`matcher.py`** allocates real inventory against the requirements, consuming
   the pool as it goes so one build can't claim the same brick twice. It tries an
   exact kind match first, then falls back to substitutes (a plate will stand in
   for a brick) and flags those in the UI. Requirements can be `optional`, so a
   missing windscreen doesn't make a plane unbuildable.
4. Steps are rendered with the allocated parts substituted in — and a repeated noun
   is absorbed, so `"Stand a {legs} brick on each foot"` becomes
   `"Stand a red 1x1 brick on each foot"`, not `"…brick brick…"`.

Anything not fully covered is still shown, with a coverage percentage and a
"short on" line, because being two tiles down usually doesn't stop you building.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/status` | Which integrations are configured |
| `GET` | `/api/sets` | Owned sets + collection summary |
| `POST` | `/api/sets` | Add a set by number (`{"set_num": "75192"}`) |
| `PATCH` | `/api/sets/{set_num}` | Set how many copies you own |
| `DELETE` | `/api/sets/{set_num}` | Remove a set |
| `GET` | `/api/search?q=` | Search sets by name |
| `GET` | `/api/inventory` | Combined part inventory |
| `POST` | `/api/ideas` | Generate ideas (`engine`: `templates`, `claude`, or `both`) |

Rebrickable responses are cached in SQLite for 30 days, so re-adding a set or
restarting the app doesn't re-hit the API.

## Tests

```bash
python3 -m pytest tests -q
```

35 tests covering the classifier, the matcher and its step rendering, the HTTP API
end to end against the offline catalog, and the Claude request/response wiring with
the API call stubbed. The Claude tests do not hit the network — they verify our
half of the contract (prompt construction, structured-output parsing, matching the
result back onto the inventory, refusal and parse-failure handling).

## Notes and limitations

- **Instructions are text, not diagrams.** They name the exact brick and where it
  goes, but there's no rendered step-by-step image. Real visual instructions would
  need a geometry model of each build, which is a much larger project.
- **The built-in builds are deliberately loose.** They're written to match a wide
  range of collections, which means they describe shape and placement rather than
  a single canonical model. Two people with different sets get recognisably
  different-looking cars.
- **`demo1`/`demo2`/`demo3` are invented sample data**, not the contents of any
  real set — they exist so the app is usable before you get an API key.
- Spare parts in a set's inventory are skipped, since they'd inflate the counts of
  small pieces.
