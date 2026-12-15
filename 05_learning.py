"""Step 5: a chatbot that learns from your corrections.

The loop: it answers, you check the answer, it saves your correction as a
lesson, and it reads its lessons before every later answer, even after you
close it.

Run it with:  python 05_learning.py
"""

import importlib
import json
import re
import urllib.error
from pathlib import Path

step3 = importlib.import_module("03_tools")  # tools
step4 = importlib.import_module("04_memory")  # remembered facts

LESSONS_FILE = Path(__file__).with_name("lessons.json")
MAX_LESSONS = 20  # too many would crowd out the question
ALL_TOOLS = step3.TOOL_DESCRIPTIONS


def load_lessons():
    if not LESSONS_FILE.exists():
        return []
    return json.loads(LESSONS_FILE.read_text(encoding="utf-8"))


def save_lessons(lessons):
    LESSONS_FILE.write_text(json.dumps(lessons, indent=2), encoding="utf-8")


def system_message(facts, lessons):
    """The instructions for the model: remembered facts, then lessons."""
    text = step4.system_message(facts)["content"]
    if lessons:
        text += "\n\nLessons from your earlier mistakes. Always follow them:\n"
        text += "\n".join(f"- {lesson}" for lesson in lessons[-MAX_LESSONS:])
    return {"role": "system", "content": text}


def pick_tools(question):
    """Offer only the tools the question seems to need.

    A small model tends to use any tool it is offered, needed or not.
    """
    text = question.lower()
    wanted = []
    if re.search(r"\d\s*(%|[-+*/x]|plus|minus|times|divided)", text):
        wanted.append("calculate")
    if re.search(r"\b(what time|what day|what date|today|current time|current date)\b", text):
        wanted.append("current_time")
    if re.search(r"\b(read|file)\b|\.(md|txt|py|json)\b", text):
        wanted.append("read_file")
    return [tool for tool in ALL_TOOLS if tool["function"]["name"] in wanted]


def reply_to(question, facts, lessons, history):
    """Answer one question and add the exchange to the chat history."""
    messages = [system_message(facts, lessons), *history]
    messages.append({"role": "user", "content": question})
    step3.TOOL_DESCRIPTIONS = pick_tools(question)
    answer = step3.answer(messages)
    history[:] = messages[1:]  # keep everything except the instructions
    return answer


def main():
    facts = step4.load_memory()
    lessons = load_lessons()
    history = []
    last = None  # (question, answer), so we know what "bad" refers to

    print(f"I remember {len(facts)} fact(s) and {len(lessons)} lesson(s).")
    print("After an answer, type:  bad <what was wrong>")
    print("Commands: lessons, unlearn <number>, remember <fact>, memory, forget <number>, quit")

    while True:
        line = input("\nYou: ").strip()
        word, _, rest = line.partition(" ")
        word, rest = word.lower(), rest.strip()

        try:
            if line.lower() == "quit":
                break
            elif not line or step4.handle_command(line, facts):
                continue
            elif word == "lessons" and not rest:
                for number, lesson in enumerate(lessons, start=1):
                    print(f"{number}. {lesson}")
                if not lessons:
                    print("No lessons yet.")
            elif word == "unlearn" and rest.isdecimal():
                number = int(rest)
                if 1 <= number <= len(lessons):
                    print(f"Unlearned: {lessons.pop(number - 1)}")
                    save_lessons(lessons)
                else:
                    print("There is no lesson with that number.")
            elif word == "bad" and rest:
                if last is None:
                    print("Ask me something first.")
                    continue
                question = last[0]
                lessons.append(rest)  # your words, exactly as typed
                save_lessons(lessons)
                print(f"Lesson saved: {rest}")

                # Try the same question again, without the wrong answer in view.
                history.clear()
                answer = reply_to(question, facts, lessons, history)
                last = (question, answer)
                print(f"\nAI (second try): {answer}")
            else:
                answer = reply_to(line, facts, lessons, history)
                last = (line, answer)
                print(f"\nAI: {answer}")
        except urllib.error.HTTPError as error:
            print(f"Ollama returned an error: {error.read().decode()}")
            break
        except urllib.error.URLError:
            print("Could not reach Ollama. Is it installed and running?")
            break


if __name__ == "__main__":
    main()
