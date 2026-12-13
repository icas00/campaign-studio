# GenAI Campaign Studio

Generate a full product launch campaign from one brief: **social media posts (text)**, a **product image (image)** and a **landing page (code)**. Every output is checked automatically for quality before it reaches the user.

Built on IBM watsonx.ai (Granite models) as a hands-on extension of the IBM *Generative AI: Introduction and Applications* course, which covers text, image and code generation.

![Social posts with automatic checks](docs/screenshot-social.png)
![Landing page preview](docs/screenshot-landing.png)

## Why this project is more than a prompt wrapper

| Concern | How it's handled |
|---|---|
| **Unreliable LLM output** | Structured JSON output validated with Pydantic, plus a retry loop that feeds the parse error back to the model |
| **Output quality** | Automatic evals on every response: length limits per platform, product mention, hashtag count and format, call-to-action detection, HTML structure, mobile viewport, no external resources |
| **Vendor lock-in** | Provider abstraction: swap IBM watsonx, OpenAI or an offline mock with one env variable |
| **Cost and latency visibility** | Token usage and latency are returned with every response and shown in the UI |
| **Hallucinations** | System prompt forbids inventing prices, dates or specs; brief fields are passed as structured context |
| **Safety** | Generated HTML is previewed in a sandboxed iframe; evals flag external scripts |
| **Testability** | 17 pytest tests run fully offline with the mock provider, including retry and failure paths |
| **Performance** | Full-campaign requests run the three generations concurrently with `asyncio.gather` |

## Architecture

```
Browser UI (static/index.html)
        |
   FastAPI (app/main.py)          REST endpoints, validation, error mapping
        |
   Services (app/services.py)     prompt -> call model -> parse -> retry -> evaluate
     |          |          |
 prompts.py   evals.py   providers/
 (templates)  (checks)    base.py      interface
                          watsonx.py   IBM watsonx.ai (IAM token + chat API)
                          openai_provider.py  text + image generation
                          mock.py      offline, deterministic
```

## Quick start

```bash
git clone <your-repo-url> && cd genai-campaign-studio
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # runs in mock mode by default, no keys needed
uvicorn app.main:app --reload
```

Open http://localhost:8000 for the UI or http://localhost:8000/docs for the interactive API docs.

Run the tests:

```bash
pytest -q
```

Or with Docker:

```bash
docker build -t campaign-studio .
docker run -p 8000:8000 --env-file .env campaign-studio
```

## Using IBM watsonx.ai

1. Create a free IBM Cloud account and a watsonx.ai project.
2. Create an IBM Cloud API key and copy your project ID from the project's *Manage* tab.
3. In `.env` set `TEXT_PROVIDER=watsonx`, `WATSONX_API_KEY`, `WATSONX_PROJECT_ID` and the `WATSONX_URL` for your region.
4. Check that `WATSONX_MODEL` is a chat model available in your region (the model catalog changes over time).

For real images, set `IMAGE_PROVIDER=openai` and `OPENAI_API_KEY`. Without it, the app uses a placeholder image.

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/social` | `BrandBrief` | posts, per-post checks, score, usage |
| POST | `/api/image` | `{brief, style, scene}` | image (data URL), prompt used, usage |
| POST | `/api/landing-page` | `BrandBrief` | HTML, checks, score, usage |
| POST | `/api/campaign` | `BrandBrief` | all three |
| GET | `/api/health` | | active providers |

Example:

```bash
curl -X POST localhost:8000/api/social -H "Content-Type: application/json" -d '{
  "product_name": "MobiZ10",
  "description": "A flagship smartphone with a 200MP camera and 2-day battery life.",
  "audience": "young professionals",
  "tone": "bold and exciting",
  "platforms": ["twitter", "instagram"]
}'
```

## Prompt engineering techniques used

- **Role prompting:** a system prompt sets the persona (copywriter, front-end developer)
- **Structured context:** the brief is passed as labelled fields, not free text
- **Output format control:** a JSON schema for posts and a single fenced HTML file for code
- **Explicit constraints:** per-platform length and hashtag rules, required page sections
- **Image prompt engineering:** subject, scene, lighting, lens and mood are added automatically for photo-realistic results

## Ideas for extending it

- Add RAG: upload brand guidelines and retrieve them into the prompt
- Use an LLM-as-judge eval alongside the rule-based checks
- Save campaigns to PostgreSQL and compare prompt versions (A/B testing)
- Deploy to IBM Code Engine or any container platform
