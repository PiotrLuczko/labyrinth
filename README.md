# Labirynt

Generator drukowanej gry-notesu o chodzeniu po labiryncie. Z jednego ziarna
powstaje kompletna książeczka A6: labirynt, potwory, zamki i klucze, numeracja
stron, rysunki korytarza i gotowy PDF do wydruku 4-up na A4.

Wszystko jest deterministyczne — to samo ziarno zawsze daje ten sam egzemplarz.

## Wymagania

- Python 3.12+
- Chromium dla Playwrighta (potrzebny tylko do PDF-a i podglądu sylwetek)

## Instalacja

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/playwright install chromium
```

Albo z `uv`:

```bash
uv venv
uv pip install -e ".[dev]"
.venv/bin/playwright install chromium
```

`playwright install chromium` pobiera ~150 MB i wystarczy raz. Jeśli w systemie
jest już Chromium z innego projektu Playwrighta, ten krok może się pominąć sam.

## Uruchamianie

Poniżej wersje modułowe (`python -m …`) — działają zaraz po instalacji zależności.
Po `pip install -e .` te same polecenia są dostępne jako `labirynt-build`,
`labirynt-validate` i tak dalej.

### Pełny build → PDF

```bash
.venv/bin/python -m labirynt.pipeline.build
```

Powstają trzy pliki w `out/`:

| plik | co to jest |
| --- | --- |
| `book.html` | cały dokument w HTML — do obejrzenia w przeglądarce |
| `labirynt-a6.pdf` | jedna strona A6 na stronę PDF-a |
| `labirynt-a4-4up.pdf` | cztery A6 na arkuszu A4, z liniami cięcia — **to się drukuje** |

Build **celowo pada**, jeśli walidacja znajdzie choć jeden błąd. Zerwany
odsyłacz wychodzi na jaw dopiero po wydrukowaniu i pocięciu stu kartek.

Opcje:

```bash
.venv/bin/python -m labirynt.pipeline.build --seed=12345
.venv/bin/python -m labirynt.pipeline.build --imposycja=reading
```

Domyślna imposycja to `cut-stack`: drukujesz wszystkie arkusze, układasz w stos,
tniesz na krzyż i dostajesz cztery słupki — po położeniu jednego na drugim
strony są już po kolei. `reading` kładzie strony 1-2-3-4 na jednym arkuszu
(wygodniejsze przy kilku kartkach, ale po cięciu trzeba układać ręcznie).

### Walidacja bez generowania PDF-a

```bash
.venv/bin/python -m labirynt.pipeline.validate
.venv/bin/python -m labirynt.pipeline.validate --seed=1,2,3,42
```

Sprawdza osiągalność stron, przechodzalność, zgodność rysunku ze strzałkami,
odwracalność przejść i numerację. Kod wyjścia 1 przy jakimkolwiek błędzie.

### Symulacja rozgrywki

```bash
.venv/bin/python -m labirynt.pipeline.play
.venv/bin/python -m labirynt.pipeline.play --seed=42 --runs=20000
.venv/bin/python -m labirynt.pipeline.play --trace=death --tail=40
```

Wirtualny gracz przechodzi książeczkę, widząc dokładnie tyle, co człowiek
z notesem w ręku. Mówi, czy gra jest do przejścia *grając*, a nie tylko
strukturalnie. `--trace` wypisuje zapis pojedynczego przebiegu.

### Strojenie trudności

```bash
.venv/bin/python -m labirynt.pipeline.balance
.venv/bin/python -m labirynt.pipeline.balance --seed=1,2,3 --runs=400
```

Dobiera startowe HP dla ziarna tak, żeby trafić w ~72% wygranych. Wynik
przepisujesz ręcznie do `config/game.json` (`player.startHp` / `player.maxHp`).

### Mapa referencyjna

```bash
.venv/bin/python -m labirynt.pipeline.map
```

Labirynt w ASCII, zawartość pól, najkrótsze przejście i pokrycie treści —
do ręcznego sprawdzania, czy generator nie zrobił bzdury.

### Podgląd sylwetek

```bash
.venv/bin/python -m labirynt.pipeline.sprites
.venv/bin/python -m labirynt.pipeline.sprites szczur,ghul
```

Zapisuje `out/sylwetki.png` — każda figura osadzona w prawdziwym kadrze
korytarza, w skali, w jakiej pójdzie do druku.

### Testy

```bash
.venv/bin/python -m pytest
.venv/bin/python -m pytest tests/test_maze.py -q
```

Pełny przebieg trwa kilka minut, bo testy symulacji i strojenia puszczają
tysiące rozgrywek.

## Konfiguracja

Wszystko siedzi w `config/game.json` — ziarno, rozmiar labiryntu, liczba kluczy,
proporcje potworów i pułapek, HP gracza. Plik jest w camelCase; tłumaczenie na
nazwy pythonowe dzieje się w `labirynt/pipeline/load_config.py`.

## Podmiana rysunków

Sylwetki w kodzie to placeholdery. Żeby podmienić którąś na własny rysunek,
połóż plik `labirynt/art/sprites/<id>.svg` narysowany w układzie 100×100
z punktem (0,0) w lewym górnym rogu. Zostanie użyty automatycznie, bez zmian
w kodzie. Identyfikatory wypisuje `labirynt.pipeline.sprites`.

## Układ kodu

```
labirynt/
  rng.py          deterministyczny mulberry32 — źródło całej powtarzalności
  util.py         zaokrąglanie, zbiory z kolejnością, odmiana liczebników
  maze/           siatka, generacja korytarzy, zamki i klucze
  content/        bestiariusz, teksty, rozmieszczanie treści po polach
  book/           graf widoków, numeracja stron, walidacja, symulator, balans
  art/            parametryczny rysunek korytarza i sylwetki (SVG)
  render/         strona → HTML, materiały wstępne, arkusz stylów do druku
  pipeline/       polecenia CLI, PDF przez Chromium, imposycja 4-up
```

Kierunek zależności jest jednostronny: `pipeline → render → book → content → maze → rng`.
Od `book/` w dół nikt nie patrzy na siatkę labiryntu — render i walidator
pracują na `Book`, czyli dokładnie na tym, co gracz ma w ręku.
