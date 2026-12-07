import os
import streamlit as st
from groq import (
    Groq,
    AuthenticationError,
    RateLimitError,
    APIConnectionError,
    APIStatusError,
)

MODEL_NAME = "openai/gpt-oss-120b"

st.set_page_config(
    page_title="AI Learning Roadmap Generator",
    page_icon="🗺️",
    layout="centered",
)


def get_api_key():
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        if key:
            return str(key)
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "")


def calculate_study_hours(duration, daily_hours):
    duration_days = {
        "1 Month": 30,
        "2 Months": 60,
        "3 Months": 90,
        "6 Months": 180,
        "9 Months": 270,
        "12 Months": 365,
    }

    if duration not in duration_days:
        raise ValueError("Please select a valid duration.")
    if not 0.5 <= daily_hours <= 8:
        raise ValueError("Daily study hours must be between 0.5 and 8.")

    total_days = duration_days[duration]
    return total_days, total_days * daily_hours


def generate_learning_roadmap(
    api_key, skill, knowledge_level, duration, daily_hours
):
    skill = skill.strip()

    if not skill:
        return None, "Please enter a skill you want to learn."
    if len(skill) > 100:
        return None, "Skill name must be under 100 characters."

    try:
        total_days, total_hours = calculate_study_hours(
            duration, daily_hours
        )
    except ValueError as error:
        return None, str(error)

    system_prompt = """
You are an expert learning path designer and educational consultant.
Create personalized, realistic learning roadmaps.

Rules:
1. Adapt the plan to the learner's current knowledge.
2. Arrange topics in prerequisite order.
3. Divide the journey into logical phases.
4. Allocate realistic study hours to every phase.
5. Never exceed the available study hours.
6. Include exercises and practical projects.
7. Recommend useful learning resources.
8. Include revision and assessments.
9. Explain expected learning outcomes.
10. Identify optional topics if time is limited.
11. Use clear Markdown headings and bullet points.
12. Do not invent resource URLs.
""".strip()

    user_prompt = f"""
Create a personalized learning roadmap.

LEARNER INFORMATION:
- Skill: {skill}
- Current knowledge: {knowledge_level}
- Duration: {duration}
- Total days: {total_days}
- Daily study hours: {daily_hours}
- Total available hours: {total_hours}

Include:
1. Learning journey overview and objectives
2. Logical learning phases and timelines
3. Topics in the correct order
4. Estimated hours per phase
5. A weekly learning schedule
6. Practical exercises and mini-projects
7. Learning resources
8. Revision and assessments
9. A final capstone project
10. Expected learning outcomes

Make the roadmap achievable within {total_days} days and do not exceed
{total_hours} total study hours. Adapt the difficulty to the learner's
knowledge level. Identify optional topics. Return organized Markdown.
""".strip()

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.5,
            max_completion_tokens=6000,
        )

        roadmap = response.choices[0].message.content
        if not roadmap:
            return None, "The AI returned an empty response. Please try again."

        summary = {
            "skill": skill,
            "level": knowledge_level,
            "duration": duration,
            "daily_hours": daily_hours,
            "total_hours": total_hours,
        }
        return (summary, roadmap), None

    except AuthenticationError:
        return None, "Authentication failed. Check your Groq API key."
    except RateLimitError:
        return None, "API rate limit reached. Please try again later."
    except APIConnectionError:
        return None, "Could not connect to Groq. Check your connection."
    except APIStatusError as error:
        return None, f"Groq API error: HTTP {error.status_code}"
    except Exception as error:
        return None, f"Unexpected error: {str(error)[:250]}"


st.title("🗺️ AI-Powered Learning Roadmap Generator")
st.write(
    "Build a personalized learning journey with AI. "
    "Choose your skill, experience level, and available study time."
)
st.divider()

with st.sidebar:
    st.header("⚙️ Configuration")
    st.caption(f"AI Model: {MODEL_NAME}")
    st.write("Your Groq API key is stored separately from the application code.")
    st.markdown("[Get started with Groq](https://console.groq.com/)")

api_key = get_api_key()
if not api_key:
    st.warning(
        "The Groq API key is not configured. "
        "Add GROQ_API_KEY in your Streamlit app Secrets."
    )
    st.stop()

st.subheader("1. Your Learning Preferences")

skill_input = st.text_input(
    "What skill do you want to learn?",
    placeholder="Example: Python, AI, Web Development",
    max_chars=100,
)
level_input = st.selectbox(
    "Your current knowledge level",
    ["Beginner", "Intermediate", "Good Knowledge"],
)
duration_input = st.selectbox(
    "How long do you want to learn?",
    ["1 Month", "2 Months", "3 Months", "6 Months", "9 Months", "12 Months"],
    index=2,
)
hours_input = st.slider(
    "How many hours can you study daily?",
    min_value=0.5,
    max_value=8.0,
    value=2.0,
    step=0.5,
)

days, total_hours = calculate_study_hours(duration_input, hours_input)
st.info(
    f"📅 {days} days available | "
    f"⏱️ Approximately {total_hours:g} total study hours"
)

if st.button(
    "🚀 Generate My Learning Roadmap",
    type="primary",
    use_container_width=True,
):
    with st.spinner("AI is designing your personalized learning journey..."):
        result, error = generate_learning_roadmap(
            api_key=api_key,
            skill=skill_input,
            knowledge_level=level_input,
            duration=duration_input,
            daily_hours=hours_input,
        )

    if error:
        st.error(error)
    else:
        st.session_state["roadmap_summary"] = result[0]
        st.session_state["roadmap_content"] = result[1]

if "roadmap_content" in st.session_state:
    summary = st.session_state["roadmap_summary"]
    roadmap = st.session_state["roadmap_content"]

    st.divider()
    st.subheader("2. Your Personalized Learning Plan")

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Skill", summary["skill"])
        st.metric("Knowledge Level", summary["level"])
    with col2:
        st.metric("Duration", summary["duration"])
        st.metric("Available Study Hours", f'{summary["total_hours"]:g}')

    st.divider()
    st.markdown(roadmap)
    st.download_button(
        label="⬇️ Download My Learning Roadmap",
        data=roadmap,
        file_name="my_learning_roadmap.md",
        mime="text/markdown",
        use_container_width=True,
    )

st.divider()
st.caption(
    "AI Learning Roadmap Generator | "
    "Built with Python, Streamlit and Groq"
)
