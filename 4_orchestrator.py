import json
from common import llm

def orchestrate(task):
    # 1. Orchestrator decides the subtasks (not predefined)
    plan_raw = llm(
        "Break this task into 2-4 subtasks. Reply with ONLY a JSON list like "
        '[{"title": "...", "instructions": "..."}]. No markdown.\n\n'
        f"Task: {task}"
    )
    plan_raw = plan_raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    subtasks = json.loads(plan_raw)

    # 2. Workers execute each subtask
    results = []
    for st in subtasks:
        out = llm(f"{st['instructions']}\n\nContext task: {task}")
        results.append(f"## {st['title']}\n{out}")

    # 3. Orchestrator synthesizes
    return llm("Combine these sections into one coherent answer:\n\n" + "\n\n".join(results))

if __name__ == "__main__":
    print(orchestrate("Write a short guide to starting a vegetable garden"))