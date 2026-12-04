# The Perfect-10 Premium

**Why a flawless Pokémon card can cost ten times more than an almost-flawless one, and why that gap is shrinking.**

IS 445 Final Project (Part 3): a data-journalism article built with Streamlit + Altair.
**Author:** Panth Shah (group of 1)

- Live app: *https://is445-final-project-perfect10premium.streamlit.app/*
- Main file: [`app.py`](app.py)

## Data
| File | What it is | Source / license |
|---|---|---|
| `data/gemsnipe-card-sold-price-reference.csv` | Median eBay sold prices (raw, PSA 9, PSA 10) for 486 Pokémon cards | GemSnipe (2026), Zenodo, https://doi.org/10.5281/zenodo.22124729 (CC BY 4.0) |
| `data/context_grading_volume.csv` | Cards graded per year (trading card games vs. sports), 2022–2025 | Compiled by me from GemRate year-in-review figures reported by Sports Illustrated and Cllct (source URL on every row; 2022 values are estimates) |
| `data/context_pokeinvest_premiums.csv` | Typical PSA 10 ÷ PSA 9 premium by era and by gem rate | Compiled by me from PokéInvest (2026), https://www.pokeinvest.io/blog/psa-10-vs-psa-9-price-difference |

## Notebooks
- [`notebooks/final_project_part1.ipynb`](notebooks/final_project_part1.ipynb): dataset description and exploration
- [`notebooks/final_project_part2.ipynb`](notebooks/final_project_part2.ipynb): linked "viz for experts" dashboard

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
