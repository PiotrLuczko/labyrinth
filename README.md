# Labirynt

Polska wersja: [README.pl.md](README.pl.md)

A generator of a printed notebook game about walking through a labyrinth. One seed produces a complete A6 booklet:
the maze, monsters, locks and keys, page numbering, corridor drawings and a ready PDF for 4-up printing on A4.
The game text is in Polish.

Everything is deterministic: the same seed always gives the same copy.

![Four pages of the booklet: the rules, the dungeon entrance, a fight with a ghoul and a merchant](docs/images/pages.png)

The booklet ready to print can be downloaded from the [latest release](https://github.com/PiotrLuczko/labyrinth/releases/latest).

## Requirements

- Python 3.12+
- Chromium for Playwright (needed only for the PDF and the sprite preview)

## Installation

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/playwright install chromium
```

Or with `uv`:

```bash
uv venv
uv pip install -e ".[dev]"
.venv/bin/playwright install chromium
```

`playwright install chromium` downloads about 150 MB and is needed only once. If Chromium from another Playwright
project is already on the system, this step may skip itself.

## Running

Below are the module forms (`python -m …`), which work right after installing the dependencies. After
`pip install -e .` the same commands are also available as `labirynt-build`, `labirynt-validate` and so on.

### Full build → PDF

```bash
.venv/bin/python -m labirynt.pipeline.build
```

It writes three files to `out/`:

| file | what it is |
| --- | --- |
| `book.html` | the whole document as HTML, to look at in a browser |
| `labirynt-a6.pdf` | one A6 page per PDF page |
| `labirynt-a4-4up.pdf` | four A6 pages on an A4 sheet, with cut lines: **this is what you print** |

The build **fails on purpose** if validation finds even one error. A broken page reference would otherwise only show
up after printing and cutting a hundred sheets.

Options:

```bash
.venv/bin/python -m labirynt.pipeline.build --seed=12345
.venv/bin/python -m labirynt.pipeline.build --imposycja=reading
```

The default imposition is `cut-stack`: print all the sheets, stack them, cut them crosswise and you get four piles;
put one on top of the other and the pages are already in order. `reading` puts pages 1-2-3-4 on one sheet (handier
for a few sheets, but after cutting you have to order the pages by hand).

### Validation without generating the PDF

```bash
.venv/bin/python -m labirynt.pipeline.validate
.venv/bin/python -m labirynt.pipeline.validate --seed=1,2,3,42
```

Checks that every page can be reached, that the maze can be walked through, that the drawings match the arrows, that
moves can be reversed, and the numbering. Exit code 1 on any error.

### Playthrough simulation

```bash
.venv/bin/python -m labirynt.pipeline.play
.venv/bin/python -m labirynt.pipeline.play --seed=42 --runs=20000
.venv/bin/python -m labirynt.pipeline.play --trace=death --tail=40
```

A virtual player goes through the booklet seeing exactly as much as a person with the notebook in hand. It tells
whether the game can be finished *by playing*, not just structurally. `--trace` prints the record of a single run.

### Difficulty tuning

```bash
.venv/bin/python -m labirynt.pipeline.balance
.venv/bin/python -m labirynt.pipeline.balance --seed=1,2,3 --runs=400
```

Picks the starting HP for a seed so that about 72% of games are won. Copy the result by hand into `config/game.json`
(`player.startHp` / `player.maxHp`).

### Reference map

```bash
.venv/bin/python -m labirynt.pipeline.map
```

The maze in ASCII, the contents of the cells, the shortest way through and the content coverage, for checking by hand
that the generator has not produced nonsense.

### Sprite preview

```bash
.venv/bin/python -m labirynt.pipeline.sprites
.venv/bin/python -m labirynt.pipeline.sprites szczur,ghul
```

Writes `out/sylwetki.png`: each figure placed in a real corridor frame, at the scale it will be printed.

### Tests

```bash
.venv/bin/python -m pytest
.venv/bin/python -m pytest tests/test_maze.py -q
```

A full run takes a few minutes, because the simulation and tuning tests play thousands of games.

## Configuration

Everything lives in `config/game.json`: the seed, the maze size, the number of keys, the proportions of monsters and
traps, the player's HP. The file uses camelCase; the translation to Python names happens in
`labirynt/pipeline/load_config.py`.

## Replacing the drawings

The sprites in the code are placeholders. To replace one with your own drawing, put a file
`labirynt/art/sprites/<id>.svg` drawn in a 100×100 frame with (0,0) in the top left corner. It is picked up
automatically, with no code changes. `labirynt.pipeline.sprites` lists the identifiers.

## Code

The dependencies in the `labirynt/` package go one way: `pipeline → render → book → content → maze → rng`.
From `book/` down nothing looks at the maze grid: the renderer and the validator work on the `Book`, i.e. exactly what
the player holds in their hand.
