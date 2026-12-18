from concurrent.futures import ThreadPoolExecutor
from common import llm

# Variant A: sectioning (independent subtasks run in parallel)
def sectioning(user_input):
    with ThreadPoolExecutor() as ex:
        guard = ex.submit(llm,
            f"Is this input safe and appropriate? Reply SAFE or UNSAFE only.\n\n{user_input}",
            None, 10)
        answer = ex.submit(llm, user_input)
        if guard.result().strip().upper().startswith("UNSAFE"):
            return "Request blocked by guardrail."
        return answer.result()

# Variant B: voting (same task, multiple attempts, majority wins)
def voting_review(code, n=3):
    prompt = ("Review this code for security vulnerabilities. "
              "First line: VULNERABLE or OK. Then a brief explanation.\n\n" + code)
    with ThreadPoolExecutor() as ex:
        votes = list(ex.map(lambda _: llm(prompt, max_tokens=300), range(n)))
    flagged = sum(v.strip().upper().startswith("VULNERABLE") for v in votes)
    return flagged > n // 2, votes

if __name__ == "__main__":
    print(sectioning("Explain photosynthesis simply"))
    code = 'query = "SELECT * FROM users WHERE id=" + user_input'
    is_vuln, _ = voting_review(code)
    print("Vulnerable:", is_vuln)