from common import llm

def prompt_chain(topic):
    # Step 1: outline
    outline = llm(f"Write a short outline (5 bullet points) for an article about: {topic}")

    # Step 2: gate (programmatic check on the intermediate result)
    if len(outline.splitlines()) < 3:
        return "Gate failed: outline too short."

    # Step 3: write from the outline
    return llm(f"Write a 300-word article following this outline:\n\n{outline}")

if __name__ == "__main__":
    print(prompt_chain("why sleep matters for students"))