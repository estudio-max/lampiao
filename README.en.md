# Lampião

Português: [README.md](README.md)

A local dashboard that shows **what needs your attention** across the projects you work on with AI agents: unsaved work, progress, routines that failed and credit usage. It works with any method (`STEPS.md`, OpenSpec, Spec Kit, Taskmaster, a plain task list). It produces a single HTML file and **never runs anything**: it only reads and suggests.

## What it looks like

Generated from fictional projects (`PYTHONPATH=. python docs/demo/gerar_demo.py --idioma en --fotos` rebuilds the images):

![Lampião dashboard as a dark desktop: projects as icons with state badges, a "Needs your attention" window on the right and a taskbar with the counters at the bottom](docs/img/en/capa.png)

<details>
<summary>More images: projects, balances and routines, one project window</summary>

![The project icons (type, progress, state as text and shape) and the details table](docs/img/en/projetos.png)

![Routine and balance windows per account, with a gauge of how many days are left](docs/img/en/saldos.png)

![A project window open over the desktop, with its tooltip, details and actions](docs/img/en/janela.png)

</details>

With JavaScript on, the dashboard also gets floating project windows, draggable icon order, quick search (`Ctrl+K` or `/`), "Hide" for items in your browser and an automatic refresh you can pause. Without JavaScript (or without CSS) everything is still there and readable, in the right order.

## Install

Requires Python 3.11 or newer.

```
pipx install git+https://github.com/estudio-max/lampiao
```

Without pipx: `python -m pip install git+https://github.com/estudio-max/lampiao`.

## First steps

```
mkdir -p ~/.config/lampiao
lampiao exemplo-config --idioma en > ~/.config/lampiao/config.toml   # edit: raizes = ["~/projetos"]
lampiao atualizar                                                    # collects and builds the dashboard
```

1. The example config is commented and already has `idioma = "en"` at the top; that is what makes the dashboard, the actions, the tray icon, `contexto`, the MCP server and the command-line messages come out in English. The only required key is `raizes`: the folders that hold your projects (each subfolder is a project). Config keys and commands keep their Portuguese names.
2. `lampiao atualizar` writes `status.json` and `painel.html` next to the `config.toml` (use `--pasta` for another folder; `--config` or `LAMPIAO_CONFIG` pick another config file).
3. Open `painel.html` in your browser.

The language comes from, in order: the `--idioma` option (on every command), the `LAMPIAO_IDIOMA` environment variable, the `idioma` key in `config.toml`, then `pt-BR`. Accepted values are `en` and `pt-BR`. Other commands: `lampiao agendar` (prints the scheduling command, creates nothing), `lampiao ocultar` (hides an action or project), `lampiao bandeja` (tray icon, needs `lampiao[desktop]`), `lampiao contexto` (short summary for agents) and `lampiao mcp` (read-only MCP server).

Dates come out as `2026-12-11 09:30` and numbers with a decimal point (`6.40 USD`). Action keys, such as the ones you give to `lampiao ocultar`, are the same in both languages, so something you hid in Portuguese stays hidden in English.

## Security and privacy

- Lampião **never runs** the commands it suggests; it only shows them. `lampiao agendar` only prints.
- API keys live **only in environment variables**. The config holds just the **name** of the variable (`chave_env`; a value that looks like a key is refused). The key is read at the last moment, goes only in the request header and never shows up in the config, `status.json`, the dashboard, logs or errors.
- A secret filter (URLs, `token=`, key prefixes) cleans the messages and blocks the write if anything suspicious is left.
- The dashboard is a single HTML file with no external resources; JavaScript is optional (one inline script under a hash-based content security policy, with no network access). `status.json` and the dashboard carry neither the machine name nor the SSH destination.

## License

MIT.
