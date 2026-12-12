"""Step 3: a chatbot that can use tools.

The model cannot run code itself. It asks for a tool by name, this program
runs it, and the result is sent back so the model can write its answer.

Run it with:  python 03_tools.py
"""

import ast
import json
import operator
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"
PROJECT_FOLDER = Path(__file__).resolve().parent
SYSTEM_PROMPT = (
    "You are a helpful assistant. Use a tool only when the question needs it: "
    "calculate for arithmetic, current_time for the date or time, and read_file "
    "for the contents of a file. Otherwise answer directly."
)


# ---------- The tools: ordinary Python functions that return text ----------

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def evaluate(node):
    """Work out one part of a sum. Anything that is not arithmetic is refused."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.left), evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.operand))
    raise ValueError("only numbers and + - * / % are allowed")


def calculate(expression):
    # Python's eval() would run any code the model sent, so we do not use it.
    return str(evaluate(ast.parse(expression, mode="eval").body))


def current_time():
    return datetime.now().strftime("%A %d %B %Y, %H:%M")


def read_file(name):
    path = (PROJECT_FOLDER / name).resolve()
    # Safety: only files inside this folder, and no hidden files such as .env
    if not path.is_relative_to(PROJECT_FOLDER):
        return "Refused: that file is outside the project folder."
    if any(part.startswith(".") for part in path.relative_to(PROJECT_FOLDER).parts):
        return "Refused: hidden files cannot be read."
    return path.read_text(encoding="utf-8")[:4000]


# ---------- Descriptions that tell the model which tools exist ----------


def describe(name, description, parameters):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {
                    key: {"type": "string", "description": text}
                    for key, text in parameters.items()
                },
                "required": list(parameters),
            },
        },
    }


TOOLS = {"calculate": calculate, "current_time": current_time, "read_file": read_file}
TOOL_DESCRIPTIONS = [
    describe("calculate", "Work out an arithmetic sum.", {"expression": "Numbers joined by + - * / %, with brackets if needed"}),
    describe("current_time", "Get today's date and the current time.", {}),
    describe("read_file", "Read a text file in the project folder.", {"name": "For example README.md"}),
]


def run_tool(name, arguments):
    """Run the tool the model asked for. Errors go back to the model as text."""
    if name not in TOOLS:
        return f"There is no tool called {name}."
    try:
        return TOOLS[name](**arguments)
    except Exception as error:
        return f"The tool failed: {error}"


# ---------- Talking to the model ----------


def ask(messages):
    body = json.dumps(
        {"model": MODEL, "messages": messages, "tools": TOOL_DESCRIPTIONS, "stream": False}
    )
    request = urllib.request.Request(
        OLLAMA_URL,
        data=body.encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)["message"]


def answer(messages):
    """Keep running the tools the model asks for until it replies in words."""
    for _ in range(5):  # a limit, so it cannot loop forever
        reply = ask(messages)
        messages.append(reply)
        calls = reply.get("tool_calls")
        if not calls:
            return reply["content"]

        for call in calls:
            name = call["function"]["name"]
            arguments = call["function"]["arguments"]
            print(f"  [using {name} {arguments}]")
            messages.append(
                {"role": "tool", "tool_name": name, "content": run_tool(name, arguments)}
            )
    return "I used too many tools without reaching an answer."


def main():
    print("Ask me anything. Type 'quit' to stop.")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        question = input("\nYou: ").strip()
        if question.lower() == "quit":
            break
        if not question:
            continue

        messages.append({"role": "user", "content": question})

        try:
            print(f"\nAI: {answer(messages)}")
        except urllib.error.HTTPError as error:
            print(f"Ollama returned an error: {error.read().decode()}")
            break
        except urllib.error.URLError:
            print("Could not reach Ollama. Is it installed and running?")
            break


if __name__ == "__main__":
    main()
