# Task 1: Agentic Workflows from Scratch

Five agentic workflow patterns from Anthropic's "Building Effective Agents," built with the Gemini API and no agent framework.

## Patterns

| File | Pattern | What it does |
|---|---|---|
| `1_chaining.py` | Prompt chaining | Outline, check it with a gate, then write an article |
| `2_routing.py` | Routing | Classifies a query as billing, technical, or general, then answers with a matching role |
| `3_parallel.py` | Parallelization | Sectioning runs a safety check alongside the answer. Voting reviews code three times and takes a majority |
| `4_orchestrator.py` | Orchestrator-workers | Plans subtasks as JSON, runs each one, then combines the results |
| `5_evaluator.py` | Evaluator-optimizer | One call drafts, another critiques, and the draft is rewritten until it passes |
| `6_autonomous.py` | Autonomous agent | A tool-use loop where the model calls a `multiply` tool until it finishes |
| `7_agent_workflows.py` | Combined agent | Uses all patterns with four tools: search notes, calculate, write file, read file |
| `common.py` | Shared helper | Gemini client, `llm()` function, and retry on 429 and 503 errors |

## Setup

```powershell
cd "D:\agent learning"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install google-genai
cd exercise
```

Get a key from **aistudio.google.com/apikey**, then set it:

```powershell
$env:GEMINI_API_KEY="your-key-here"
```

Never commit your key. The code reads it from the environment.

## Run

Run each file in order:

```powershell
python 1_chaining.py
python 2_routing.py
python 3_parallel.py
python 4_orchestrator.py
python 5_evaluator.py
python 6_autonomous.py
python 7_agent_workflows.py
```

## Notes

- **Model:** `gemini-2.5-flash`, set in `common.py`.
- **Free tier:** Limit is 15 requests per minute. The code waits and retries on 429 and 503 errors, so a run can be slow.
- **Notes folder:** File 7 reads `workspace/notes/*.txt`. Add your own notes there to test search.
- **Output:** File 7 writes `workspace/report.txt`. The `workspace/` folder is in `.gitignore`.
- **Voting results:** The voting step in file 7 is noisy. A "False" approval doesn't mean the code failed.
- **Math check:** File 7 passes calculated results to the writing step, so the report uses exact numbers.
