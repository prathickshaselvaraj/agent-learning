from google.genai import types
from common import client, MODEL

multiply_fn = types.FunctionDeclaration(
    name="multiply",
    description="Multiply two numbers exactly.",
    parameters=types.Schema(
        type="OBJECT",
        properties={
            "a": types.Schema(type="NUMBER"),
            "b": types.Schema(type="NUMBER"),
        },
        required=["a", "b"],
    ),
)
TOOLS = [types.Tool(function_declarations=[multiply_fn])]

def run_tool(name, args):
    if name == "multiply":
        return args["a"] * args["b"]
    return f"Error: unknown tool {name}"

def autonomous_agent(task, max_steps=10):
    contents = [types.Content(role="user", parts=[types.Part(text=task)])]
    config = types.GenerateContentConfig(
        tools=TOOLS,
        max_output_tokens=1024,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
    )

    for step in range(max_steps):
        response = client.models.generate_content(
            model=MODEL, contents=contents, config=config
        )
        model_content = response.candidates[0].content
        contents.append(model_content)

        calls = [p.function_call for p in model_content.parts if p.function_call]
        if not calls:  # model is done
            return response.text

        # Run every tool the model requested and send results back
        result_parts = []
        for call in calls:
            args = dict(call.args)
            print(f"[step {step}] tool: {call.name} {args}")
            result = run_tool(call.name, args)
            result_parts.append(
                types.Part.from_function_response(
                    name=call.name, response={"result": result}
                )
            )
        contents.append(types.Content(role="user", parts=result_parts))

    return "Stopped: max steps reached."

if __name__ == "__main__":
    print(autonomous_agent("What is 37 times 519? Use the tool."))