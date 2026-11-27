# NBA Player Projections: Front Office Trade Simulator

## Project Overview
This project is a machine learning pipeline designed to predict how recently traded or new-to-the-league NBA players will perform in a new team environment. Instead of relying on rigid historical aging curves, the engine utilizes a Delta-of-Deltas Random Forest architecture. It isolates a player's pure basketball fit by mathematically calculating the environmental shift (differences in Pace, Spacing, and Defensive Rating) between their origin team and their destination team. It features specialized sample weighting to accurately project elite/superstar talent trajectories without regressing them to role-player averages.

## Execution Instructions
Execute the following scripts in order from within the `scripts/` directory:

1. **Build the Database:** 
   Run `python fetch_comprehensive_stats.py`
   *This pulls 6 seasons (2021-2027) of advanced and traditional metrics from the NBA API to build the foundational dataset.*

2. **Train the Machine Learning Engine:**
   Run `python train_two_way_model.py`
   *This calculates the environmental differentials, applies superstar weighting, trains the Random Forest Regressor, and saves `comprehensive_model.pkl`.*

3. **Launch the Trade Simulator:**
   Run `python auto_demo.py`
   *Follow the terminal prompts to enter a player name and a destination team abbreviation. The simulator will output a highly granular front-office scouting report comparing current stats to projected stats.*

## Excluded Files Data Statement
Due to GitHub repository file size limits, the `nba_stats.sqlite` database and the local virtual environment (`venv/`) are intentionally excluded from this repository via `.gitignore`. 
* The `nba_stats.sqlite` database can be fully regenerated at any time by running the `fetch_comprehensive_stats.py` script.
