# Food Recommendation Agent

A minimal AI agent for food delivery apps like Swiggy or Zomato.

This agent suggests new food items based on user taste, climate, dietary needs, and regional preferences. It also promotes healthy foods and includes a simple ALHF-style feedback loop to adapt recommendations over time.

## Features

- Personalized food suggestions based on taste profile, health needs, and climate
- Supports regional language preference for recommendations
- Minimal configuration: OpenAI API key, optional food app login details
- Feedback loop stores real-time user responses and updates recommendations

## Setup

1. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

2. Copy `config.example.json` to `config.json` and add values.

3. Set your OpenAI API key in `config.json` or use environment variable `OPENAI_API_KEY`.

## Usage

Run the agent with sample arguments:

```bash
python run_agent.py --name "Arun" --taste "spicy,comfort" --climate humid --region "Bangalore" --language hindi
```

Start the interactive web UI:

```bash
python web_app.py
```

Then open http://127.0.0.1:5000 in your browser.

You can also provide a `config.json` file with platform login details and API keys.

## Files

- `food_agent.py` — core recommendation engine
- `feedback_loop.py` — feedback storage and adaptation
- `run_agent.py` — command-line entrypoint
- `config.example.json` — sample minimal configuration

## Notes

This project is a scaffold and can be extended with real food delivery platform integration, database persistence, and richer user modeling.
