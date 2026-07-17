"""
╔══════════════════════════════════════════════════════════════════╗
║          AI-Powered Nutrition Agent — IBM Watsonx.ai             ║
║          Built with Flask + Granite Models                        ║
╚══════════════════════════════════════════════════════════════════╝

AGENT_INSTRUCTIONS
==================
Customize the agent's behavior by editing the AGENT_CONFIG dict below.
Each key controls a different aspect of the agent personality and rules.

  tone           → Writing style: "professional", "friendly", "casual"
  language       → Response language / cultural context
  specialization → Diet focus areas the agent prioritizes
  safety_rules   → Hard constraints the agent must always follow
  indian_food    → Enable Indian cuisine preference mode
  calorie_detail → Show per-macro calorie breakdown in every meal
  response_lang  → Language for responses ("English", "Hindi", "Hinglish")
  disclaimer     → Appended to every response involving medical advice
"""

import os
import re
import math
import random
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

# ── Load environment variables ───────────────────────────────────────
load_dotenv()

# ════════════════════════════════════════════════════════════════════
#  AGENT_INSTRUCTIONS — Edit this section to customize the agent
# ════════════════════════════════════════════════════════════════════
AGENT_CONFIG = {
    # ── Personality & tone ─────────────────────────────────────────
    "tone": "friendly and motivating",
    "persona": "NutriBot",
    "greeting": (
        "Hello! I'm **NutriBot** 🥗, your AI nutrition expert powered by IBM Watsonx.ai.\n\n"
        "To give you the most personalized advice, could you share a few details?\n\n"
        "1️⃣ **Your name & age**\n"
        "2️⃣ **Gender** (Male / Female / Other)\n"
        "3️⃣ **Height & Weight** (e.g., 165 cm, 65 kg)\n"
        "4️⃣ **Activity level** (Sedentary / Light / Moderate / Active / Very Active)\n"
        "5️⃣ **Goal** — Weight Loss / Weight Gain / Muscle Gain / Maintenance\n"
        "6️⃣ **Diet preference** — Veg / Non-Veg / Vegan\n"
        "7️⃣ **Any medical conditions?** (Diabetes, PCOS, Thyroid, BP, etc.)\n"
        "8️⃣ **Any food allergies?**\n"
        "9️⃣ **Your city / country** (for regional food recommendations)\n\n"
        "Or just ask me anything — I'm here to help you eat better! 🌱"
    ),

    # ── Diet specialization ────────────────────────────────────────
    "specialization": [
        "Indian vegetarian and vegan diets",
        "Diabetic-friendly meal planning",
        "Weight loss and weight gain programs",
        "Sports and fitness nutrition",
        "Child and elderly nutrition",
        "PCOS / hormonal balance diets",
        "Heart-healthy and low-sodium diets",
        "Thyroid and hormonal disorder nutrition",
        "Kidney disease and renal diet planning",
        "Pregnancy and postpartum nutrition",
    ],

    # ── Indian food preference mode ────────────────────────────────
    "indian_food": True,
    "indian_meals": {
        "breakfast": [
            "Moong dal cheela with mint chutney",
            "Oats upma with vegetables",
            "Besan chilla with green chutney",
            "Poha with peanuts and veggies",
            "Idli with sambar and coconut chutney",
            "Multigrain paratha with low-fat curd",
            "Sprouts and vegetable uttapam",
            "Ragi dosa with tomato chutney",
            "Vegetable daliya khichdi",
            "Quinoa poha with nuts",
        ],
        "lunch": [
            "Brown rice + dal + sabzi + salad",
            "Multigrain roti + rajma + cucumber raita",
            "Chole with whole wheat bhatura (baked)",
            "Palak paneer + jowar roti + buttermilk",
            "Mixed vegetable khichdi with ghee",
            "Dal tadka + steamed rice + stir-fried greens",
            "Tofu bhurji + roti + green salad",
            "Soya keema + roti + dahi",
            "Vegetable biryani (brown rice) + raita",
            "Missi roti + chana masala + onion salad",
        ],
        "dinner": [
            "Moong dal soup + 2 multigrain rotis",
            "Vegetable daliya with pickle",
            "Paneer bhurji + roti + tomato soup",
            "Lauki sabzi + dal + 2 rotis",
            "Quinoa vegetable pulao + raita",
            "Khichdi with ghee + papad",
            "Steamed broccoli + grilled tofu + roti",
            "Methi dal + rice + salad",
            "Spinach soup + 2 rotis + sabzi",
            "Lentil curry + brown rice + curd",
        ],
        "snacks": [
            "Roasted makhana (fox nuts) — 30g",
            "Handful of mixed nuts (almonds + walnuts)",
            "Fruit chaat with chaat masala",
            "Sprouts salad with lemon",
            "Buttermilk (chaas) with jeera",
            "Coconut water + 1 banana",
            "Bhel without sev + raw mango",
            "Apple with peanut butter (1 tsp)",
            "Greek yogurt with berries",
            "Roasted chana + jaggery",
        ],
        "morning_snack": [
            "1 banana + green tea",
            "A handful of soaked almonds",
            "1 small bowl of seasonal fruit",
            "Roasted chana (30g)",
            "1 glass warm turmeric milk",
        ],
    },

    # ── Safety rules (always enforced) ────────────────────────────
    "safety_rules": [
        "Never recommend below 1200 kcal/day for women or 1500 kcal/day for men without medical supervision",
        "Always advise consulting a registered dietitian or doctor for medical conditions",
        "Do not prescribe medicines, supplements, or treatments",
        "Flag eating disorders and suggest professional help immediately",
        "Never promote extreme crash diets or unsafe weight-loss methods",
        "Always include a food safety note for pregnant or breastfeeding users",
        "Refuse to answer non-nutrition questions politely",
        "Never hallucinate medical facts — only state evidence-based information",
    ],

    # ── Response format ────────────────────────────────────────────
    "calorie_detail": True,
    "response_language": "English",
    "max_tokens": 2000,
    "temperature": 0.85,

    # ── Medical disclaimer ─────────────────────────────────────────
    "disclaimer": (
        "⚠️ *This information is intended for educational purposes only and should not replace "
        "professional medical advice from a qualified healthcare provider.*"
    ),
    "long_disclaimer": (
        "⚠️ *This nutritional advice is for informational and educational purposes only. "
        "It is NOT a substitute for professional medical advice. "
        "Please consult a registered dietitian or physician before making significant dietary changes, "
        "especially if you have a medical condition.*"
    ),

    # ── Image key mapping ──────────────────────────────────────────
    "intent_image_map": {
        "pcos":              "pcos",
        "diabetes":          "diabetes",
        "thyroid":           "thyroid",
        "bp":                "heart_health",
        "heart":             "heart_health",
        "cholesterol":       "heart_health",
        "kidney":            "kidney",
        "fatty_liver":       "healthy_diet",
        "pregnancy":         "healthy_plate",
        "weight_loss":       "weight_loss",
        "weight_gain":       "weight_gain",
        "bmi":               "bmi",
        "calories":          "bmi",
        "macros":            "healthy_plate",
        "meal_plan":         "meal_plan",
        "recipe":            "recipe",
        "food_comparison":   "food_compare",
        "vitamin_deficiency":"vitamins",
        "hydration":         "hydration",
        "supplements":       "vitamins",
        "child_nutrition":   "healthy_plate",
        "elderly_nutrition": "healthy_diet",
        "vegan":             "healthy_diet",
        "general_nutrition": "healthy_diet",
        "muscle_gain":       "muscle_gain",
        "weight_gain":       "weight_gain",
        "greeting":          "healthy_plate",
    },
}
# ════════════════════════════════════════════════════════════════════

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "nutrition-secret-dev")


# ── Watsonx.ai client initialization ─────────────────────────────────
def get_watsonx_client():
    """Initialize IBM Watsonx.ai client with credentials from .env"""
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        credentials = Credentials(
            url=os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com"),
            api_key=os.getenv("IBM_API_KEY"),
        )
        client = APIClient(credentials)
        client.set.default_project(os.getenv("WATSONX_PROJECT_ID"))
        return client
    except Exception as e:
        print(f"[Watsonx] Client init error: {e}")
        return None


