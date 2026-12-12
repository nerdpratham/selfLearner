"""Step 1: variables, functions, loops and files.

Run it with:  python 01_basics.py
"""

from pathlib import Path

# A variable is a name for a value.
agent_name = "selfLearner"
lessons = ["read the question carefully", "check the answer before replying"]

# The notes file is kept next to this script.
NOTES_FILE = Path(__file__).with_name("notes.txt")


def greet(name):
    """A function is a reusable block of code. This one returns a greeting."""
    return f"Hello, I am {name}."


def save_notes(notes, path):
    """Write one note per line to a file."""
    path.write_text("\n".join(notes) + "\n", encoding="utf-8")


def load_notes(path):
    """Read the file back into a list."""
    return path.read_text(encoding="utf-8").splitlines()


def main():
    print(greet(agent_name))

    save_notes(lessons, NOTES_FILE)

    # A loop repeats the same code for every item in a list.
    for number, note in enumerate(load_notes(NOTES_FILE), start=1):
        print(f"Lesson {number}: {note}")


# Run main() only when this file is started directly.
if __name__ == "__main__":
    main()
