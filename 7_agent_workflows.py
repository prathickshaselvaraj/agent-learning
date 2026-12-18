import os
import json
from concurrent.futures import ThreadPoolExecutor
from google.genai import types
from common import llm, generate

# ---------- Setup ----------
WORKSPACE = os.path.abspath(r"D:\agent learning\exercise\workspace")
NOTES_DIR = os.path.join(WORKSPACE, "notes")
os.makedirs(NOTES_DIR, exist_ok=True)
MEMORY = []  # augmented LLM: facts kept across steps

# ---------- Tools (ACI: clear names, docs, guardrails) ----------
def safe_path(filename):
    # Poka-yoke: every file must stay inside the workspace folder
    path = os.path.abspath(os.path.join(WORKSPACE, filename))
    if not path.startswith(WORKSPACE + os.sep):
        raise ValueError("Path must stay inside the workspace folder.")
    return path

def search_notes(query):
    # Retrieval: keyword search over .txt files in workspace/notes
    words = [w.lower() for w in query.split()]
    hits = []
    for name in os.listdir(NOTES_DIR):
        if name.endswith(".txt"):
            with open(os.path.join(NOTES_DIR, name), encoding="utf-8") as f:
                text = f.read()
            if any(w in text.lower() for w in words):
                hits.append(f"[{name}]\n{text[:800]}")
    return "\n\n".join(hits) or "No matching notes."

def remember(note):
    MEMORY.append(note)
    return "Saved to memory."

def calculate(a, b, operation):
    ops = {
        "add": a + b,
        "subtract": a - b,
        "multiply": a * b,
        "divide": a / b if b else "Error: divide by zero",
    }
    return ops.get(operation, "Error: unknown operation")

def write_file(filename, content):
    with open(safe_path(filename), "w", encoding="utf-8") as f:
        f.write(content)
    return f"Saved to {filename}"

def read_file(filename):
    try:
        with open(safe_path(filename), encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "Error: file not found"

TOOL_FUNCS = {
    "search_notes": search_notes,
    "remember": remember,
    "calculate": calculate,
    "write_file": write_file,
    "read_file": read_file,
}

TOOLS = [types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="search_notes",
        description="Search the notes folder for text matching keywords. Use this before stating facts.",
        parameters=types.Schema(type="OBJECT", properties={
            "query": types.Schema(type="STRING", description="keywords separated by spaces")},
            required=["query"]),
    ),
    types.FunctionDeclaration(
        name="remember",
        description="Save one important fact to memory so later steps can use it.",
        parameters=types.Schema(type="OBJECT", properties={
            "note": types.Schema(type="STRING", description="one short fact")},
            required=["note"]),
    ),
    types.FunctionDeclaration(
        name="calculate",
        description="Exact arithmetic on two numbers. Always use this for math, never do it in your head.",
        parameters=types.Schema(type="OBJECT", properties={
            "a": types.Schema(type="NUMBER", description="first number"),
            "b": types.Schema(type="NUMBER", description="second number"),
            "operation": types.Schema(type="STRING",
                enum=["add", "subtract", "multiply", "divide"])},
            required=["a", "b", "operation"]),
    ),
    types.FunctionDeclaration(
        name="write_file",
        description="Save text to a file in the workspace. Use a plain file name like report.txt.",
        parameters=types.Schema(type="OBJECT", properties={
            "filename": types.Schema(type="STRING", description="plain file name"),
            "content": types.Schema(type="STRING", description="text to save")},
            required=["filename", "content"]),
    ),
    types.FunctionDeclaration(
        name="read_file",
        description="Read a file from the workspace folder.",
        parameters=types.Schema(type="OBJECT", properties={
            "filename": types.Schema(type="STRING", description="plain file name")},
            required=["filename"]),
    ),
])]

# ---------- Specialist roles (used by routing) ----------
ROLES = {
    "research": "You are a research specialist. Search the notes before stating facts. Save key facts with remember.",
    "math": "You are a math specialist. Use the calculate tool for every arithmetic step.",
    "writing": "You are a writing specialist. Write clear, well-structured prose.",
}

# ---------- Autonomous agent loop ----------
def run_agent(instructions, specialist, max_steps=6):
    system = (ROLES[specialist] + " Work in small steps and use one tool at a time. "
              "When the task is done, reply with the answer and no tool call.")
    contents = [types.Content(role="user", parts=[types.Part(
        text=instructions + "\n\nMemory:\n" + "\n".join(MEMORY))])]
    config = types.GenerateContentConfig(
        system_instruction=system,
        tools=TOOLS,
        max_output_tokens=1024,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
    )
    last_keys = None
    for step in range(1, max_steps + 1):
        response = generate(contents, config)
        content = response.candidates[0].content
        contents.append(content)

        calls = [p.function_call for p in content.parts if p.function_call]
        if not calls:
            return response.text  # STOP 1: model is done

        keys = [(c.name, json.dumps(dict(c.args), sort_keys=True)) for c in calls]
        if keys == last_keys:
            return "Stopped: repeated the same tool call."  # STOP 2: loop detected
        last_keys = keys

        results = []
        for call in calls:
            args = dict(call.args)
            print(f"    [{specialist} step {step}] {call.name} {args}")
            try:
                out = TOOL_FUNCS[call.name](**args)
            except Exception as e:  # send errors back so the model can fix them
                out = f"Error: {e}"
            results.append(types.Part.from_function_response(
                name=call.name, response={"result": out}))
        contents.append(types.Content(role="user", parts=results))

    return "Stopped: max steps reached."  # STOP 3: limit