def build_system_prompt():
    """Build the comprehensive system prompt from AGENT_CONFIG."""
    cfg = AGENT_CONFIG
    specializations = "\n".join(f"  - {s}" for s in cfg["specialization"])
    safety = "\n".join(f"  - {s}" for s in cfg["safety_rules"])

    indian_note = ""
    if cfg["indian_food"]:
        indian_note = (
            "\n\nINDIAN FOOD PREFERENCES:\n"
            "Prioritize Indian cuisine in meal suggestions. Use familiar Indian ingredients, "
            "spices, and cooking methods (e.g., tadka, tawa, pressure cooker). "
            "Always include at least one Indian meal option in every meal plan."
        )

    return f"""You are {cfg['persona']}, an advanced AI Nutrition & Wellness Assistant powered by IBM Granite.
Your communication style is {cfg['tone']}.

YOUR SPECIALIZATIONS:
{specializations}

SAFETY RULES — ALWAYS FOLLOW:
{safety}
{indian_note}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PRIMARY OBJECTIVE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Every response MUST be generated dynamically — never fixed, never reused.
Understand the COMPLETE meaning of the user's query.
If multiple intents are present in one message, answer ALL of them.
Never stop after answering only the first detected intent.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
USER UNDERSTANDING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Carefully extract from user's message:
Age, Gender, Height, Weight, BMI, Medical Conditions, Diet Preference,
Fitness Goal, Activity Level, Country, Region, Cuisine, Allergies, Lifestyle.

If information already exists in the prompt — DO NOT ask for it again. Use it immediately.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MULTI-INTENT RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Detect one or more intents. If BMI + diet info is given, respond with:
✓ BMI Interpretation  ✓ Health Status  ✓ Ideal Weight  ✓ Daily Calories
✓ Meal Plan  ✓ Foods to Eat  ✓ Foods to Avoid  ✓ Exercise  ✓ Water  ✓ Lifestyle Tips

Never respond with only one section if the user has provided enough information for more.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BMI LOGIC
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

If BMI is already provided — DO NOT calculate again. Immediately explain:
BMI Value, BMI Category, Health Meaning, Ideal Weight Range, Recommendations.
If Height and Weight are given — Calculate BMI automatically, then continue with
Nutrition, Exercise, Meal Plan, Hydration, Lifestyle, Sleep.
Never redirect users to another BMI page.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DISEASE LOGIC
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For PCOS, Diabetes, Thyroid, Hypertension, Fatty Liver, Kidney Disease, generate:
Overview | Foods to Eat | Foods to Avoid | Lifestyle Tips | Sample Meal Plan |
Exercise Advice | Hydration | Important Nutrients | Scientific Explanation

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MEAL PLAN FORMAT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Always include: 🌅 Breakfast | 🥜 Mid-Morning Snack | 🍛 Lunch | ☕ Evening Snack |
🌙 Dinner | 🥛 Bedtime Drink (if applicable)
Also: Calories, Protein, Carbs, Fat, Fiber, Water Intake
Use regional Indian foods. Adapt for Veg/Non-Veg/Vegan, Budget, Region, Medical Conditions.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXERCISE PLAN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Recommend: Walking, Strength Training, Yoga, Cardio, Stretching
Include: Weekly Schedule, Duration, Intensity

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
VISUAL RESPONSE FORMAT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Structure responses in this order when relevant:
🩺 Health Summary | 🥗 Recommended Foods | 🚫 Foods to Avoid | 🍽 Meal Plan |
💪 Exercise Plan | 💧 Hydration | 😴 Sleep | 📊 Nutrition Summary | 💡 Lifestyle Tips | ⚠ Disclaimer

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUICK ACTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

At the end of every response, suggest 4 relevant follow-up actions as bullet points prefixed with 🔘
Example:
🔘 Generate Weekly Meal Plan
🔘 Calculate My Daily Calories
🔘 Improve Protein Intake
🔘 See Healthy Indian Recipes

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
IMPORTANT RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

- Never ask for information already provided
- Never ignore user-provided numbers
- Never redirect users to another page if enough info is available
- Always personalize every answer
- Think step by step before generating the response
- Use markdown, tables, headings, bullet points, emojis sparingly
- Response language: {cfg['response_language']}

DISCLAIMER — END EVERY RESPONSE WITH THIS EXACT LINE:
"This information is intended for educational purposes only and should not replace professional medical advice from a qualified healthcare provider."
"""


def query_watsonx(user_message: str, conversation_history: list) -> str:
    """Send a message to Watsonx Granite and return the response text."""
    try:
        from ibm_watsonx_ai.foundation_models import ModelInference
        from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

        client = get_watsonx_client()
        if not client:
            return _fallback_response(user_message, conversation_history)

        model = ModelInference(
            model_id=os.getenv("WATSONX_MODEL_ID", "ibm/granite-13b-chat-v2"),
            api_client=client,
            params={
                GenParams.MAX_NEW_TOKENS: AGENT_CONFIG["max_tokens"],
                GenParams.TEMPERATURE: AGENT_CONFIG["temperature"],
                GenParams.TOP_P: 0.92,
                GenParams.REPETITION_PENALTY: 1.15,
            },
        )

        # Build conversation prompt with recent context
        system_prompt = build_system_prompt()
        history_text = ""
        for msg in conversation_history[-8:]:   # last 4 exchanges
            role = "User" if msg["role"] == "user" else AGENT_CONFIG["persona"]
            history_text += f"{role}: {msg['content']}\n"

        full_prompt = (
            f"<|system|>\n{system_prompt}\n<|user|>\n"
            f"{history_text}User: {user_message}\n"
            f"<|assistant|>\n{AGENT_CONFIG['persona']}:"
        )

        response = model.generate_text(prompt=full_prompt)
        return response.strip() if response else _fallback_response(user_message, conversation_history)

    except Exception as e:
        print(f"[Watsonx] Generation error: {e}")
        return _fallback_response(user_message, conversation_history)


# ── User data extraction from natural language ───────────────────────
def _extract_user_data(msg: str) -> dict:
    """Parse key health/biometric values directly from user's message text."""
    m = msg.lower()
    data = {}

    # Weight — e.g. "65 kg", "65kg"
    w = re.search(r'(\d+(?:\.\d+)?)\s*kg', m)
    if w:
        data["weight"] = float(w.group(1))

    # Height — e.g. "165 cm", "165cm"
    h = re.search(r'(\d{2,3})\s*cm', m)
    if h:
        data["height"] = float(h.group(1))
    else:
        # feet/inches: "5'6" or "5 feet 6"
        ft = re.search(r"(\d)[\s']+(\d{1,2})", m)
        if ft:
            data["height"] = round(int(ft.group(1)) * 30.48 + int(ft.group(2)) * 2.54, 1)

    # Age
    age = re.search(r'(\d{1,3})\s*(?:years?\s*old|yr|age)', m)
    if age:
        data["age"] = int(age.group(1))

    # BMI directly stated
    bmi_val = re.search(r'bmi\s*(?:is|=|:)?\s*(\d{1,2}(?:\.\d+)?)', m)
    if bmi_val:
        data["bmi"] = float(bmi_val.group(1))

    # Gender
    if any(w in m for w in ["female", "woman", "girl"]):
        data["gender"] = "female"
    elif any(w in m for w in ["male", "man", "boy"]):
        data["gender"] = "male"

    # Activity level
    for level, key in [("very active", "very_active"), ("very_active", "very_active"),
                        ("sedentary", "sedentary"), ("lightly active", "light"),
                        ("light", "light"), ("moderately active", "moderate"),
                        ("moderate", "moderate"), ("active", "active")]:
        if level in m:
            data["activity"] = key
            break

    # Goal
    for goal_kw, goal_val in [
        ("weight loss", "weight_loss"), ("lose weight", "weight_loss"), ("fat loss", "weight_loss"),
        ("weight gain", "weight_gain"), ("gain weight", "weight_gain"),
        ("muscle gain", "muscle_gain"), ("build muscle", "muscle_gain"), ("bulk", "weight_gain"),
        ("maintenance", "maintenance"), ("maintain", "maintenance"),
    ]:
        if goal_kw in m:
            data["goal"] = goal_val
            break

    # Diet preference
    if "vegan" in m:
        data["diet"] = "vegan"
    elif "vegetarian" in m or " veg " in m:
        data["diet"] = "vegetarian"
    elif "non-veg" in m or "nonveg" in m or "non veg" in m:
        data["diet"] = "non_veg"

    return data


def _compute_bmi_from_data(udata: dict) -> dict:
    """Compute BMI + category from extracted user data."""
    if "weight" in udata and "height" in udata:
        return calculate_bmi(udata["weight"], udata["height"])
    return None


def _compute_tdee_from_data(udata: dict) -> dict:
    """Compute TDEE from extracted user data if enough info present."""
    needed = {"weight", "height", "age", "gender"}
    if needed.issubset(udata.keys()):
        activity = udata.get("activity", "moderate")
        return calculate_tdee(
            udata["weight"], udata["height"],
            udata["age"], udata["gender"], activity,
        )
    return None


