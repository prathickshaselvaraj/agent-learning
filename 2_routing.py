from common import llm

ROUTES = {
    "billing": "You are a billing support agent. Be precise about charges and refunds.",
    "technical": "You are a technical support agent. Give step-by-step fixes.",
    "general": "You are a friendly general assistant. Keep answers short.",
}

def route(query):
    label = llm(
        "Classify this query as exactly one word: billing, technical, or general.\n\n"
        f"Query: {query}",
        max_tokens=10,
    ).strip().lower()
    system = ROUTES.get(label, ROUTES["general"])  # fallback if label is unexpected
    print(f"[routed to: {label}]")
    return llm(query, system=system)

if __name__ == "__main__":
    print(route("I was charged twice this month"))
    print(route("My app crashes on startup"))