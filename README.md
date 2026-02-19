
## Agentic AI-powered CV Assistant

Agentic AI-powered CV Assistant capable of answering context-aware questions based on user biodata. Integrated OpenAI models with a Python backend and deployed via scalable cloud infrastructure. Enabled intelligent, personalized, and structured responses for interview and portfolio use cases.

### Requirements

- **Python**: 3.11+

### Setup

Create a virtual environment and install dependencies:

```bash
cd feedback
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Set environment variables (copy the example file):

```bash
cp .env.example .env
```

Then edit `.env` and set:

- **`OPENAI_API_KEY`**: your OpenAI API key
- **`SENDGRID_API_KEY`**: your sendgrid API key

### Run

```bash
python app.py
```

### Project structure

- **`app.py`**: main application entrypoint
- **`file-resources/`**: local reference files used by the app
- **`.env.example`**: template for required environment variables

