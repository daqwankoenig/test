import re
import tkinter as tk


ANSWER_WORDS = {
    "TWO": ("two", "2", "pair", "both", "couple"),
    "PEOPLE": (
        "people",
        "person",
        "persons",
        "human",
        "humans",
        "someone",
        "somebody",
        "man",
    ),
    "NAMED": ("name", "named", "called", "naming", "proper noun"),
    "TEST": ("test",),
}
PHRASE_WORDS = ("TWO", "PEOPLE", "NAMED", "TEST")
TEST_PREREQUISITES = {"TWO", "PEOPLE", "NAMED"}

WARM_GUESSES = {
    "relationship / identity": (
        "relationship",
        "related",
        "relation",
        "relatives",
        "family",
        "friends",
        "friendship",
        "couple",
        "husband",
        "wife",
        "brother",
        "sister",
        "parent",
        "child",
        "twin",
        "twins",
    ),
    "action / process": (
        "action",
        "process",
        "activity",
        "happening",
        "event",
        "doing",
        "done",
        "happening to",
        "performed",
        "performing",
        "procedure",
        "bother",
    ),
}


def normalize_guess(text):
    return re.sub(r"[^\w\s]", " ", text.lower()).split()


def contains_words(words, phrase):
    phrase_words = normalize_guess(phrase)
    phrase_length = len(phrase_words)
    return any(
        words[index : index + phrase_length] == phrase_words
        for index in range(len(words) - phrase_length + 1)
    )


def matching_answer_words(words):
    return [
        answer_word
        for answer_word, equivalents in ANSWER_WORDS.items()
        if any(contains_words(words, equivalent) for equivalent in equivalents)
    ]


def is_warm_guess(words):
    return any(
        contains_words(words, idea)
        for category in WARM_GUESSES.values()
        for idea in category
    )


def render_hidden_phrase(revealed_words):
    displayed_words = [
        word if word in revealed_words else "_" * len(word)
        for word in PHRASE_WORDS
    ]
    return "   ".join(displayed_words)


def main():
    root = tk.Tk()
    root.title("test")
    root.geometry("440x320")
    root.resizable(False, False)

    content = tk.Frame(root, padx=20, pady=18)
    content.pack(fill="both", expand=True)

    tk.Label(
        content,
        text="testtestedtestingtest",
        font=("TkFixedFont", 20, "bold"),
    ).pack(pady=(8, 6))
    tk.Label(content, text="Do you understand?").pack(pady=6)

    revealed_words = set()
    phrase_display = tk.Label(
        content,
        text=render_hidden_phrase(revealed_words),
        font=("TkFixedFont", 20, "bold"),
    )
    phrase_display.pack(pady=8)

    guess_entry = tk.Entry(content, width=48)
    guess_entry.pack(pady=6)

    feedback = tk.Label(content, text="")
    feedback.pack(pady=4)
    solution_display = tk.Label(
        content,
        text="",
        font=("TkDefaultFont", 14, "bold"),
    )
    punchline = tk.Label(
        content,
        text="",
        wraplength=500,
    )
    play_again_button = tk.Button(content, text="Play Again")
    feedback_clear_id = None
    game_won = False

    def clear_guess_feedback():
        nonlocal feedback_clear_id
        feedback.config(text="")
        feedback_clear_id = None

    def show_guess_feedback(message):
        nonlocal feedback_clear_id
        if feedback_clear_id is not None:
            root.after_cancel(feedback_clear_id)
        feedback.config(text=message)
        feedback_clear_id = root.after(2000, clear_guess_feedback)

    def submit_guess(event=None):
        nonlocal feedback_clear_id, game_won
        words = normalize_guess(guess_entry.get())
        matching_words = matching_answer_words(words)
        if "TEST" in matching_words:
            possible_discoveries = revealed_words | set(matching_words)
            if not TEST_PREREQUISITES.issubset(possible_discoveries):
                matching_words.remove("TEST")

        previously_revealed = set(revealed_words)
        revealed_words.update(matching_words)

        newly_revealed = revealed_words - previously_revealed
        phrase_display.config(text=render_hidden_phrase(revealed_words))

        if newly_revealed:
            message = "That fits."
        elif matching_words:
            message = "You already found that."
        elif is_warm_guess(words):
            message = "You’re getting warmer."
        else:
            message = "Try again."

        show_guess_feedback(message)
        guess_entry.delete(0, tk.END)

        if set(PHRASE_WORDS).issubset(revealed_words) and not game_won:
            game_won = True
            phrase_display.config(text="TWO PEOPLE NAMED TEST")
            if feedback_clear_id is not None:
                root.after_cancel(feedback_clear_id)
                feedback_clear_id = None
            feedback.config(text="")
            guess_entry.config(state=tk.DISABLED)
            guess_entry.pack_forget()
            feedback.pack_forget()
            solution_display.config(text="Test tested testing Test.")
            solution_display.pack(pady=(12, 4))
            punchline.config(
                text="That’s it. That’s the whole game. You passed the test."
            )
            punchline.pack(pady=4)
            play_again_button.pack(pady=(4, 0))
        else:
            guess_entry.focus_set()

    def reset_game():
        nonlocal feedback_clear_id, game_won
        if feedback_clear_id is not None:
            root.after_cancel(feedback_clear_id)
            feedback_clear_id = None

        revealed_words.clear()
        game_won = False
        phrase_display.config(text=render_hidden_phrase(revealed_words))
        feedback.config(text="")
        solution_display.config(text="")
        punchline.config(text="")
        solution_display.pack_forget()
        punchline.pack_forget()
        play_again_button.pack_forget()
        guess_entry.config(state=tk.NORMAL)
        guess_entry.delete(0, tk.END)
        guess_entry.pack(pady=6)
        feedback.pack(pady=4)
        guess_entry.focus_set()

    play_again_button.config(command=reset_game)
    guess_entry.bind("<Return>", submit_guess)
    guess_entry.focus_set()
    root.mainloop()


if __name__ == "__main__":
    main()
