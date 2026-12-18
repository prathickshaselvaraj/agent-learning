from common import llm

def evaluator_optimizer(task, criteria, max_rounds=3):
    draft = llm(task)
    for round_num in range(1, max_rounds + 1):
        verdict = llm(
            f"Criteria:\n{criteria}\n\nText:\n{draft}\n\n"
            "If the text meets ALL criteria, reply exactly: PASS\n"
            "Otherwise reply: FEEDBACK: followed by specific fixes."
        )
        print(f"[round {round_num}] {verdict[:80]}...")
        if verdict.strip().startswith("PASS"):
            break
        draft = llm(
            f"Task: {task}\n\nPrevious draft:\n{draft}\n\n"
            f"Feedback:\n{verdict}\n\nRewrite the draft applying the feedback. Output only the draft."
        )
    return draft

if __name__ == "__main__":
    result = evaluator_optimizer(
    task="Write exactly ONE tagline for a coffee shop called Bean There. Output only the tagline, nothing else.",
    criteria="- Exactly one tagline, no list, no options\n- Under 8 words\n- Includes a pun\n- Mentions coffee or beans",
)
    print(result)