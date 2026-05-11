# LingoGuide AI – Multimodal Language Learning Assistant

LingoGuide AI is a full-stack AI learning system that combines a FastAPI backend with a Streamlit dashboard to deliver multimodal language practice through:

- AI tutoring chat with grammar correction and explainable feedback
- Speech transcription with pronunciation coaching
- Image understanding with vocabulary extraction
- Progress tracking with charts, streaks, and badges

## Tech Stack

- Backend: FastAPI, OpenAI API, Hugging Face Transformers
- Frontend: Streamlit, Plotly
- Data Layer: JSON-backed mock progress store for easy local development

## Project Structure

```text
backend/
  core/
  models/
  routes/
  services/
frontend/
  app.py
models/
  mock_progress.json
  sample_lessons.json
README.md
requirements.txt
```

## Features

### 1. Chat-based AI Tutor

- Conversational tutoring endpoint at `POST /chat`
- Grammar correction with explainable reasons
- Vocabulary suggestions with examples
- Multi-language aware prompt structure
- Confidence score and motivational encouragement

### 2. Speech Input

- Audio upload endpoint at `POST /speech`
- Whisper-based transcription when `OPENAI_API_KEY` is configured
- Pronunciation score based on transcript similarity to a target phrase
- Friendly pronunciation coaching message

### 3. Image Learning

- Image upload endpoint at `POST /image`
- Hugging Face captioning pipeline for scene description
- Vocabulary cards generated from detected image concepts
- Follow-up learning prompt for sentence practice

### 4. Progress Tracking Dashboard

- Stats endpoint at `GET /progress`
- Words learned, accuracy score, practice time, and streak metrics
- Line and bar charts using Plotly
- JSON-backed mock data to keep the MVP lightweight

### 5. Explainable AI

- Structured grammar issue breakdowns
- Human-readable reasons for corrections
- Confidence scores for tutor, speech, and image outputs

## Local Setup

### 1. Create a virtual environment

```bash
python -m venv .venv
```

### 2. Activate it

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

If no API key is provided:

- Chat uses a deterministic offline fallback
- Speech uses a mock transcript fallback
- Image learning still works if the captioning model can be downloaded locally

## Running the App

### Start the FastAPI backend

```bash
uvicorn backend.main:app --reload --port 8000
```

### Start the Streamlit dashboard

Open a second terminal:

```bash
streamlit run frontend/app.py
```

## API Endpoints

### `POST /chat`

Request body:

```json
{
  "message": "i goed to school yesterday",
  "source_language": "English",
  "target_language": "Spanish",
  "proficiency_level": "Beginner",
  "history": []
}
```

### `POST /speech`

Form-data:

- `audio`: audio file
- `target_phrase`: optional phrase for pronunciation comparison

### `POST /image`

Form-data:

- `image`: image file

### `GET /progress`

Returns progress KPIs and daily activity data for charts.

## UI Notes

The Streamlit dashboard uses:

- `st.sidebar` for navigation
- `st.chat_input` and `st.chat_message` for the tutor flow
- `st.file_uploader` for voice and image workflows
- `st.metric` for KPI cards
- `st.plotly_chart` for analytics
- `st.session_state` for chat memory and live dashboard updates

## Scalability Suggestions

For an M.Tech-level evolution path, consider these upgrades:

1. Replace the JSON store with PostgreSQL and SQLAlchemy for multi-user persistence.
2. Add Redis caching and background task queues for heavy image and audio jobs.
3. Store raw conversation transcripts and learning analytics in a data warehouse for adaptive personalization.
4. Introduce JWT authentication and tenant-based user profiles.
5. Split AI providers behind a strategy layer so OpenAI, local LLMs, and custom models can be switched per feature.
6. Add async task orchestration with Celery or Dramatiq for long-running transcription and captioning jobs.
7. Add test coverage with `pytest`, contract tests for API schemas, and UI smoke tests with Playwright.

## Deployment Notes

### Minimal cloud deployment path

1. Deploy FastAPI on Render, Railway, or a container platform.
2. Deploy Streamlit on Streamlit Community Cloud or as a separate container.
3. Set `API_BASE_URL` in the frontend to the deployed backend URL.
4. Persist model cache and user progress with mounted storage or external managed services.

### Optional Docker direction

- Add one Dockerfile for FastAPI and one for Streamlit
- Use `docker-compose.yml` for local orchestration
- Mount a volume for cached models and persisted progress data

## Sample Data

- `models/mock_progress.json` contains starter dashboard metrics
- `models/sample_lessons.json` contains example language practice themes

## Notes for Reviewers

- The backend is modularized into routes and services for maintainability.
- Each module contains comments and docstrings to explain intent and behavior.
- The frontend is intentionally MVP-friendly while still using a polished SaaS-style layout.
