import json
import os
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from logic import (
    REQUIRED_COLUMNS,
    calculate_weekly_metrics,
    calculate_personal_bests,
    calculate_consistency,
    validate_workout_data,
    validate_ai_plan,
    build_ai_context,
)

load_dotenv()

st.set_page_config(
    page_title="Fitness Log Progress Coach",
    page_icon="💪",
    layout="wide",
)

st.title("💪 Fitness Log Progress Coach")
st.caption("Understand your training history and plan your next week safely.")

st.info(
    "This app provides general fitness tracking and motivational feedback. "
    "It does not provide medical, injury, or supplement advice."
)

with st.sidebar:
    st.header("About")
    st.write("Upload a workout CSV to explore your training progress.")
    st.write("Required file: date, exercise, sets, reps, weight_kg, duration_min, effort")
    st.caption("Synthetic sample data is available in the project's data/ folder.")

uploaded_file = st.file_uploader("Upload your workout log (CSV)", type=["csv"])

if uploaded_file is None:
    st.write("### Try the sample dataset")
    sample_path = os.path.join("data", "workout_log.csv")
    if os.path.exists(sample_path):
        if st.button("Load sample workout_log.csv"):
            st.session_state["workout_df"] = pd.read_csv(sample_path)
    st.stop()

try:
    uploaded_file.seek(0)
    df = pd.read_csv(uploaded_file)
except Exception as exc:
    st.error(f"Could not read this CSV file: {exc}")
    st.stop()

if df.empty:
    st.error("The uploaded CSV is empty. Please upload a file containing workout records.")
    st.stop()

valid, message = validate_workout_data(df)
if not valid:
    st.error(message)
    st.stop()

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df = df.dropna(subset=["date"]).copy()
if df.empty:
    st.error("No valid workout dates were found.")
    st.stop()

st.success(f"Loaded {len(df)} valid workout records.")
st.subheader("Workout data preview")
st.dataframe(df, use_container_width=True)

weekly = calculate_weekly_metrics(df)
bests = calculate_personal_bests(df)
consistency = calculate_consistency(df)

st.subheader("Progress overview")
c1, c2, c3 = st.columns(3)
c1.metric("Workout records", f"{len(df)}")
c2.metric("Days trained", f"{consistency}")
c3.metric("Training weeks", f"{len(weekly)}")

left, right = st.columns(2)
with left:
    st.subheader("Weekly training volume")
    if not weekly.empty:
        st.line_chart(weekly.set_index("week_start")["weekly_volume"])
    else:
        st.write("Not enough data to display weekly volume.")

with right:
    st.subheader("Personal bests")
    if bests.empty:
        st.write("No personal-best information available.")
    else:
        st.dataframe(bests, use_container_width=True, hide_index=True)

st.subheader("Weekly metrics")
st.dataframe(weekly, use_container_width=True, hide_index=True)

st.divider()
st.header("🤖 AI weekly coach")

# Pain-related wording gets a professional-care notice; the app does not diagnose.
pain_terms = ["pain", "injury", "hurt", "swelling", "sharp ache"]
user_note = st.text_area(
    "Optional note for your coach",
    placeholder="Example: I completed my workouts consistently this week.",
)
if any(term in user_note.lower() for term in pain_terms):
    st.warning(
        "You mentioned pain or a possible injury. Please stop any activity that worsens "
        "symptoms and consult a qualified healthcare professional. This app cannot provide "
        "medical or injury advice."
    )

api_key = None
try:
    api_key = st.secrets.get("GROQ_API_KEY")
except Exception:
    api_key = None
api_key = api_key or os.getenv("GROQ_API_KEY")

if not api_key:
    st.warning(
        "Groq API key not found. Add GROQ_API_KEY to your local .env file "
        "or Streamlit Cloud Secrets to enable AI feedback."
    )
else:
    if st.button("Generate weekly progress summary and next week's plan", type="primary"):
        if weekly.empty:
            st.error("There is not enough workout history to generate a weekly plan.")
        else:
            last_week = weekly.iloc[-1]
            previous_week = weekly.iloc[-2] if len(weekly) > 1 else None
            context = build_ai_context(df, weekly, bests, user_note)

            prompt = f"""
You are a safe, encouraging fitness log assistant.
Use ONLY the supplied workout statistics. Do not invent measurements.
Do not give medical, injury, or supplement advice.
If the note mentions pain or injury, tell the user to consult a qualified professional.

Return ONLY a valid JSON array. Do not write any introduction,
summary, explanation, or markdown code fences.

Each array item must contain exactly these four keys:
day, exercise, sets, reps.


Example:
[
  {{
    "day": "Monday",
    "exercise": "Squat",
    "sets": 3,
    "reps": 10
  }}
]


Use only exercises from the supplied workout history.
Return at least one plan item.
All sets and reps must be positive integers.
Rules:
- Use exercises found in the supplied workout history.
- Use realistic sets and reps.
- Planned total repetition volume (sum of sets * reps across all plan items)
  must not exceed 110% of the latest week's repetition volume.
- The Python application will independently validate this limit.
- Do not include markdown fences.

Workout context:
json.dumps(context, ensure_ascii=False, default=str)
User note:
{user_note}
"""
            try:
                client = Groq(api_key=api_key)
                response = client.chat.completions.create(
    messages=[
        {"role": "system", "content": "Follow the user's application safety instructions."},
        {"role": "user", "content": prompt},
    ],
    model="openai/gpt-oss-120b",
    temperature=0.3,
)
                
                raw = response.choices[0].message.content.strip()
                if raw.startswith("```"):
                    raw = raw.strip("`")
                    if raw.lower().startswith("json"):
                        raw = raw[4:].strip()
                plan = json.loads(raw)
                last_volume = float(last_week["weekly_volume"])
                ok, plan_message, plan_df = validate_ai_plan(plan, last_volume)
                if not ok:
                    st.error(f"AI plan rejected: {plan_message}")
                else:
                    st.subheader("Weekly progress summary")
                    st.write(
                        f"Your latest recorded week had {int(last_week['weekly_volume'])} "
                        f"repetitions across {int(last_week['days_trained'])} training days. "
                        "Keep focusing on consistent, controlled training."
                    )
                    st.subheader("Next week's plan")
                    st.dataframe(plan_df, use_container_width=True, hide_index=True)
                    st.success(plan_message)
                    st.download_button(
                        "Download plan as JSON",
                        data=json.dumps(plan, indent=2),
                        file_name="next_week_plan.json",
                        mime="application/json",
                    )
            except json.JSONDecodeError:
                st.error("The AI returned invalid JSON. Please try again.")
            except Exception as exc:
                st.error(f"Groq API request failed: {exc}")

st.caption(
    "Volume definition used by this project: repetition volume = sets × reps, "
    "summed across workout records. This makes the 10% plan check comparable to "
    "the required plan format, which contains sets and reps but no planned weight."
)
