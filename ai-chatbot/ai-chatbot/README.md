# Relay — AI Chatbot Web Application

A full-stack conversational platform built with Flask, providing multi-turn,
context-aware chat backed by the Google Gemini API.

## Stack

- **Backend:** Flask (Python) — session-based conversation state, thin
  wrapper around the Gemini SDK
- **Frontend:** HTML5, CSS3, vanilla JavaScript — no build step required
- **LLM provider:** Google Gemini (`gemini-2.5-flash` by default)

## Features

- Multi-turn dialogue with server-side session memory (last 12 turns kept
  per conversation, trimmed automatically to control latency/cost)
- Typing indicator, message timestamps, and per-message model tag
- `/api/reset` to start a clean conversation without reloading the page
- `/api/health` to check whether the Gemini API key is configured

## Project structure

```
ai-chatbot/
├── app.py                 # Flask app, routes, Gemini client
├── requirements.txt
├── .env.example
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## Setup

1. **Clone/copy the project, then create a virtual environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables:**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set:

   ```
   FLASK_SECRET_KEY=some-long-random-string
   GEMINI_API_KEY=AIza...
   ```

   Get a Gemini key at https://aistudio.google.com/app/apikey — the free
   tier does not require billing to be set up.

3. **Run the app:**

   ```bash
   python app.py
   ```

   Visit `http://localhost:5000`.

4. **Production:** run behind gunicorn instead of the Flask dev server:

   ```bash
   gunicorn -w 2 -b 0.0.0.0:5000 app:app
   ```

## How context/session state works

- On first visit, the server creates a `conversation_id` and an empty
  `history` list stored in the signed Flask session cookie.
- Every request appends the user message, calls Gemini with the trimmed
  history, appends the assistant reply, and re-saves the session.
- No chat content is stored in browser `localStorage`/`sessionStorage` —
  only the signed session cookie identifies the conversation, and the
  actual messages live server-side for the life of the session.
- `POST /api/reset` clears history and issues a new `conversation_id`.

## Extending it

- **Persist conversations to a database:** swap the in-memory session
  history for a lookup keyed by `conversation_id` in Redis/Postgres, so
  history survives server restarts and scales across multiple workers.
- **Streaming responses:** switch to Gemini's streaming API and relay
  chunks over Server-Sent Events for a token-by-token typing effect.
- **Add another provider back in:** the old code kept an OpenAI client
  alongside Gemini behind a small provider abstraction — reintroducing
  that pattern is straightforward if you want to support multiple models
  again later.
- **Auth:** add a login layer and key conversations by user ID instead of
  anonymous session ID.
- **Rate limiting:** add Flask-Limiter in front of `/api/chat` to protect
  your API quota.

## Security notes

- Set a strong, random `FLASK_SECRET_KEY` in production — this signs the
  session cookie that identifies each conversation.
- Never expose `GEMINI_API_KEY` to the frontend; all provider calls
  happen server-side in `app.py`.
- Consider setting `SESSION_COOKIE_SECURE = True` and serving over HTTPS
  in production.
