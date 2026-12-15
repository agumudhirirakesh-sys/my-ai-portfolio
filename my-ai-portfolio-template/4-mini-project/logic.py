import pandas as pd

REQUIRED_COLUMNS = [
    "date", "exercise", "sets", "reps", "weight_kg", "duration_min", "effort"
]
NUMERIC_COLUMNS = ["sets", "reps", "weight_kg", "duration_min", "effort"]


def validate_workout_data(df):
    if df is None or df.empty:
        return False, "The CSV is empty."
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return False, "Missing required columns: " + ", ".join(missing)
    if df[REQUIRED_COLUMNS].isnull().any().any():
        return False, "Required columns contain missing values. Please clean the CSV."
    parsed_dates = pd.to_datetime(df["date"], errors="coerce")
    if parsed_dates.isnull().any():
        return False, "Some dates are invalid. Use YYYY-MM-DD format."
    for col in NUMERIC_COLUMNS:
        values = pd.to_numeric(df[col], errors="coerce")
        if values.isnull().any() or (values < 0).any():
            return False, f"{col} must contain non-negative numeric values."
    effort = pd.to_numeric(df["effort"], errors="coerce")
    if not effort.between(1, 10).all():
        return False, "effort must be between 1 and 10."
    if (pd.to_numeric(df["sets"]) <= 0).any() or (pd.to_numeric(df["reps"]) <= 0).any():
        return False, "sets and reps must be greater than zero."
    return True, "Workout data is valid."


def calculate_weekly_metrics(df):
    work = df.copy()
    work["date"] = pd.to_datetime(work["date"])
    work["sets"] = pd.to_numeric(work["sets"])
    work["reps"] = pd.to_numeric(work["reps"])
    work["repetition_volume"] = work["sets"] * work["reps"]
    work["week_start"] = (
        work["date"] - pd.to_timedelta(work["date"].dt.weekday, unit="D")
    ).dt.date
    result = (
        work.groupby("week_start", as_index=False)
        .agg(
            weekly_volume=("repetition_volume", "sum"),
            days_trained=("date", lambda x: x.dt.date.nunique()),
            workout_records=("exercise", "count"),
            average_effort=("effort", "mean"),
        )
    )
    result["weekly_volume"] = result["weekly_volume"].round(0).astype(int)
    result["average_effort"] = result["average_effort"].round(1)
    return result.sort_values("week_start").reset_index(drop=True)


def calculate_personal_bests(df):
    work = df.copy()
    work["weight_kg"] = pd.to_numeric(work["weight_kg"])
    work["reps"] = pd.to_numeric(work["reps"])
    weighted = work[work["weight_kg"] > 0]
    if weighted.empty:
        return pd.DataFrame(columns=["exercise", "best_weight_kg"])
    return (
        weighted.groupby("exercise", as_index=False)["weight_kg"]
        .max()
        .rename(columns={"weight_kg": "best_weight_kg"})
        .sort_values("exercise")
        .reset_index(drop=True)
    )


def calculate_consistency(df):
    return int(pd.to_datetime(df["date"]).dt.date.nunique())


def validate_ai_plan(plan, last_week_volume):
    if not isinstance(plan, list) or not plan:
        return False, "Plan must be a non-empty JSON array.", None
    required = {"day", "exercise", "sets", "reps"}
    total_volume = 0
    normalized = []
    for index, item in enumerate(plan):
        if not isinstance(item, dict) or set(item.keys()) != required:
            return False, f"Plan item {index + 1} must contain exactly day, exercise, sets, reps.", None
        if not all(isinstance(item[k], str) and item[k].strip() for k in ["day", "exercise"]):
            return False, f"Plan item {index + 1} has an invalid day or exercise.", None
        try:
            sets = int(item["sets"])
            reps = int(item["reps"])
        except (TypeError, ValueError):
            return False, f"Plan item {index + 1} sets and reps must be integers.", None
        if sets <= 0 or reps <= 0:
            return False, f"Plan item {index + 1} sets and reps must be positive.", None
        total_volume += sets * reps
        normalized.append({"day": item["day"], "exercise": item["exercise"], "sets": sets, "reps": reps})
    limit = float(last_week_volume) * 1.10
    if total_volume > limit + 1e-9:
        return False, f"Planned volume {total_volume} exceeds the 10% limit of {limit:.1f}.", None
    return True, f"Plan accepted: {total_volume} reps; maximum allowed is {limit:.1f}.", pd.DataFrame(normalized)


def build_ai_context(df, weekly, bests, user_note=""):
    latest_rows = df.copy()
    latest_rows["date"] = pd.to_datetime(latest_rows["date"])
    # Send a compact, relevant summary instead of the entire CSV.
    latest_week_start = weekly.iloc[-1]["week_start"]
    latest_rows = latest_rows[
        latest_rows["date"].dt.date >= latest_week_start
    ][["date", "exercise", "sets", "reps", "weight_kg", "duration_min", "effort"]]
    return {
        "latest_week": weekly.tail(2).to_dict(orient="records"),
        "latest_week_rows": latest_rows.head(40).astype({"date": str}).to_dict(orient="records"),
        "personal_bests": bests.to_dict(orient="records"),
        "note_present": bool(user_note.strip()),
    }
