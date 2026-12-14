# Every command the project needs, in one place. Run `just` to list them.
# Install just: `brew install just` (macOS) or see https://just.systems

py := ".venv/bin/python"

_default:
    @just --list --list-heading $'Electricity demand forecast: commands\n' --list-prefix '  '

# Create .venv with the Python in .python-version and install the pinned libraries.
setup:
    python3 -m venv .venv
    {{py}} -m pip install --quiet --upgrade pip
    {{py}} -m pip install --quiet -r requirements.txt
    @echo "Ready. Run 'just test' to check it."

# Offline tests: no network, a few seconds.
test:
    {{py}} -m pytest tests/ -q

# Also the slow tests: the full model comparison gives the recorded results (about 25 minutes,
# twice that with TEAM_CSV set). Needs data/modeling_dataset.csv.
test-slow:
    {{py}} -m pytest tests/ -q --run-slow

# Download load (SMARD) and weather (Open-Meteo) to data/raw/. Safe to re-run: it resumes.
# The weather takes about 1.6 hours for the team's 24 points and 1.2 hours for the other 18;
# Open-Meteo's free daily limit allows about 9,000 calls a day, so all 42 take two days.
pull points="team":
    {{py}} -m scripts.pull {{points}}

# Build data/modeling_dataset.csv from data/raw/. Offline, under a minute.
dataset:
    {{py}} -m scripts.build_dataset

# The team's model comparison, rebuilt. Offline. About 25 minutes; `--quick` about 3.
reproduce *args:
    {{py}} -m scripts.reproduce {{args}}

# The project page's numbers: docs/data.js and docs/hours.js, from reports/ (and the dataset, for
# the demand history; without it the history already there is kept). Seconds. Commit both after.
site:
    {{py}} -m scripts.build_site

# Run the notebooks top to bottom, saving the outputs in place (`just notebooks 03` for one).
notebooks *which:
    {{py}} -m scripts.run_notebooks {{which}}
