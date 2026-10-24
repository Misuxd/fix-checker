# FIX Checker

An AI commit tester for Windows. After every Git commit it opens a real browser,
walks the path you describe plus your saved regression flows, and reports
**PASSED** or **FAILED** with where and why it stopped.

## Install

```bat
pip install -r requirements.txt
playwright install chromium
```

## Run

```bat
python main.py
```

First run: open **Settings**, paste your OpenAI API key, check the model name
(default `gpt-6-luna`), set your site's base URL, and pick your Git repo folder.
Your key is stored in `settings.json` next to the app and is only ever sent to
OpenAI.

## What you get

- **Home** - every test run with its result, search and filter chips.
- **Run Agent** - target path, fix + trajectory, regression checkboxes, live
  step log, and a result panel (PASSED/FAILED, where it stopped, failed test and cause).
- **Regression Tasks** - saved flows replayed after every commit.
- **Settings** - OpenAI key, model, base site URL, Git repo picker, auto-run switch.

The app polls your repo for a new commit every few seconds. When auto-run is on,
a new commit starts a test straight away.

Saved tasks, settings and history live in `tasks.json`, `settings.json` and
`history.json` next to the app.

## Project layout

| File | Purpose |
| --- | --- |
| `main.py` | start here |
| `fix_checker/app.py` | main window, sidebar, page switching, event pump |
| `fix_checker/page_home.py` | Home screen |
| `fix_checker/page_run.py` | Run Agent screen and result panel |
| `fix_checker/page_tasks_settings.py` | Regression Tasks and Settings screens |
| `fix_checker/agent_runner.py` | AI browser agent on a background loop |
| `fix_checker/git_monitor.py` | commit watcher |
| `fix_checker/models.py` | data models and helpers |
| `fix_checker/config.py` | paths and dark theme colors |
| `fix_checker/widgets.py` | styled widget helpers |

## Notes

- `browser-use` changes its API between versions. The runner tries the names
  each version uses and reports a clear error in the live log instead of
  crashing, so update the pinned version in `requirements.txt` if your install
  differs.
- The GUI has not been run here (no Windows desktop in the build sandbox), so
  expect to fine-tune spacing on first launch.
