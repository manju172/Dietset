# internship_diet_app_full.py
import streamlit as st
import pandas as pd
import plotly.express as px
from groq import Groq
from fpdf import FPDF

# Initialize Groq client
client = Groq(api_key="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")

st.set_page_config(page_title="7-Day Work Diet Planner", layout="wide")
st.title("7-Day Work Diet Planner")

# --- Sidebar Inputs ---
st.sidebar.header("User Profile")
name = st.sidebar.text_input("Name", "User")
age = st.sidebar.number_input("Age", min_value=10, max_value=100, value=25)
gender = st.sidebar.selectbox("Gender", ["Male", "Female", "Other"])
weight = st.sidebar.number_input("Weight (kg)", min_value=30, max_value=200, value=70)
height = st.sidebar.number_input("Height (cm)", min_value=120, max_value=220, value=170)
activity = st.sidebar.selectbox("Activity Level", ["Sedentary", "Light", "Moderate", "Active"])
calories = st.sidebar.number_input("Daily Calories Goal", min_value=1000, max_value=4000, value=2000, step=100)
diet_type = st.sidebar.selectbox("Diet Type", ["Balanced", "Vegetarian", "Vegan", "Keto", "Low-Carb"])
allergies = st.sidebar.text_input("Allergies (comma-separated)")

# --- Functions ---
def generate_diet_plan(name, age, gender, weight, height, activity, calories, diet_type, allergies):
    prompt = f"""
    Create a 7-day personalized work diet plan for the following person: and say their name at first

    Name: {name}
    Age: {age}
    Gender: {gender}
    Weight: {weight} kg
    Height: {height} cm
    Activity Level: {activity}
    Daily Calories Goal: {calories}
    Diet Type: {diet_type}
    Allergies/Restrictions: {allergies if allergies else "None"}

    Requirements:
    - Provide Breakfast, Lunch, Snack, Dinner for each day
    - Include approximate calories and macros (Protein, Carbs, Fat) per meal
    - Avoid foods that conflict with allergies
    - Keep it simple and clear
    - Format as:
      Day 1
      Breakfast: name (Calories: , Protein: , Carbs: , Fat: )
      Lunch: ...
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500
    )
    return response.choices[0].message.content

def parse_plan_to_dict(plan_text):
    """Convert AI text plan to dictionary for display and charts"""
    days = plan_text.split("Day ")[1:]
    plan_dict = {}
    for day in days:
        lines = day.strip().split("\n")
        day_number = lines[0].split()[0]
        meals = {}
        for line in lines[1:]:
            if ":" in line:
                meal_name, meal_info = line.split(":", 1)
                meals[meal_name.strip()] = meal_info.strip()
        plan_dict[f"Day {day_number}"] = meals
    return plan_dict

def create_pdf(plan_dict, grocery_list=None, filename="7_day_meal_plan.pdf"):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "7-Day Work Diet Plan", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Arial", '', 12)
    for day, meals in plan_dict.items():
        pdf.set_font("Arial", 'B', 14)
        pdf.cell(0, 8, day, ln=True)
        pdf.set_font("Arial", '', 12)
        for meal_name, meal_info in meals.items():
            pdf.multi_cell(0, 6, f"{meal_name}: {meal_info}")
        pdf.ln(3)

    if grocery_list:
        pdf.set_font("Arial", 'B', 14)
        pdf.cell(0, 8, "Grocery List", ln=True)
        pdf.set_font("Arial", '', 12)
        pdf.multi_cell(0, 6, grocery_list)

    pdf.output(filename)
    return filename

# --- Generate Diet Plan ---
if st.button("Generate 7-Day Meal Plan"):
    with st.spinner("Generating your diet plan..."):
        plan_text = generate_diet_plan(name, age, gender, weight, height, activity, calories, diet_type, allergies)
        st.session_state['plan_text'] = plan_text
        st.success("Meal Plan Generated!")

# --- Display Meal Cards ---
if 'plan_text' in st.session_state:
    plan_dict = parse_plan_to_dict(st.session_state['plan_text'])
    st.header("Your 7-Day Work Diet Plan")
    for day, meals in plan_dict.items():
        st.subheader(day)
        cols = st.columns(2)
        for i, (meal_name, meal_info) in enumerate(meals.items()):
            with cols[i % 2]:
                st.markdown(f"**{meal_name}**")
                st.write(meal_info)

# --- Calorie Visualization ---
if 'plan_text' in st.session_state:
    calories_data = []
    for day, meals in plan_dict.items():
        for meal_name, meal_info in meals.items():
            try:
                cal_str = [s for s in meal_info.split(",") if "Calories" in s][0]
                cal_value = int(''.join(filter(str.isdigit, cal_str)))
                calories_data.append({"Day": day, "Meal": meal_name, "Calories": cal_value})
            except:
                calories_data.append({"Day": day, "Meal": meal_name, "Calories": 0})
    df_calories = pd.DataFrame(calories_data)
    fig = px.bar(df_calories, x="Day", y="Calories", color="Meal", barmode="stack",
                 title="Calories per Meal per Day")
    st.plotly_chart(fig)

# --- Chatbot Widget ---
st.subheader("Ask your Diet Assistant")
user_question = st.text_input("Type your question here:")
if st.button("Ask AI"):
    if user_question:
        with st.spinner("AI is thinking..."):
            chat_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are a friendly diet assistant."},
                    {"role": "user", "content": user_question}
                ],
                max_tokens=200
            )
            st.text(chat_response.choices[0].message.content)

# --- Grocery List Generation ---
if st.button("Generate Grocery List"):
    if 'plan_text' in st.session_state:
        prompt_grocery = f"From this diet plan, generate a grocery list for one person:\n{st.session_state['plan_text']}"
        grocery_response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt_grocery}],
            max_tokens=300
        )
        grocery_text = grocery_response.choices[0].message.content
        st.session_state['grocery_list'] = grocery_text
        st.subheader("Grocery List")
        st.text(grocery_text)

# --- PDF Download ---
if 'plan_text' in st.session_state:
    if st.button("Download PDF"):
        grocery_text = st.session_state.get('grocery_list', None)
        pdf_file = create_pdf(plan_dict, grocery_list=grocery_text)
        with open(pdf_file, "rb") as f:
            st.download_button("Download Meal Plan PDF", f, file_name="7_day_meal_plan.pdf")