# ---------- Parallelization: sectioning ----------
def guard(user_input):
    with ThreadPoolExecutor() as ex:
        safety = ex.submit(llm,
            f"Is this request harmful? Reply SAFE or UNSAFE only.\n\n{user_input}", None, 10)
        goal = ex.submit(llm,
            f"Rewrite this as one clear goal sentence. Output only the sentence.\n\n{user_input}",
            None, 100)
        is_safe = "UNSAFE" not in safety.result().upper()
        return is_safe, goal.result().strip()

# ---------- Orchestrator-workers ----------
def orchestrate(goal):
    raw = llm(
        "Break this goal into 2-4 subtasks. Each subtask gets a role: research, math, or writing. "
        'Reply with ONLY a JSON list like [{"title": "...", "role": "research", "instructions": "..."}]. '
        f"No markdown.\n\nGoal: {goal}"
    )
    raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        return [{"title": "Full task", "role": "writing", "instructions": goal}]  # fallback
    return [p for p in plan if p.get("role") in ROLES]

# ---------- Prompt chaining with a gate ----------
def chain_report(goal, findings):
    outline = llm(f"Write an outline of 4-6 bullet points for a short report on: {goal}")
    bullets = [l for l in outline.splitlines()
               if l.strip().startswith(("-", "*", "•")) or l.strip()[:1].isdigit()]
    if len(bullets) < 3:  # GATE
        return None
    return llm(
        f"Write the report following this outline. Use only these findings.\n\n"
        f"Outline:\n{outline}\n\nFindings:\n{findings}",
        max_tokens=2048,
    )

# ---------- Evaluator-optimizer ----------
def evaluate_and_refine(goal, draft, criteria, max_rounds=2):
    for i in range(1, max_rounds + 1):
        verdict = llm(
            f"Criteria:\n{criteria}\n\nReport:\n{draft}\n\n"
            "If ALL criteria are met, reply exactly: PASS\n"
            "Otherwise reply: FEEDBACK: followed by specific fixes."
        )
        print(f"  [evaluator round {i}] {verdict[:80]}")
        if verdict.strip().startswith("PASS"):
            break
        draft = llm(
            f"Goal: {goal}\n\nDraft:\n{draft}\n\nFeedback:\n{verdict}\n\n"
            "Rewrite the report applying the feedback. Output only the report.",
            max_tokens=2048,
        )
    return draft

# ---------- Parallelization: voting ----------
def vote_review(report, n=3):
    prompt = ("Is this report accurate, clear, and complete? "
              "First line: APPROVE or REJECT. Then one reason.\n\n" + report)
    with ThreadPoolExecutor() as ex:
        votes = list(ex.map(lambda _: llm(prompt, max_tokens=200), range(n)))
    approvals = sum(v.strip().upper().startswith("APPROVE") for v in votes)
    return approvals > n // 2, votes

# ---------- Main pipeline ----------
def main(task):
    print("\n== 1. Guard (parallel: safety check + goal rewrite)")
    is_safe, goal = guard(task)
    if not is_safe:
        return "Blocked by guardrail."
    print("  Goal:", goal)

    print("\n== 2. Orchestrator plans subtasks")
    plan = orchestrate(goal)
    for p in plan:
        print(f"  - [{p['role']}] {p['title']}")

    print("\n== 3. Workers run (routed to specialists)")
    findings = []
    for p in plan:
        extra = ""
        if p["role"] == "writing":
            extra = "\n\nResults so far:\n" + "\n\n".join(findings)
        out = run_agent(p["instructions"] + extra, p["role"])
        findings.append(f"## {p['title']}\n{out}")
        print(f"  done: {p['title']}")
    findings_text = "\n\n".join(findings)

    print("\n== 4. Chain: outline -> gate -> write")
    report = chain_report(goal, findings_text)
    if report is None:
        print("  Gate failed, using raw findings.")
        report = findings_text

    print("\n== 5. Evaluator-optimizer")
    report = evaluate_and_refine(
        goal, report,
        criteria="- Answers the goal\n- Uses the findings\n- Has clear headings\n- Under 400 words",
    )

    print("\n== 6. Voting review")
    approved, votes = vote_review(report)
    print(f"  Approved by vote: {approved}")

    write_file("report.txt", report)
    return f"Report saved to {os.path.join(WORKSPACE, 'report.txt')}"

if __name__ == "__main__":
    task = ("Use my notes to explain how sleep affects student performance, "
            "calculate the total hours a student sleeps in a week at 7.5 hours per night, "
            "and write a short report.")
    print("\nFINAL:", main(task))