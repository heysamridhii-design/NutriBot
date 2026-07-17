# 🥗 NutriBot — AI-Powered Nutrition Agent

**IBM Watsonx.ai + Flask + Granite Models**

An intelligent nutrition assistant with chat UI, BMI calculator, meal planning,
nutrition dashboard, and family diet profiles — powered by IBM Granite language models.

---

## 📁 Project Structure

```
NUTRITION/
├── app.py                  ← Flask backend + AGENT_INSTRUCTIONS
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .env                    ← Your credentials (gitignored)
├── templates/
│   └── index.html          ← Frontend (Bootstrap 5, responsive)
├── static/
│   ├── css/style.css       ← Custom CSS, dark mode, animations
│   └── js/app.js           ← Chat, BMI, meal plan, family logic
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
# Navigate to project folder
cd NUTRITION

# Create a Python virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS / Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure IBM Watsonx.ai Credentials

```bash
# Copy the template
cp .env.example .env
```

Edit `.env` with your real credentials:

```env
IBM_API_KEY=your_ibm_cloud_api_key_here
WATSONX_PROJECT_ID=your_watsonx_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_MODEL_ID=ibm/granite-13b-chat-v2
FLASK_SECRET_KEY=change-this-in-production
```

#### How to get IBM Watsonx.ai credentials:

1. Go to [IBM Cloud](https://cloud.ibm.com) → Create a free account
2. Search for **"Watson Machine Learning"** → Create a service instance
3. Go to **Manage → Access (IAM)** → Create an **API Key**
4. Open [Watsonx.ai platform](https://dataplatform.cloud.ibm.com)
5. Create a **Project** → Copy the **Project ID** from project settings
6. Paste both into your `.env` file

### 3. Run the Application

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## 🎨 Features

| Feature | Description |
|---------|-------------|
| 💬 **AI Chat** | Conversational nutrition advice via IBM Granite |
| 📊 **Dashboard** | TDEE, BMR, and macro targets calculator |
| 🍽️ **Meal Planner** | Goal-based daily meal plan generator |
| 🧮 **BMI Calculator** | BMI with healthy weight range |
| 👨‍👩‍👧 **Family Profiles** | Per-member nutrition analysis |
| 🌙 **Dark Mode** | Toggle with persistence |
| 📱 **Mobile Ready** | Fully responsive Bootstrap 5 layout |
| ⚡ **Fallback Mode** | Works without Watsonx.ai (rule-based responses) |

---

## ⚙️ Customize the Agent (AGENT_INSTRUCTIONS)

Open `app.py` and edit the `AGENT_CONFIG` dictionary at the top:

```python
AGENT_CONFIG = {
    # Change the agent's personality
    "tone": "friendly and motivating",     # professional | friendly | casual
    "persona": "NutriBot",                 # Change the agent name

    # Add or remove diet specializations
    "specialization": [
        "Indian vegetarian and vegan diets",
        "Diabetic-friendly meal planning",
        # Add your own...
    ],

    # Enable/disable Indian food preferences
    "indian_food": True,

    # Customize Indian meal options
    "indian_meals": {
        "breakfast": ["Poha", "Upma", ...],
        # Add your own regional favorites...
    },

    # Safety rules (always enforced)
    "safety_rules": [
        "Never recommend more than 1200 kcal/day without supervision",
        # Add more rules...
    ],

    # AI temperature (0.0 = deterministic, 1.0 = creative)
    "temperature": 0.7,

    # Response language
    "response_language": "English",   # "Hindi", "Hinglish", etc.
}
```

---

## 🛠️ API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Main web application |
| `POST` | `/api/chat` | Send a chat message to the AI agent |
| `POST` | `/api/bmi` | Calculate BMI |
| `POST` | `/api/tdee` | Calculate TDEE + macros |
| `POST` | `/api/meal-plan` | Generate a structured meal plan |
| `POST` | `/api/family-profile` | Analyze family member nutrition |
| `POST` | `/api/clear` | Clear chat history |
| `GET`  | `/api/health` | Health check / status |

### Example API Call

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Give me a 1500 kcal Indian vegetarian meal plan"}'
```

---

## 🐳 Docker Deployment (Optional)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
```

```bash
docker build -t nutribot .
docker run -p 5000:5000 --env-file .env nutribot
```

---

## ☁️ Production Deployment

### Using Gunicorn (Linux / Cloud)

```bash
gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 120 app:app
```

### IBM Code Engine / Cloud Foundry

```bash
ibmcloud login
ibmcloud target --cf
ibmcloud cf push nutribot -m 512M
```

### Environment Variables for Production

```bash
FLASK_ENV=production
FLASK_DEBUG=False
FLASK_SECRET_KEY=<strong-random-key>
```

---

## 🔒 Security Notes

- Never commit `.env` to version control — it's listed in `.gitignore`
- Rotate your IBM API Key regularly in IBM Cloud IAM
- Set `FLASK_SECRET_KEY` to a strong random string in production
- Use HTTPS behind a reverse proxy (nginx / Caddy) in production

---

## 📦 Model Options

| Model ID | Speed | Quality | Use Case |
|----------|-------|---------|----------|
| `ibm/granite-13b-chat-v2` | ⚡ Fast | ★★★★ | Default chat, recommended |
| `ibm/granite-20b-multilingual` | Medium | ★★★★★ | Hindi / multilingual |
| `ibm/granite-34b-code-instruct` | Slower | ★★★★★ | Structured JSON output |

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'feat: add my feature'`
4. Push and open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built with ❤️ using IBM Watsonx.ai, Flask, and Bootstrap 5*
