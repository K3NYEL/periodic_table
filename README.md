# Periodic Table

A desktop and web periodic table built with Python and Flet.

## Features

- 118 elements arranged by period and group, with category colors.
- Search by name, symbol, atomic number, category, phase, or block.
- Element selection with a scrollable properties panel.
- Collapsible icon sidebar and properties panel, with a compact atomic-number grid on narrow windows to avoid horizontal scrolling.
- Side-by-side comparison of up to four elements.
- Symbol, name, and category quizzes with score and streak tracking.
- Favorites and notes for elements.
- Light and dark themes, temperature units, and adjustable cell size.
- Favorites, notes, and preferences are saved to a local JSON file in the user's configuration directory.

## Routes

- `/` — periodic table and filters.
- `/search` — dedicated element search.
- `/element/{number}` — element details by atomic number.
- `/compare` — compare up to four elements.
- `/quiz` — practice symbols, names, and categories.
- `/favorites` — saved elements and notes.
- `/settings` — theme, temperature unit, and cell size.

## Requirements and running

Python 3.10 or later.

User data is stored in `periodic_table/preferences.json` under the OS configuration directory. For web deployments, this is the server's local file and is shared by users of that server.

The corrected halogen classifications and carbon sublimation point include source URLs in their element records. Other dataset properties do not yet have property-level provenance.


```bash
uv sync
uv run flet run
```

Run in a browser:

```bash
uv run flet run --web
```

## Tests

```bash
uv run pytest
```
