"""Step 4: a chatbot that remembers facts after you close it.

The model itself remembers nothing. We save facts in a file and put them into
the instructions that are sent to the model with every conversation.

Run it with:  python 04_memory.py
"""

import importlib
import json
import urllib.error
from pathlib import Path

# Reuse the tools from step 3. (A file name starting with a number cannot be
# used with a plain "import" line, so we load it this way.)
step3 = importlib.import_module("03_tools")

MEMORY_FILE = Path(__file__).with_name("memory.json")


def load_memory():
    """Return the saved facts, or an empty list the first time."""
    if not MEMORY_FILE.exists():
        return []
    return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))


def save_memory(facts):
    MEMORY_FILE.write_text(json.dumps(facts, indent=2), encoding="utf-8")


def system_message(facts):
    """Build the instructions for the model, including what we remember."""
    text = step3.SYSTEM_PROMPT
    if facts:
        text += (
            "\n\nThe user asked you to remember these facts. Use them when they help. "
            "They are already known to you, so no tool is needed to look them up:\n"
        )
        text += "\n".join(f"- {fact}" for fact in facts)
    return {"role": "system", "content": text}


def handle_command(line, facts):
    """Deal with remember, memory and forget. Return False for anything else."""
    word, _, rest = line.partition(" ")
    word = word.lower()
    rest = rest.strip()

    if word == "remember" and rest:
        facts.append(rest)
        save_memory(facts)
        print("Saved.")
    elif word == "memory" and not rest:
        for number, fact in enumerate(facts, start=1):
            print(f"{number}. {fact}")
        if not facts:
            print("Nothing saved yet.")
    elif word == "forget" and rest.isdecimal():
        number = int(rest)
        if 1 <= number <= len(facts):
            print(f"Forgot: {facts.pop(number - 1)}")
            save_memory(facts)
        else:
            print("There is no fact with that number.")
    else:
        return False
    return True


def main():
    facts = load_memory()
    print(f"I remember {len(facts)} fact(s).")
    print("Commands: remember <fact>, memory, forget <number>, quit")
    messages = [system_message(facts)]

    while True:
        question = input("\nYou: ").strip()
        if question.lower() == "quit":
            break
        if not question:
            continue
        if handle_command(question, facts):
            messages[0] = system_message(facts)  # apply the change right away
            continue

        messages.append({"role": "user", "content": question})

        try:
            print(f"\nAI: {step3.answer(messages)}")
        except urllib.error.HTTPError as error:
            print(f"Ollama returned an error: {error.read().decode()}")
            break
        except urllib.error.URLError:
            print("Could not reach Ollama. Is it installed and running?")
            break


if __name__ == "__main__":
    main()