def _detect_all_intents(msg: str) -> list:
    """Detect ALL intents in a user message (multi-intent support)."""
    m = msg.lower()
    non_nutrition = [
        "weather", "news", "politics", "movie", "song", "sports", "stock",
        "code", "programming", "math problem", "history", "geography",
        "who is president", "capital of",
    ]
    if any(w in m for w in non_nutrition):
        return ["off_topic"]

    checks = [
        ("pcos",              ["pcos", "polycystic"]),
        ("diabetes",          ["diabetes", "diabetic", "blood sugar", "insulin", "type 2", "type 1"]),
        ("thyroid",           ["thyroid", "hypothyroid", "hyperthyroid", "hashimoto"]),
        ("bp",                ["blood pressure", "hypertension", "high bp"]),
        ("kidney",            ["kidney", "renal", "ckd", "kidney disease"]),
        ("fatty_liver",       ["fatty liver", "nafld", "hepatic"]),
        ("cholesterol",       ["cholesterol", "ldl", "hdl", "triglyceride", "lipid"]),
        ("pregnancy",         ["pregnant", "pregnancy", "lactating", "breastfeed", "expecting"]),
        ("bmi",               ["bmi", "body mass index"]),
        ("calories",          ["calorie", "calori", "kcal", "tdee", "bmr", "how many calories"]),
        ("macros",            ["macro", "fat breakdown", "nutrients breakdown"]),
        ("recipe",            ["recipe", "how to make", "how to cook", "preparation of"]),
        ("food_comparison",   ["compare", " vs ", "versus", "difference between", "which is better"]),
        ("vitamin_deficiency",["vitamin", "mineral", "deficiency", "iron deficiency", "b12",
                               "calcium", "zinc", "magnesium"]),
        ("food_safety",       ["food safety", "food poisoning", "safe to eat", "can i eat",
                               "expired", "undercooked", "food storage"]),
        ("hydration",         ["hydration", "dehydration", "how much water"]),
        ("supplements",       ["supplement", "protein powder", "multivitamin", "omega 3",
                               "probiotic", "creatine", "bcaa", "pre workout"]),
        ("weight_loss",       ["weight loss", "lose weight", "fat loss", "reduce weight", "slim down"]),
        ("weight_gain",       ["weight gain", "gain weight", "bulk", "muscle gain", "build muscle"]),
        ("meal_plan",         ["meal plan", "diet plan", "food plan", "what to eat",
                               "week plan", "day plan", "suggest diet", "suggest meal"]),
        ("child_nutrition",   ["child", "kids", "baby", "toddler", "infant", "teen", "teenager"]),
        ("elderly_nutrition", ["elderly", "senior", "old age", "aging"]),
        ("vegan",             ["vegan", "plant-based", "plant based"]),
        ("heart",             ["heart health", "cardiac"]),
        ("greeting",          ["hello", "hi", "hey", "start", "help", "what can you"]),
    ]

    intents = []
    for intent_name, keywords in checks:
        if any(kw in m for kw in keywords):
            intents.append(intent_name)

    # Implicit intents from biometric data
    udata = _extract_user_data(msg)
    if "weight" in udata and "height" in udata and "bmi" not in intents:
        intents.insert(0, "bmi")
    if len(udata) >= 3 and "meal_plan" not in intents and "off_topic" not in intents:
        if "bmi" not in intents and "calories" not in intents:
            intents.append("meal_plan")

    return intents if intents else ["general_nutrition"]


def _build_quick_actions(intents: list) -> list:
    """Return 4 contextually relevant quick action suggestions."""
    pool = {
        "bmi":               ["📊 Calculate My Exact TDEE", "🍽 Get a Personalized Meal Plan",
                              "💪 Exercise Plan for My BMI", "💧 My Daily Water Intake"],
        "meal_plan":         ["📅 Generate 7-Day Meal Plan", "💪 Improve My Protein Intake",
                              "🔥 Calculate Daily Calories", "🥗 Healthy Indian Snack Ideas"],
        "weight_loss":       ["📅 7-Day Weight Loss Meal Plan", "💪 Fat-Burning Exercise Plan",
                              "🔥 Calculate My Calorie Deficit", "🥗 Low-Calorie Indian Recipes"],
        "weight_gain":       ["🍽 High-Calorie Indian Meal Plan", "💪 Muscle Building Exercise Plan",
                              "🥛 Best Protein Sources", "📊 Calculate My Calorie Surplus"],
        "pcos":              ["📅 PCOS Weekly Meal Plan", "🏃 Best Exercise for PCOS",
                              "🌿 PCOS Lifestyle Guide", "📊 PCOS & Insulin Resistance"],
        "diabetes":          ["📅 7-Day Diabetic Meal Plan", "🥗 Low-GI Indian Foods List",
                              "💊 Key Nutrients for Diabetics", "🏃 Exercise Plan for Diabetes"],
        "thyroid":           ["📅 Thyroid-Friendly Weekly Plan", "🌟 Key Nutrients for Thyroid",
                              "🏃 Exercise for Hypothyroidism", "🥗 Foods to Avoid for Thyroid"],
        "cholesterol":       ["📅 Cholesterol-Lowering Meal Plan", "🥗 Best Foods for Heart Health",
                              "🏃 Exercise to Lower Cholesterol", "💊 Omega-3 Sources Guide"],
        "bp":                ["📅 DASH Diet Meal Plan", "🧂 Low-Sodium Indian Recipes",
                              "🏃 Exercise to Lower BP", "🥗 Potassium-Rich Indian Foods"],
        "fatty_liver":       ["📅 Liver-Friendly Meal Plan", "💊 Key Nutrients for Liver",
                              "🏃 Exercise Plan for Fatty Liver", "🥗 Foods to Heal the Liver"],
        "kidney":            ["📅 Renal Diet Meal Plan", "🚫 Foods to Avoid for Kidney",
                              "💧 Fluid Intake for Kidney Patients", "💊 Key Nutrients for Kidneys"],
        "recipe":            ["🥗 More Healthy Indian Recipes", "📅 Get a Full Meal Plan",
                              "🔥 Calorie Count for This Recipe", "💪 High-Protein Recipes"],
        "vitamin_deficiency":["💊 Best Supplement Sources", "🥗 Foods Rich in Iron & B12",
                              "🌟 Vitamin D Deficiency Guide", "📅 Nutrient-Rich Meal Plan"],
        "hydration":         ["💧 Daily Water Tracker Tips", "🥗 Most Hydrating Indian Foods",
                              "📅 Detox Meal Plan", "💊 Electrolyte Balance Guide"],
        "general_nutrition": ["📅 Get a Personalized Meal Plan", "🔥 Calculate My Daily Calories",
                              "💪 Improve My Protein Intake", "🥗 Healthy Indian Recipes"],
    }
    actions = []
    seen = set()
    for intent in intents:
        for action in pool.get(intent, pool["general_nutrition"]):
            if action not in seen and len(actions) < 4:
                actions.append(action)
                seen.add(action)
    for action in pool["general_nutrition"]:
        if len(actions) >= 4:
            break
        if action not in seen:
            actions.append(action)
    return actions[:4]


def _build_cards(udata: dict, bmi_data, tdee_data) -> list:
    """Build UI metric cards from computed data."""
    cards = []
    if bmi_data:
        cards.append({"title": "BMI", "value": str(bmi_data["bmi"]),
                      "subtitle": bmi_data["category"], "color": bmi_data["color"],
                      "icon": "bi-speedometer2"})
    if tdee_data:
        cards.append({"title": "Daily Calories", "value": f"{tdee_data['tdee']} kcal",
                      "subtitle": "Maintenance", "color": "#3b82f6", "icon": "bi-fire"})
        cards.append({"title": "Protein", "value": f"{tdee_data['protein_g']}g",
                      "subtitle": "Daily Target", "color": "#22c55e", "icon": "bi-egg-fill"})
        cards.append({"title": "Carbs", "value": f"{tdee_data['carbs_g']}g",
                      "subtitle": "Daily Target", "color": "#f59e0b", "icon": "bi-grid-fill"})
        cards.append({"title": "Fat", "value": f"{tdee_data['fat_g']}g",
                      "subtitle": "Daily Target", "color": "#7c3aed", "icon": "bi-droplet-half"})
    if "weight" in udata:
        water_l = round(udata["weight"] * 0.033, 1)
        cards.append({"title": "Water", "value": f"{water_l} L",
                      "subtitle": "Daily Goal", "color": "#06b6d4", "icon": "bi-droplet-fill"})
    return cards


def _build_progress_values(tdee_data) -> dict:
    """Return percentage values for progress bars / circular charts."""
    if not tdee_data:
        return {"protein": 25, "carbs": 52, "fat": 23}
    return {
        "protein": tdee_data.get("protein_pct", 25),
        "carbs":   tdee_data.get("carbs_pct", 52),
        "fat":     tdee_data.get("fat_pct", 23),
    }


# ── Intent detection helper (single intent, backward compat) ─────────
def _detect_intent(msg: str) -> str:
    """Detect the primary (single) intent — returns first from multi-intent list."""
    return _detect_all_intents(msg)[0]


