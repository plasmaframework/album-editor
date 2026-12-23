# Sleeve

A record collection editor built with [Plasma](https://github.com/plasmaframework/plasma) in [Blood](https://blood-lang.org/). Browse eight fictional records, search by artist, pick a cover and save your own notes. The [tutorial](TUTORIAL.md) walks through one edit and shows how to add a new endpoint.

> **Early pre-alpha.** Anyone with access to the server can read, change or remove the albums. Use disposable data on a trusted machine. [Blood documents gaps in ownership checking and unaudited cryptography and TLS](https://github.com/anomalyco/blood/blob/v0.0.19/.github/SECURITY.md). Do not use in production.

![Sleeve showing Afterglow and the first four album covers](docs/shelf.jpg)

## Run it

Install [Blood 0.0.19](https://github.com/anomalyco/blood/releases/tag/v0.0.19), Git and a native compiler and linker. On Apple silicon, install the Xcode Command Line Tools. The initial build needs access to the pinned packages.

```sh
git clone https://github.com/plasmaframework/album-editor.git
cd album-editor
blood check
blood test
blood run app.main
```

Open [the collection](http://127.0.0.1:8055/albums). The first launch creates `sleeve.sqlite`. Removing the last record leaves an empty shelf. The samples have the good manners to stay gone.

With the [Plasma CLI](https://github.com/plasmaframework/plasma#get-started) installed, use `plasma dev` to recompile after edits, `plasma test` to run the tests and `plasma build` to create `bin/app`. Start it from the project root so it can find `public/`.

| Setting | Default | Purpose |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | Select a local IPv4 address. |
| `PORT` | `8055` | Use `8056` if Cirrus is already the BOSS. |
| `SLEEVE_DB` | `sleeve.sqlite` | Choose a private SQLite path outside the public directory. |

## Explore the example

- [Follow an edit](TUTORIAL.md) from the request to the saved row. Try the two-tab conflict and add a read-only route.
- [Routes](app/main.blood), [actions](app/actions.blood) and the [album store](app/library.blood) use the [pinned Plasma packages](app/package.blood). The app owns its schema, HTML and artwork.
- Search, sorting, editing and removal work through ordinary links and HTML forms. [Browser JavaScript](public/sleeve.js) adds a live preview and submits the sort selection.
- With a coding agent, start at [AGENTS.md](AGENTS.md). The project includes [setup](.agents/skills/plasma-start/SKILL.md), [routing](.agents/skills/plasma-routes/SKILL.md) and [data](.agents/skills/plasma-data/SKILL.md) skills.

## Checks and artwork

The [browser check](tests/browser.py) starts private servers and temporary databases. It covers the three browser engines with JavaScript on and off, includes narrow layouts, and verifies saved changes after restarting. Use Python 3.12 or later with Playwright installed for this optional development check.

```sh
mkdir -p bin
blood build app.main -o bin/app
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'playwright==1.66.0'
python -m playwright install chromium firefox webkit
python -B tests/browser.py
# With the Plasma CLI on PATH, replay the tutorial exercise too.
python -B tests/tutorial.py
```

The jackets and vinyl texture are included. The optional [artwork generator](art/press/main.blood) is a separate Blood workspace. Running `(cd art && blood run press.main --release)` regenerates the nine JPEGs in `public/`.

## Licence

[MIT](LICENSE) for the application, guide and original artwork. See [NOTICES.md](NOTICES.md) for Plasma, Blood and the bundled fonts.
