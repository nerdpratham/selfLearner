"""Step 2: send a question to an AI model and print the answer.

The model runs on your own computer with Ollama (https://ollama.com).
Run it with:  python 02_chatbot.py
"""

import json
import urllib.error
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"


def ask(messages):
    """Send the conversation to the model and return its reply."""
    body = json.dumps({"model": MODEL, "messages": messages, "stream": False})
    request = urllib.request.Request(
        OLLAMA_URL,
        data=body.encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)["message"]["content"]


def main():
    print("Ask me anything. Type 'quit' to stop.")
    # The model remembers nothing by itself, so we send the whole chat each time.
    messages = []

    while True:
        question = input("\nYou: ").strip()
        if question.lower() == "quit":
            break
        if not question:
            continue

        messages.append({"role": "user", "content": question})

        try:
            answer = ask(messages)
        except urllib.error.HTTPError as error:
            print(f"Ollama returned an error: {error.read().decode()}")
            print(f"If the model is missing, run:  ollama pull {MODEL}")
            break
        except urllib.error.URLError:
            print("Could not reach Ollama. Is it installed and running?")
            break

        messages.append({"role": "assistant", "content": answer})
        print(f"\nAI: {answer}")


if __name__ == "__main__":
    main()
