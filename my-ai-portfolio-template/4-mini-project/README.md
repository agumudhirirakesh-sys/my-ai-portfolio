# Fitness Log Progress Coach

AI-33 mini-project built with Streamlit, Pandas, and the Groq API.

## Objective
Track workout progress from a CSV training log and provide safe, motivating weekly feedback.

## Dataset
`data/workout_log.csv` is a synthetic sample dataset. Required columns:
`date, exercise, sets, reps, weight_kg, duration_min, effort`.

## Features
- CSV upload, preview, and validation
- Weekly repetition volume, training-day consistency, and personal bests
- Progress chart and weekly metrics
- Groq-generated weekly feedback and next-week plan
- Python validation that rejects a plan exceeding the previous week's volume by more than 10%
- API error and invalid-JSON handling
- Pain-related professional-care notice

## Volume definition
This project defines weekly repetition volume as `sets * reps`, summed across records.
The required plan schema contains `day`, `exercise`, `sets`, and `reps`, but no planned weight,
so repetition volume is the comparable measure for the 10% rule.

## Setup
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Create a local `.env` file based on `.env.example` and set `GROQ_API_KEY`.
Do not commit `.env`, `.streamlit/secrets.toml`, or any real API key.

## Run
```bash
streamlit run app.py
```

## AI workflow
1. Pandas computes all counts, totals, averages, and filters.
2. The app sends only a compact latest-week summary and relevant rows to Groq.
3. Groq returns a proposed plan.
4. Python parses and validates the plan and enforces the 10% volume limit.

## Model
`llama-3.3-70b-versatile` (Groq API). Availability may change; update the model name if needed.

## Testing
See `test-log.md`. Run:
```bash
python -m unittest -v
```

## Deployment
Follow the supplied GitHub + Streamlit Cloud guide. Set the main file path to
`mini_project/app.py` when deploying from the `my_ai_portfolio` repository.
Add `GROQ_API_KEY` in Streamlit Cloud → Advanced settings → Secrets.

Live app link: Add after deployment.
