# Social AI RAG Agent

Social AI is a PDF question-answering app with a FastAPI backend. It extracts PDF text, splits it into overlapping chunks, retrieves relevant passages, and sends grounded prompts to the Gemini API. Optional live web search uses SerpAPI.

## Run locally

1. Install Python dependencies:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create a local environment file:

   ```sh
   cp .env.example .env
   ```

   Add your keys to `.env`:

   ```dotenv
   GEMINI_API_KEY=your-gemini-key
   GEMINI_MODEL=gemini-3.5-flash-lite
   SERPAPI_API_KEY=your-serpapi-key
   ```

   Without a Gemini key, the app still retrieves and returns relevant PDF passages, but cannot answer general questions. Without a SerpAPI key, web search is unavailable. `.env` is ignored by Git; never commit provider keys.

3. Start the API and frontend in separate terminals:

   ```sh
   uvicorn backend.main:app --reload --port 8000
   ```

   ```sh
   python3 -m http.server 4173
   ```

4. Open [http://127.0.0.1:4173](http://127.0.0.1:4173). The API health check is at [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health), and interactive API docs are at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Uploaded documents are held in memory by the running API process and are cleared when it restarts. The initial retrieval implementation uses lexical ranking; no vector database or embedding model is currently configured.

## Tests

```sh
python3 -m unittest discover -s tests
```