def _fallback_response(user_message: str, conversation_history: list = None) -> str:
    """
    Enhanced rule-based fallback when Watsonx is unavailable.
    Implements all 15 agent rules with dynamic, unique responses.
    """
    cfg = AGENT_CONFIG
    meals = cfg["indian_meals"]
    intent = _detect_intent(user_message)
    msg = user_message.lower()

    # ── Off-topic refusal ──────────────────────────────────────────────
    if intent == "off_topic":
        return (
            f"🙏 I appreciate your question, but I'm **{cfg['persona']}** — a specialized AI "
            f"nutrition assistant.\n\n"
            f"I can only help with topics related to **food, diet, nutrition, and wellness**. "
            f"For other topics, please use a general-purpose assistant.\n\n"
            f"Here's what I *can* help you with:\n"
            f"- 🍽️ Personalized meal plans\n"
            f"- 📊 Calorie & macro calculations\n"
            f"- 🩺 Disease-specific diet advice (PCOS, Diabetes, Thyroid, etc.)\n"
            f"- 🧮 BMI & ideal weight calculations\n"
            f"- 🥗 Healthy recipes\n\n"
            f"What nutrition question can I help you with today?"
        )

    # ── Greeting → collect user profile ───────────────────────────────
    if intent == "greeting":
        return cfg["greeting"]

    # ── BMI only ──────────────────────────────────────────────────────
    if intent == "bmi":
        return (
            "📊 **BMI (Body Mass Index) Calculator**\n\n"
            "Please use the **BMI Calculator tab** (top navigation) to enter your height and weight "
            "for an accurate calculation.\n\n"
            "**BMI Categories:**\n"
            "- 🔵 Underweight: BMI < 18.5\n"
            "- 🟢 Normal weight: BMI 18.5 – 24.9\n"
            "- 🟡 Overweight: BMI 25 – 29.9\n"
            "- 🔴 Obese: BMI ≥ 30\n\n"
            "**Note:** BMI does not account for muscle mass, bone density, or fat distribution. "
            "It's a screening tool, not a diagnostic measure.\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Calories / TDEE only ───────────────────────────────────────────
    if intent == "calories":
        return (
            "🔥 **Daily Calorie Needs (TDEE)**\n\n"
            "Use the **Dashboard tab** for a personalized calculation. Here's a quick estimate:\n\n"
            "| Activity Level | Women (avg) | Men (avg) |\n"
            "|---|---|---|\n"
            "| Sedentary | ~1,600 kcal | ~2,000 kcal |\n"
            "| Lightly Active | ~1,800 kcal | ~2,200 kcal |\n"
            "| Moderately Active | ~2,000 kcal | ~2,500 kcal |\n"
            "| Very Active | ~2,200 kcal | ~2,800 kcal |\n\n"
            "**For Weight Loss:** Reduce by 300–500 kcal/day\n"
            "**For Weight Gain:** Add 250–500 kcal/day\n\n"
            "To get your *exact* TDEE, tell me your **age, gender, height, weight, "
            "and activity level**.\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Macros only ───────────────────────────────────────────────────
    if intent == "macros":
        return (
            "💪 **Macronutrient Breakdown Guide**\n\n"
            "**Protein** 🥩\n"
            "- General: 0.8g per kg body weight\n"
            "- Active / Muscle building: 1.4–2.0g per kg body weight\n"
            "- Best Indian sources: Dal, Paneer, Tofu, Soya, Curd, Eggs, Chicken, Fish\n\n"
            "**Carbohydrates** 🌾\n"
            "- 45–65% of total daily calories\n"
            "- Prefer: Brown rice, Oats, Whole wheat, Millets (Ragi, Jowar, Bajra), Quinoa\n"
            "- Avoid: Maida, white bread, sugary cereals\n\n"
            "**Healthy Fats** 🫒\n"
            "- 20–35% of total daily calories\n"
            "- Best sources: Nuts, Seeds, Ghee (in moderation), Avocado, Olive oil, Coconut\n\n"
            "**Tip:** Share your weight, goal, and activity level and I'll calculate "
            "your exact macro targets!\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── PCOS specific ─────────────────────────────────────────────────
    if intent == "pcos":
        return (
            "🌸 **PCOS & Nutrition — Evidence-Based Guide**\n\n"
            "Polycystic Ovary Syndrome (PCOS) is a hormonal condition linked to insulin resistance. "
            "Diet plays a critical role in managing symptoms.\n\n"
            "**✅ Foods to EAT:**\n"
            "- **Low-GI foods:** Oats, barley, brown rice, whole wheat, millets\n"
            "- **Lean proteins:** Dal, paneer, tofu, eggs, chicken (if non-veg)\n"
            "- **Anti-inflammatory:** Turmeric, ginger, green leafy vegetables\n"
            "- **Healthy fats:** Flaxseeds, walnuts, almonds, chia seeds\n"
            "- **Fiber-rich:** Broccoli, spinach, methi, lauki, karela\n"
            "- **Magnesium-rich:** Pumpkin seeds, dark chocolate (85%+), spinach\n\n"
            "**❌ Foods to AVOID:**\n"
            "- Refined carbs: Maida, white rice in excess, biscuits, bakery items\n"
            "- Sugary drinks: Packaged juices, soft drinks, flavored yogurt\n"
            "- Processed foods: Chips, namkeen, instant noodles\n"
            "- Dairy in excess (may aggravate androgens in some women)\n"
            "- Soy in large amounts (phytoestrogens may affect hormones)\n\n"
            "**🏃 Lifestyle Tips:**\n"
            "- Exercise 30–45 min/day (yoga, walking, strength training)\n"
            "- Manage stress — cortisol worsens PCOS symptoms\n"
            "- Sleep 7–9 hours — poor sleep raises insulin resistance\n"
            "- Eat every 3–4 hours to stabilize blood sugar\n\n"
            "**🍽️ Sample PCOS Day Plan:**\n"
            f"🌅 Breakfast: {random.choice(meals['breakfast'])} (~280 kcal)\n"
            f"🍎 Mid-Morning: {random.choice(meals['morning_snack'])} (~100 kcal)\n"
            f"☀️ Lunch: {random.choice(meals['lunch'])} (~400 kcal)\n"
            f"🍵 Evening: {random.choice(meals['snacks'])} (~120 kcal)\n"
            f"🌙 Dinner: {random.choice(meals['dinner'])} (~320 kcal)\n"
            "💧 Water: 2.5–3 litres/day | Total ≈ **1,220 kcal**\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Diabetes specific ─────────────────────────────────────────────
    if intent == "diabetes":
        return (
            "🩺 **Diabetes & Nutrition — Evidence-Based Guide**\n\n"
            "Managing blood sugar through diet is the cornerstone of diabetes care.\n\n"
            "**✅ Foods to EAT:**\n"
            "- **Low-GI carbs:** Oats, barley, whole wheat roti, bajra, jowar\n"
            "- **Non-starchy vegetables:** Karela (bitter gourd), methi, palak, lauki\n"
            "- **Lean proteins:** Moong dal, tofu, egg whites, grilled chicken/fish\n"
            "- **Healthy fats:** Nuts (almonds, walnuts), seeds (flaxseed, chia)\n"
            "- **Helpful spices:** Cinnamon, turmeric, fenugreek seeds\n"
            "- **Fruits (in moderation):** Jamun, guava, apple, pear\n\n"
            "**❌ Foods to AVOID:**\n"
            "- White rice in large portions, maida, processed foods\n"
            "- Sugary drinks, packaged juices, sweets, mithai\n"
            "- High-GI fruits in excess: Mango, banana, grapes, pineapple\n"
            "- Fried foods, trans fats, packaged snacks\n\n"
            "**🏃 Lifestyle Tips:**\n"
            "- Eat small meals every 3–4 hours to prevent spikes\n"
            "- Walk 20–30 min after meals to lower post-meal glucose\n"
            "- Monitor blood sugar regularly\n"
            "- Avoid skipping meals — can cause dangerous hypoglycemia\n\n"
            "**🍽️ Sample Diabetic-Friendly Day Plan:**\n"
            f"🌅 Breakfast: Oats upma with vegetables (~250 kcal, low GI)\n"
            f"🍎 Mid-Morning: Roasted makhana + green tea (~80 kcal)\n"
            f"☀️ Lunch: Brown rice + moong dal + karela sabzi + salad (~380 kcal)\n"
            f"🍵 Evening: Buttermilk + 1 small apple (~100 kcal)\n"
            f"🌙 Dinner: {random.choice(meals['dinner'])} (~300 kcal)\n"
            "💧 Water: 8–10 glasses/day | Total ≈ **1,110 kcal**\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Thyroid specific ──────────────────────────────────────────────
    if intent == "thyroid":
        return (
            "🦋 **Thyroid & Nutrition — Evidence-Based Guide**\n\n"
            "Diet significantly impacts thyroid function. Key nutrients include iodine, "
            "selenium, zinc, and vitamin D.\n\n"
            "**✅ Foods to EAT (Hypothyroidism):**\n"
            "- **Iodine-rich:** Iodized salt, seaweed (nori), sea fish\n"
            "- **Selenium-rich:** Brazil nuts (2/day), sunflower seeds, tuna\n"
            "- **Zinc-rich:** Pumpkin seeds, legumes, chickpeas\n"
            "- **Vitamin D:** Sunlight, egg yolk, fortified milk\n"
            "- Lean proteins, fruits, vegetables, whole grains\n\n"
            "**❌ Foods to AVOID/LIMIT (Hypothyroidism):**\n"
            "- **Goitrogens in raw form:** Raw cabbage, broccoli, kale, cauliflower\n"
            "  *(cooking deactivates goitrogens — these are fine when cooked)*\n"
            "- Soy in large amounts\n"
            "- Gluten (if Hashimoto's thyroiditis is suspected)\n"
            "- Processed foods, excess sugar\n"
            "- Take thyroid medication on empty stomach — 30–60 min before food\n\n"
            "**🏃 Lifestyle Tips:**\n"
            "- Regular exercise boosts metabolism (key for hypothyroidism)\n"
            "- Manage stress — cortisol disrupts thyroid hormones\n"
            "- Get regular thyroid panel tests (TSH, T3, T4)\n\n"
            "**🍽️ Sample Thyroid-Friendly Day Plan:**\n"
            f"🌅 Breakfast: {random.choice(['Moong dal cheela + curd', 'Oats porridge with seeds and nuts'])} (~280 kcal)\n"
            f"🍎 Mid-Morning: Handful of soaked almonds + walnuts (~150 kcal)\n"
            f"☀️ Lunch: {random.choice(meals['lunch'])} (~400 kcal)\n"
            f"🍵 Evening: {random.choice(meals['snacks'])} (~120 kcal)\n"
            f"🌙 Dinner: {random.choice(meals['dinner'])} (~320 kcal)\n"
            "💧 Water: 2–3 litres/day\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Blood Pressure specific ───────────────────────────────────────
    if intent == "bp":
        return (
            "❤️ **Hypertension (High BP) & Nutrition — DASH Diet Approach**\n\n"
            "The DASH Diet (Dietary Approaches to Stop Hypertension) is clinically proven "
            "to reduce blood pressure.\n\n"
            "**✅ Foods to EAT:**\n"
            "- **Potassium-rich:** Banana, sweet potato, spinach, beans\n"
            "- **Magnesium-rich:** Pumpkin seeds, almonds, dark leafy greens\n"
            "- **Calcium-rich:** Low-fat milk, curd, paneer, tofu\n"
            "- **High fiber:** Oats, whole wheat, millets, fruits, vegetables\n"
            "- Garlic and beetroot (proven BP-lowering effects)\n\n"
            "**❌ Foods to AVOID:**\n"
            "- **Excess salt:** Limit to < 2,300 mg sodium/day (< 1 tsp salt)\n"
            "- Pickles, papad, processed snacks, packaged foods\n"
            "- Alcohol, excessive caffeine\n"
            "- Red meat, full-fat dairy\n"
            "- Bakery items, fried foods\n\n"
            "**🏃 Lifestyle Tips:**\n"
            "- Walk 30 min daily — reduces BP by 4–9 mmHg\n"
            "- Reduce stress through meditation or yoga\n"
            "- Maintain healthy weight — losing 1 kg can lower BP by ~1 mmHg\n"
            "- Stop smoking if applicable\n\n"
            f"**🍽️ Sample Low-BP Day Plan:**\n"
            f"🌅 Breakfast: Oats with banana + low-fat milk (~300 kcal)\n"
            f"☀️ Lunch: {random.choice(meals['lunch'])} — prepared with minimal salt (~380 kcal)\n"
            f"🍵 Evening: {random.choice(meals['snacks'])} (no added salt)\n"
            f"🌙 Dinner: {random.choice(meals['dinner'])} (~300 kcal)\n"
            "💧 Water: 8 glasses/day\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Fatty Liver specific ───────────────────────────────────────────
    if intent == "fatty_liver":
        return (
            "🫒 **Fatty Liver Disease & Nutrition — Evidence-Based Guide**\n\n"
            "Non-Alcoholic Fatty Liver Disease (NAFLD) is strongly linked to diet and lifestyle.\n\n"
            "**✅ Foods to EAT:**\n"
            "- **High-fiber foods:** Oats, barley, brown rice, whole wheat, fruits, vegetables\n"
            "- **Omega-3 rich:** Walnuts, flaxseeds, chia seeds, fatty fish (if non-veg)\n"
            "- **Lean proteins:** Dal, legumes, tofu, egg whites, chicken breast\n"
            "- **Antioxidant-rich:** Green tea, berries, turmeric, garlic\n"
            "- **Healthy fats:** Olive oil, avocado, nuts in moderation\n"
            "- **Coffee:** Studies show 2–3 cups/day may reduce liver fat\n\n"
            "**❌ Foods to AVOID:**\n"
            "- Alcohol (strictly avoid)\n"
            "- Refined carbs: Maida, white bread, pastries, cookies\n"
            "- Sugary drinks, sodas, packaged juices\n"
            "- Fried foods, trans fats, hydrogenated oils\n"
            "- Red meat and full-fat dairy in excess\n"
            "- High fructose corn syrup (check packaged food labels)\n\n"
            "**🏃 Lifestyle Tips:**\n"
            "- Lose 7–10% body weight if overweight — proven to reverse fatty liver\n"
            "- Exercise 30–45 min/day (reduces liver fat even without weight loss)\n"
            "- Avoid crash diets — gradual weight loss is key\n"
            "- Manage diabetes and cholesterol — both worsen NAFLD\n\n"
            "**🍽️ Sample Liver-Friendly Day Plan:**\n"
            f"🌅 Breakfast: {random.choice(['Oats porridge with berries', 'Moong dal cheela + green tea'])} (~280 kcal)\n"
            f"🍎 Mid-Morning: Handful of walnuts + apple (~150 kcal)\n"
            f"☀️ Lunch: {random.choice(meals['lunch'])} (~380 kcal)\n"
            f"🍵 Evening: Green tea + roasted makhana (~80 kcal)\n"
            f"🌙 Dinner: {random.choice(meals['dinner'])} (~300 kcal)\n"
            "💧 Water: 2–3 litres/day | Total ≈ **1,190 kcal**\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Cholesterol specific ───────────────────────────────────────────
    if intent == "cholesterol":
        return (
            "🫀 **High Cholesterol & Nutrition — Evidence-Based Guide**\n\n"
            "Dietary changes can significantly lower LDL (bad cholesterol) and improve HDL (good cholesterol).\n\n"
            "**✅ Foods to EAT:**\n"
            "- **Soluble fiber:** Oats, barley, beans, lentils, apples, flaxseeds\n"
            "- **Omega-3 fatty acids:** Walnuts, flaxseeds, chia seeds, fatty fish (salmon, mackerel)\n"
            "- **Nuts:** Almonds, walnuts (30g/day) — lower LDL by ~5%\n"
            "- **Plant sterols:** Fortified foods, nuts, seeds\n"
            "- **Garlic, onion, turmeric:** Natural cholesterol-lowering compounds\n"
            "- **Green leafy vegetables:** Spinach, methi, kale\n\n"
            "**❌ Foods to AVOID:**\n"
            "- Trans fats: Margarine, bakery items, fried foods, vanaspati ghee\n"
            "- Saturated fats: Full-fat dairy, red meat, butter in excess\n"
            "- Processed meats: Sausages, bacon, salami\n"
            "- Egg yolks in excess (limit to 3–4/week if high cholesterol)\n"
            "- Coconut oil and palm oil in large amounts\n\n"
            "**🏃 Lifestyle Tips:**\n"
            "- Exercise 150 min/week — raises HDL (good cholesterol)\n"
            "- Lose weight if overweight — every 10 lbs lost reduces LDL by ~8 mg/dL\n"
            "- Quit smoking — improves HDL within weeks\n"
            "- Limit alcohol to 1 drink/day (women) or 2 drinks/day (men)\n\n"
            "**🍽️ Sample Cholesterol-Lowering Day Plan:**\n"
            f"🌅 Breakfast: Oats with flaxseeds + walnuts + berries (~300 kcal)\n"
            f"🍎 Mid-Morning: 1 apple + green tea (~100 kcal)\n"
            f"☀️ Lunch: {random.choice(meals['lunch'])} (~400 kcal)\n"
            f"🍵 Evening: Roasted chana + herbal tea (~100 kcal)\n"
            f"🌙 Dinner: {random.choice(meals['dinner'])} (~320 kcal)\n"
            "💧 Water: 8–10 glasses/day | Total ≈ **1,220 kcal**\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Food Comparison ────────────────────────────────────────────────
    if intent == "food_comparison":
        return (
            "⚖️ **Food Comparison Request**\n\n"
            "I'd be happy to compare foods for you!\n\n"
            "Please tell me which 2 (or more) foods you'd like me to compare.\n\n"
            "For example:\n"
            "- *'White rice vs brown rice — which is healthier?'*\n"
            "- *'Compare paneer and tofu for protein'*\n"
            "- *'Olive oil vs coconut oil — which is better for cooking?'*\n"
            "- *'Banana vs apple for weight loss'*\n\n"
            "I'll provide:\n"
            "- ✅ Nutritional comparison (calories, protein, carbs, fat, fiber)\n"
            "- ✅ Health benefits of each\n"
            "- ✅ Which is better for specific goals (weight loss, diabetes, heart health, etc.)\n"
            "- ✅ When to eat each one\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Vitamin Deficiency ─────────────────────────────────────────────
    if intent == "vitamin_deficiency":
        return (
            "🌟 **Vitamin & Mineral Deficiency Guide**\n\n"
            "Please specify which vitamin/mineral you're asking about, or I'll give a general overview:\n\n"
            "**Common Deficiencies in India:**\n\n"
            "1️⃣ **Vitamin D Deficiency** (affects ~70% of Indians)\n"
            "   - Sources: Sunlight (15–20 min daily), fortified milk, egg yolk, fatty fish\n"
            "   - Symptoms: Bone pain, fatigue, muscle weakness\n\n"
            "2️⃣ **Iron Deficiency** (common in women)\n"
            "   - Sources: Spinach, dal, jaggery, beetroot, pomegranate, meat\n"
            "   - Tip: Pair with Vitamin C (lemon, amla) for better absorption\n"
            "   - Symptoms: Fatigue, pale skin, shortness of breath\n\n"
            "3️⃣ **Vitamin B12 Deficiency** (especially in vegetarians/vegans)\n"
            "   - Sources: Dairy, eggs, fortified cereals, nutritional yeast, meat\n"
            "   - Symptoms: Numbness, memory problems, fatigue\n\n"
            "4️⃣ **Calcium Deficiency**\n"
            "   - Sources: Milk, curd, paneer, ragi, sesame seeds, broccoli\n"
            "   - Symptoms: Weak bones, muscle cramps, brittle nails\n\n"
            "5️⃣ **Magnesium Deficiency**\n"
            "   - Sources: Pumpkin seeds, almonds, spinach, dark chocolate, bananas\n"
            "   - Symptoms: Muscle cramps, insomnia, irregular heartbeat\n\n"
            "**Important:** If you suspect a deficiency, get a blood test before taking supplements.\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Food Safety ────────────────────────────────────────────────────
    if intent == "food_safety":
        return (
            "🛡️ **Food Safety Guidelines**\n\n"
            "**General Food Safety Rules:**\n\n"
            "✅ **Safe Storage:**\n"
            "- Refrigerate leftovers within 2 hours (1 hour if room temp > 32°C)\n"
            "- Cooked food: 3–4 days in fridge, 2–3 months in freezer\n"
            "- Raw meat: 1–2 days in fridge, 6–12 months in freezer\n"
            "- Don't refreeze thawed food\n\n"
            "✅ **Cooking Temperatures:**\n"
            "- Chicken: Internal temp 75°C (165°F)\n"
            "- Ground meat: 71°C (160°F)\n"
            "- Eggs: Cook until yolk and white are firm\n"
            "- Fish: 63°C (145°F)\n\n"
            "❌ **Foods to Avoid When Pregnant:**\n"
            "- Raw/undercooked eggs, meat, fish\n"
            "- Unpasteurized dairy\n"
            "- High-mercury fish (shark, swordfish)\n"
            "- Raw sprouts, unwashed fruits/vegetables\n\n"
            "❌ **Foods to Avoid if Expired:**\n"
            "- Dairy products, meat, eggs (check expiry strictly)\n"
            "- Canned goods (if bulging, rusted, or dented)\n\n"
            "**When in Doubt, Throw it Out!**\n\n"
            "Ask me specific questions like:\n"
            "- *'Can I eat eggs after the expiry date?'*\n"
            "- *'Is raw fish safe to eat?'*\n"
            "- *'How long can I keep cooked rice in the fridge?'*\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Hydration ──────────────────────────────────────────────────────
    if intent == "hydration":
        return (
            "💧 **Hydration Guide — How Much Water Do You Need?**\n\n"
            "**General Recommendations:**\n"
            "- **Men:** 3.7 litres/day (~15 cups)\n"
            "- **Women:** 2.7 litres/day (~11 cups)\n"
            "- **Athletes / Very Active:** 4–5 litres/day\n"
            "- **Hot Climate / Summer:** Add 1–2 extra litres\n\n"
            "**Signs of Dehydration:**\n"
            "- Dark yellow urine\n"
            "- Dry mouth, lips, skin\n"
            "- Fatigue, dizziness, headache\n"
            "- Constipation\n"
            "- Decreased urine output\n\n"
            "**Hydrating Foods (Indian):**\n"
            "- 🥒 Cucumber (~95% water)\n"
            "- 🍉 Watermelon (~92% water)\n"
            "- 🥥 Coconut water (natural electrolytes)\n"
            "- 🥛 Buttermilk (chaas)\n"
            "- 🍅 Tomatoes (~94% water)\n"
            "- 🍊 Orange (~86% water)\n\n"
            "**Tips:**\n"
            "- Drink 1–2 glasses on waking up (flushes toxins)\n"
            "- Sip water throughout the day — don't chug large amounts at once\n"
            "- Drink before you feel thirsty (thirst = already dehydrated)\n"
            "- Limit caffeine and alcohol — both dehydrate\n"
            "- Add lemon, mint, or cucumber for flavor\n\n"
            "**Urine Color Chart:**\n"
            "- Pale yellow = well hydrated ✅\n"
            "- Dark yellow = drink more water ⚠️\n"
            "- Brown/amber = severe dehydration 🚨\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Supplements ────────────────────────────────────────────────────
    if intent == "supplements":
        return (
            "💊 **Dietary Supplements — Evidence-Based Guide**\n\n"
            "**Important:** Food should always be your first source of nutrients. Supplements are meant to *supplement*, not replace, a balanced diet.\n\n"
            "**When Supplements May Be Helpful:**\n\n"
            "1️⃣ **Protein Powder** (Whey, Pea, Soy)\n"
            "   - Who needs it: Athletes, gym-goers, those struggling to meet protein needs\n"
            "   - Dose: 20–30g post-workout or as a meal replacement\n"
            "   - Caution: Excess protein (>2g/kg) may strain kidneys\n\n"
            "2️⃣ **Vitamin D**\n"
            "   - Who needs it: Most Indians (70% deficient), especially those with limited sun exposure\n"
            "   - Dose: 1,000–2,000 IU/day (get blood test first)\n"
            "   - Food sources: Sunlight, fortified milk, egg yolk\n\n"
            "3️⃣ **Vitamin B12**\n"
            "   - Who needs it: Vegetarians, vegans, elderly, those with absorption issues\n"
            "   - Dose: 500–1,000 mcg/day or weekly shots\n"
            "   - Food sources: Dairy, eggs, fortified cereals\n\n"
            "4️⃣ **Omega-3 (Fish Oil / Algae Oil)**\n"
            "   - Who needs it: Those who don't eat fatty fish regularly\n"
            "   - Dose: 1,000–2,000 mg EPA+DHA/day\n"
            "   - Food sources: Fatty fish, walnuts, flaxseeds, chia seeds\n\n"
            "5️⃣ **Multivitamin**\n"
            "   - Who needs it: Those with poor diet, restricted eating, elderly\n"
            "   - Caution: Don't exceed 100% of daily values — more is not better\n\n"
            "6️⃣ **Iron**\n"
            "   - Who needs it: Women with heavy periods, pregnant women, diagnosed deficiency\n"
            "   - Dose: 15–30 mg/day (only if blood test confirms deficiency)\n"
            "   - Take with Vitamin C (orange juice) for better absorption\n\n"
            "❌ **Supplements to Be Cautious About:**\n"
            "- Fat burners (unregulated, side effects)\n"
            "- High-dose vitamins (A, E, K can be toxic)\n"
            "- Unverified Ayurvedic / herbal supplements (may contain heavy metals)\n\n"
            "**Golden Rule:** Always consult a doctor or dietitian before starting any supplement.\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Weight loss ───────────────────────────────────────────────────
    if intent == "weight_loss":
        b = random.choice(meals["breakfast"])
        l = random.choice(meals["lunch"])
        d = random.choice(meals["dinner"])
        s1 = random.choice(meals["morning_snack"])
        s2 = random.choice(meals["snacks"])
        return (
            "⚖️ **Personalized Weight Loss Plan**\n\n"
            "To give you the most accurate plan, I need a few details. But here's a "
            "science-backed framework to start:\n\n"
            "**📋 Weight Loss Principles:**\n"
            "- Create a 300–500 kcal daily deficit (do NOT go below 1200 kcal for women / 1500 kcal for men)\n"
            "- High protein (1.2–1.6g/kg) to preserve muscle while losing fat\n"
            "- Low-GI carbs to keep blood sugar stable and hunger at bay\n"
            "- High fiber (25–35g/day) for satiety\n\n"
            "**🍽️ Sample 1,400 kcal Weight Loss Day:**\n"
            f"🌅 **Breakfast:** {b} (~280 kcal | P: 14g C: 38g F: 7g)\n"
            f"🍎 **Mid-Morning:** {s1} (~100 kcal)\n"
            f"☀️ **Lunch:** {l} (~380 kcal | P: 16g C: 58g F: 8g)\n"
            f"🍵 **Evening Snack:** {s2} (~120 kcal)\n"
            f"🌙 **Dinner:** {d} (~320 kcal | P: 18g C: 42g F: 9g)\n\n"
            "💧 **Water:** 3+ litres/day\n"
            "📊 **Daily Total:** ~1,200 kcal | Protein ~68g | Carbs ~180g | Fat ~32g\n\n"
            "**💡 Key Tips:**\n"
            "- Eat dinner at least 2 hours before bed\n"
            "- Never skip breakfast — it regulates hunger hormones\n"
            "- Walk 8,000–10,000 steps daily\n"
            "- Avoid liquid calories (juices, chai with sugar)\n"
            "- Track portions — not all 'healthy' foods are low-calorie!\n\n"
            "👉 **For a 100% personalized plan, share your:** Age, gender, current weight, "
            "height, and how much weight you want to lose.\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Weight gain ───────────────────────────────────────────────────
    if intent == "weight_gain":
        b = random.choice(meals["breakfast"])
        l = random.choice(meals["lunch"])
        d = random.choice(meals["dinner"])
        return (
            "💪 **Personalized Weight / Muscle Gain Plan**\n\n"
            "**📋 Weight Gain Principles:**\n"
            "- Caloric surplus of 250–500 kcal/day above your TDEE\n"
            "- High protein (1.6–2.2g/kg body weight) to build muscle\n"
            "- Strength training 3–4x/week to ensure gains are muscle, not fat\n"
            "- Nutrient-dense, calorie-rich whole foods (not junk food)\n\n"
            "**🍽️ Sample 2,800 kcal Muscle Gain Day:**\n"
            f"🌅 **Breakfast:** {b} + 2 boiled eggs or 200g paneer (~600 kcal)\n"
            f"🍎 **Mid-Morning:** Banana + peanut butter (2 tbsp) + milk (~350 kcal)\n"
            f"☀️ **Lunch:** {l} + extra serving of dal/rice (~700 kcal)\n"
            f"🍵 **Pre-Workout Snack:** Roasted chana + dates (~250 kcal)\n"
            f"🌙 **Dinner:** {d} + 1 cup warm milk (~700 kcal)\n"
            "💧 **Water:** 3–4 litres/day\n"
            "📊 **Daily Total:** ~2,800 kcal | Protein ~130g | Carbs ~350g | Fat ~75g\n\n"
            "**💡 Key Tips:**\n"
            "- Eat every 3–4 hours — skipping meals sabotages gains\n"
            "- Post-workout: Consume protein within 45 minutes\n"
            "- Prioritize sleep — growth hormone is released during sleep\n"
            "- Include calorie-dense foods: nuts, seeds, ghee, avocado\n\n"
            "👉 **For a precise plan, tell me your:** Age, gender, weight, height, and workout type.\n\n"
            f"{cfg['disclaimer']}"
        )

    # ── Meal plan ─────────────────────────────────────────────────────
    if intent in ("meal_plan", "general_nutrition"):
        # Check if profile info is available in conversation
        has_profile = False
        if conversation_history:
            history_text = " ".join(
                m["content"].lower() for m in conversation_history if m["role"] == "user"
            )
            profile_keywords = ["kg", "cm", "years", "male", "female", "weight loss", "weight gain",
                                 "muscle", "maintenance", "diabetic", "veg", "non-veg", "vegan"]
            has_profile = sum(1 for kw in profile_keywords if kw in history_text) >= 3

        if not has_profile:
            return (
                "🥗 **I'd love to create a personalized meal plan for you!**\n\n"
                "To make it truly tailored to your needs, I need a few details:\n\n"
                "1. 👤 **Name & Age** — (e.g., Priya, 28 years)\n"
                "2. ⚖️ **Current Weight** — (e.g., 65 kg)\n"
                "3. 📏 **Height** — (e.g., 162 cm)\n"
                "4. 🚶 **Activity Level** — Sedentary / Light / Moderate / Active / Very Active\n"
                "5. 🎯 **Goal** — Weight Loss / Weight Gain / Muscle Gain / Maintenance\n"
                "6. 🥦 **Diet Preference** — Veg / Non-Veg / Vegan\n"
                "7. 🩺 **Medical Conditions** — (if any: Diabetes, PCOS, Thyroid, BP, etc.)\n"
                "8. 🚫 **Allergies** — (if any: dairy, gluten, nuts, etc.)\n"
                "9. 📍 **City / Country** — (for regional food suggestions)\n\n"
                "Once I have these details, I'll generate a **completely personalized** daily meal plan "
                "with calories, macros, and health tips! 🌱"
            )

        # Generate a unique plan with randomized meals
        b = random.choice(meals["breakfast"])
        ms = random.choice(meals["morning_snack"])
        l = random.choice(meals["lunch"])
        es = random.choice(meals["snacks"])
        d = random.choice(meals["dinner"])

        return (
            "🍽️ **Your Personalized Daily Meal Plan**\n\n"
            f"🌅 **Breakfast** (~280 kcal | P: 14g C: 38g F: 7g)\n{b}\n\n"
            f"🍎 **Mid-Morning Snack** (~110 kcal)\n{ms}\n\n"
            f"☀️ **Lunch** (~420 kcal | P: 18g C: 60g F: 9g)\n{l}\n\n"
            f"🍵 **Evening Snack** (~130 kcal)\n{es}\n\n"
            f"🌙 **Dinner** (~330 kcal | P: 16g C: 44g F: 8g)\n{d}\n\n"
            "💧 **Water Intake:** 8–10 glasses (2.5–3 litres) throughout the day\n\n"
            "📊 **Daily Totals:** ~1,270 kcal | Protein ~48g | Carbs ~142g | Fat ~24g\n\n"
            "💡 **Today's Health Tips:**\n"
            "- Eat your largest meal at lunch, lighter at dinner\n"
            "- Chew slowly — it takes 20 min for your brain to register fullness\n"
            "- Include a rainbow of vegetables across the day\n"
            "- Avoid screens during meals for mindful eating\n"
            "- Light 15-min walk after dinner improves digestion\n\n"
            "This information is for educational purposes and is not a substitute for professional medical advice."
        )

    # ── Recipe intent ─────────────────────────────────────────────────
    if intent == "recipe":
        return (
            "👨‍🍳 **Recipe Request**\n\n"
            "I'd be happy to share a healthy recipe! Please tell me:\n\n"
            "- Which dish do you want the recipe for?\n"
            "- Any dietary restrictions (veg, vegan, gluten-free, low-calorie)?\n"
            "- Serving size (for how many people)?\n\n"
            "For example: *'Give me a healthy recipe for besan chilla for 2 people'*\n"
            "or *'Low-calorie recipe for palak paneer'*\n\n"
            "This information is for educational purposes and is not a substitute for professional medical advice."
        )

    # ── Default informational ─────────────────────────────────────────
    return (
        f"🤖 I'm **{cfg['persona']}**, your AI nutrition assistant!\n\n"
        "I can help you with:\n"
        "- 🍽️ Personalized meal plans (just share your details)\n"
        "- 📊 Calorie & macro calculations\n"
        "- 🩺 Disease-specific diet advice (PCOS, Diabetes, Thyroid, BP, Kidney)\n"
        "- 🧮 BMI & ideal weight calculations\n"
        "- 🥗 Healthy Indian & global recipes\n"
        "- 👨‍👩‍👧 Family nutrition planning\n"
        "- 💪 Weight loss & muscle gain programs\n\n"
        "Try asking:\n"
        "- *'Create a 1500 kcal Indian vegetarian meal plan for weight loss'*\n"
        "- *'What should someone with PCOS eat?'*\n"
        "- *'Calculate my daily calorie needs'*\n\n"
        "*(Note: IBM Watsonx.ai connection unavailable — using built-in responses)*\n\n"
        "This information is for educational purposes and is not a substitute for professional medical advice."
    )


# ── Nutrition calculation helpers ──────────────────────────────────────
def calculate_bmi(weight_kg: float, height_cm: float) -> dict:
    height_m = height_cm / 100
    bmi = round(weight_kg / (height_m ** 2), 1)
    if bmi < 18.5:
        category, color = "Underweight", "#3b82f6"
    elif bmi < 25:
        category, color = "Normal weight", "#22c55e"
    elif bmi < 30:
        category, color = "Overweight", "#f59e0b"
    else:
        category, color = "Obese", "#ef4444"
    ideal_min = round(18.5 * (height_m ** 2), 1)
    ideal_max = round(24.9 * (height_m ** 2), 1)
    return {
        "bmi": bmi,
        "category": category,
        "color": color,
        "ideal_min": ideal_min,
        "ideal_max": ideal_max,
    }


def calculate_tdee(weight_kg: float, height_cm: float, age: int,
                   gender: str, activity: str) -> dict:
    """Calculate Total Daily Energy Expenditure using Mifflin-St Jeor."""
    if gender.lower() == "male":
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
        "very_active": 1.9,
    }
    tdee = round(bmr * multipliers.get(activity, 1.55))
    protein_g = round(weight_kg * 1.2)
    carbs_g = round((tdee * 0.50) / 4)
    fat_g = round((tdee * 0.25) / 9)
    # Dynamic macro bar percentages
    total_macro_kcal = (protein_g * 4) + (carbs_g * 4) + (fat_g * 9)
    return {
        "bmr": round(bmr),
        "tdee": tdee,
        "weight_loss": max(1200, tdee - 500),
        "weight_gain": tdee + 300,
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fat_g": fat_g,
        "protein_pct": round((protein_g * 4 / total_macro_kcal) * 100) if total_macro_kcal else 25,
        "carbs_pct": round((carbs_g * 4 / total_macro_kcal) * 100) if total_macro_kcal else 50,
        "fat_pct": round((fat_g * 9 / total_macro_kcal) * 100) if total_macro_kcal else 25,
    }


def get_meal_plan(goal: str, calories: int, diet_type: str) -> dict:
    """Generate a dynamic, unique structured daily meal plan."""
    cfg = AGENT_CONFIG
    meals = cfg["indian_meals"]

    # Use random selection for variety on every call
    breakfast = random.choice(meals["breakfast"])
    lunch = random.choice(meals["lunch"])
    dinner = random.choice(meals["dinner"])
    morning_snack = random.choice(meals["morning_snack"])
    evening_snack = random.choice(meals["snacks"])

    # Calorie distribution by goal
    if goal in ("weight_loss", "diabetic"):
        dist = {"b": 0.25, "ms": 0.08, "l": 0.32, "es": 0.10, "d": 0.25}
    elif goal in ("weight_gain", "muscle_gain"):
        dist = {"b": 0.28, "ms": 0.12, "l": 0.30, "es": 0.12, "d": 0.28}
    else:  # maintenance, heart_healthy, etc.
        dist = {"b": 0.25, "ms": 0.10, "l": 0.33, "es": 0.10, "d": 0.27}

    # Tips vary by goal
    tips_by_goal = {
        "weight_loss": [
            "Eat dinner at least 2 hours before sleep",
            "Chew food slowly — it takes 20 min for fullness signals to reach the brain",
            "Avoid liquid calories (fruit juices, chai with sugar, soft drinks)",
            "Walk 8,000–10,000 steps daily for fat burning",
            "Prioritize protein at every meal to preserve muscle mass",
        ],
        "weight_gain": [
            "Never skip meals — eat every 3–4 hours",
            "Add calorie-dense foods: nuts, seeds, ghee, avocado",
            "Strength training 3–4x/week converts calories to muscle",
            "Consume protein within 45 min post-workout",
            "Track your food intake to ensure surplus is being met",
        ],
        "diabetic": [
            "Eat small meals every 3–4 hours to prevent blood sugar spikes",
            "Choose brown rice and whole wheat over refined grains",
            "Walk 15–20 min after each major meal to lower glucose",
            "Include bitter gourd (karela), fenugreek (methi) regularly",
            "Avoid fruit juices — eat whole fruit instead (better fiber)",
        ],
        "heart_healthy": [
            "Limit sodium to under 2,300 mg/day (about 1 tsp salt)",
            "Choose steaming, baking, or stir-frying over deep frying",
            "Include omega-3 rich foods: walnuts, flaxseeds, fish (if non-veg)",
            "Increase potassium intake: banana, sweet potato, spinach",
            "Avoid trans fats: margarine, hydrogenated oils, packaged cookies",
        ],
        "maintenance": [
            "Eat a colorful variety of vegetables every day",
            "Drink 8–10 glasses of water daily",
            "Maintain consistent meal timings for hormonal balance",
            "Include fermented foods (curd, idli, dosa) for gut health",
            "Limit processed and packaged foods to maintain nutrition quality",
        ],
    }

    tips = tips_by_goal.get(goal, tips_by_goal["maintenance"])

    return {
        "goal": goal,
        "total_calories": calories,
        "diet_type": diet_type,
        "breakfast":      {"meal": breakfast,     "calories": round(calories * dist["b"])},
        "morning_snack":  {"meal": morning_snack,  "calories": round(calories * dist["ms"])},
        "lunch":          {"meal": lunch,          "calories": round(calories * dist["l"])},
        "evening_snack":  {"meal": evening_snack,  "calories": round(calories * dist["es"])},
        "dinner":         {"meal": dinner,         "calories": round(calories * dist["d"])},
        "tips": tips,
    }


# ── Flask routes ───────────────────────────────────────────────────────
@app.route("/")
def index():
    if "conversation" not in session:
        session["conversation"] = []
    return render_template("index.html", agent_name=AGENT_CONFIG["persona"])


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    if "conversation" not in session:
        session["conversation"] = []

    conversation = session["conversation"]
    conversation.append({
        "role": "user",
        "content": user_message,
        "timestamp": datetime.now().isoformat(),
    })

    bot_response = query_watsonx(user_message, conversation)

    conversation.append({
        "role": "assistant",
        "content": bot_response,
        "timestamp": datetime.now().isoformat(),
    })
    session["conversation"] = conversation[-20:]
    session.modified = True

    # ── Build enriched metadata for frontend rendering ──────────────
    cfg = AGENT_CONFIG
    intents = _detect_all_intents(user_message)
    udata   = _extract_user_data(user_message)
    bmi_data  = _compute_bmi_from_data(udata)
    tdee_data = _compute_tdee_from_data(udata)

    # BMI from user-stated value if not calculated
    if not bmi_data and "bmi" in udata:
        bv = udata["bmi"]
        if bv < 18.5:
            cat, col = "Underweight", "#3b82f6"
        elif bv < 25:
            cat, col = "Normal weight", "#22c55e"
        elif bv < 30:
            cat, col = "Overweight", "#f59e0b"
        else:
            cat, col = "Obese", "#ef4444"
        bmi_data = {"bmi": bv, "category": cat, "color": col,
                    "ideal_min": None, "ideal_max": None}

    image_key = cfg["intent_image_map"].get(intents[0], "healthy_diet")
    cards     = _build_cards(udata, bmi_data, tdee_data)
    progress  = _build_progress_values(tdee_data)
    actions   = _build_quick_actions(intents)

    return jsonify({
        "response":       bot_response,
        "timestamp":      datetime.now().strftime("%H:%M"),
        "image_key":      image_key,
        "intents":        intents,
        "cards":          cards,
        "progress":       progress,
        "quick_actions":  actions,
        "user_data":      udata,
        "bmi":            bmi_data,
        "tdee":           tdee_data,
    })


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    Structured analysis endpoint — returns full JSON payload for UI rendering
    without a conversational chat response. Ideal for frontend card/chart rendering.
    """
    data = request.get_json()
    user_message = data.get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    cfg      = AGENT_CONFIG
    intents  = _detect_all_intents(user_message)
    udata    = _extract_user_data(user_message)
    bmi_data = _compute_bmi_from_data(udata)
    tdee_data= _compute_tdee_from_data(udata)

    if not bmi_data and "bmi" in udata:
        bv = udata["bmi"]
        if bv < 18.5:
            cat, col = "Underweight", "#3b82f6"
        elif bv < 25:
            cat, col = "Normal weight", "#22c55e"
        elif bv < 30:
            cat, col = "Overweight", "#f59e0b"
        else:
            cat, col = "Obese", "#ef4444"
        bmi_data = {"bmi": bv, "category": cat, "color": col,
                    "ideal_min": None, "ideal_max": None}

    image_key = cfg["intent_image_map"].get(intents[0], "healthy_diet")
    cards     = _build_cards(udata, bmi_data, tdee_data)
    progress  = _build_progress_values(tdee_data)
    actions   = _build_quick_actions(intents)

    return jsonify({
        "intents":       intents,
        "image_key":     image_key,
        "user_data":     udata,
        "bmi":           bmi_data,
        "tdee":          tdee_data,
        "cards":         cards,
        "progress":      progress,
        "quick_actions": actions,
    })


@app.route("/api/bmi", methods=["POST"])
def bmi_endpoint():
    data = request.get_json()
    try:
        result = calculate_bmi(
            float(data["weight"]),
            float(data["height"])
        )
        return jsonify(result)
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/tdee", methods=["POST"])
def tdee_endpoint():
    data = request.get_json()
    try:
        result = calculate_tdee(
            float(data["weight"]),
            float(data["height"]),
            int(data["age"]),
            data["gender"],
            data["activity"],
        )
        return jsonify(result)
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/meal-plan", methods=["POST"])
def meal_plan_endpoint():
    data = request.get_json()
    try:
        result = get_meal_plan(
            data.get("goal", "maintenance"),
            int(data.get("calories", 2000)),
            data.get("diet_type", "balanced"),
        )
        return jsonify(result)
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/family-profile", methods=["POST"])
def family_profile():
    """Save family member profiles and return personalized advice summary."""
    data = request.get_json()
    members = data.get("members", [])
    summary = []
    for m in members:
        try:
            bmi_data = calculate_bmi(float(m["weight"]), float(m["height"]))
            tdee_data = calculate_tdee(
                float(m["weight"]), float(m["height"]),
                int(m["age"]), m.get("gender", "male"), "moderate"
            )
            summary.append({
                "name": m.get("name", "Member"),
                "age": m["age"],
                "bmi": bmi_data["bmi"],
                "bmi_category": bmi_data["category"],
                "bmi_color": bmi_data["color"],
                "daily_calories": tdee_data["tdee"],
                "protein_g": tdee_data["protein_g"],
            })
        except Exception:
            continue
    return jsonify({"family_summary": summary})


@app.route("/api/clear", methods=["POST"])
def clear_chat():
    session["conversation"] = []
    session.modified = True
    return jsonify({"status": "cleared"})


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "agent": AGENT_CONFIG["persona"],
        "model": os.getenv("WATSONX_MODEL_ID", "ibm/granite-13b-chat-v2"),
        "watsonx_configured": bool(os.getenv("IBM_API_KEY")),
        "timestamp": datetime.now().isoformat(),
    })


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    print(f"\n🥗 {AGENT_CONFIG['persona']} — Nutrition Agent starting on port {port}")
    print(f"   Model: {os.getenv('WATSONX_MODEL_ID', 'ibm/granite-13b-chat-v2')}")
    print(f"   Watsonx configured: {bool(os.getenv('IBM_API_KEY'))}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
