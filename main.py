import ctypes
import re
import sys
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

THEMES = {
    "Light": {
        "background": "#F5F7FA",
        "rail": "#E9EDF3",
        "entry": "#FFFFFF",
        "text": "#172033",
        "secondary": "#5D6677",
        "accent": "#2457B3",
        "focus": "#2457B3",
        "border": "#C9D1DC",
        "feedback": "#17633A",
        "button_text": "#FFFFFF",
    },
    "Dark": {
        "background": "#171A21",
        "rail": "#20242D",
        "entry": "#242833",
        "text": "#F3F5F7",
        "secondary": "#B9C0CC",
        "accent": "#79A7FF",
        "focus": "#A8C6FF",
        "border": "#505766",
        "feedback": "#75D7A0",
        "button_text": "#111827",
    },
    "Terminal": {
        "background": "#000000",
        "rail": "#000000",
        "entry": "#000000",
        "text": "#39FF6A",
        "secondary": "#20C840",
        "accent": "#00CC44",
        "focus": "#96FFAE",
        "border": "#008F2D",
        "feedback": "#55FF77",
        "button_text": "#000000",
    },
}

DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35
DWMWA_TEXT_COLOR = 36


def enable_windows_dpi_awareness():
    if sys.platform != "win32":
        return

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    try:
        set_process_dpi_awareness_context = (
            user32.SetProcessDpiAwarenessContext
        )
    except AttributeError:
        set_process_dpi_aware = user32.SetProcessDPIAware
        set_process_dpi_aware.restype = ctypes.c_bool
        if set_process_dpi_aware() or user32.IsProcessDPIAware():
            return
        raise ctypes.WinError(ctypes.get_last_error())

    set_process_dpi_awareness_context.argtypes = (ctypes.c_void_p,)
    set_process_dpi_awareness_context.restype = ctypes.c_bool
    per_monitor_aware_v2 = ctypes.c_void_p(-4)
    if set_process_dpi_awareness_context(per_monitor_aware_v2):
        return

    error = ctypes.get_last_error()
    if error == 5 and user32.IsProcessDPIAware():
        return
    raise ctypes.WinError(error)


def apply_windows_titlebar(root, palette):
    if sys.platform != "win32" or sys.getwindowsversion().build < 22000:
        return

    hwnd = ctypes.WinDLL("user32").GetParent
    hwnd.argtypes = (ctypes.c_void_p,)
    hwnd.restype = ctypes.c_void_p
    window_handle = hwnd(ctypes.c_void_p(root.winfo_id()))
    if not window_handle:
        raise OSError("Could not find the native Tk window handle")

    dwm_set_window_attribute = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
    dwm_set_window_attribute.argtypes = (
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_uint,
    )
    dwm_set_window_attribute.restype = ctypes.c_long

    attributes = (
        (DWMWA_BORDER_COLOR, palette["border"]),
        (DWMWA_CAPTION_COLOR, palette["background"]),
        (DWMWA_TEXT_COLOR, palette["text"]),
    )
    for attribute, color in attributes:
        red, green, blue = (
            int(color[index : index + 2], 16) for index in (1, 3, 5)
        )
        color_ref = ctypes.c_uint32(red | green << 8 | blue << 16)
        result = dwm_set_window_attribute(
            window_handle,
            attribute,
            ctypes.byref(color_ref),
            ctypes.sizeof(color_ref),
        )
        if result != 0:
            raise OSError(
                f"DwmSetWindowAttribute failed with HRESULT "
                f"0x{result & 0xFFFFFFFF:08X}"
            )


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


def matching_available_answer_words(words, revealed_words):
    matching_words = matching_answer_words(words)
    if "TEST" in matching_words:
        possible_discoveries = revealed_words | set(matching_words)
        if not TEST_PREREQUISITES.issubset(possible_discoveries):
            matching_words.remove("TEST")
    return matching_words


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
    enable_windows_dpi_awareness()
    dpi_scale = 1.0
    if sys.platform == "win32":
        get_dpi_for_system = ctypes.WinDLL("user32").GetDpiForSystem
        get_dpi_for_system.restype = ctypes.c_uint
        dpi_scale = get_dpi_for_system() / 96

    def scale_pixels(value):
        return round(value * dpi_scale)

    root = tk.Tk()
    root.title("test")
    root.geometry(f"{scale_pixels(440)}x{scale_pixels(320)}")
    root.resizable(False, False)
    root.configure(bg=THEMES["Light"]["background"])

    layout = tk.Frame(root, bg=THEMES["Light"]["background"])
    layout.pack(fill="both", expand=True)

    sidebar = tk.Frame(
        layout,
        width=scale_pixels(92),
        bg=THEMES["Light"]["rail"],
    )
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    content = tk.Frame(
        layout,
        padx=scale_pixels(6),
        pady=scale_pixels(8),
        bg=THEMES["Light"]["background"],
    )
    content.pack(side="left", fill="both", expand=True)

    selected_theme = "Light"
    theme_button = tk.Button(
        sidebar,
        takefocus=True,
        highlightthickness=scale_pixels(2),
        relief=tk.RAISED,
        bd=scale_pixels(1),
    )
    theme_button.pack(padx=scale_pixels(4), pady=scale_pixels(8))
    theme_button_focused = False
    theme_tooltip_label = tk.Label(
        sidebar,
        wraplength=scale_pixels(80),
        justify="center",
    )

    def create_theme_icon(palette):
        size = scale_pixels(24)
        image = tk.PhotoImage(master=root, width=size, height=size)
        image.put(palette["rail"], to=(0, 0, size, size))

        for y in range(size):
            for x in range(size):
                logical_x = x / dpi_scale
                logical_y = y / dpi_scale
                distance = (logical_x - 12) ** 2 + (logical_y - 12) ** 2
                if 25 <= distance <= 36:
                    image.put(palette["text"], to=(x, y))
                elif distance < 25 and logical_x < 12:
                    image.put(palette["accent"], to=(x, y))

        rays = (
            (11, 1), (12, 1), (11, 2), (12, 2),
            (11, 21), (12, 21), (11, 22), (12, 22),
            (1, 11), (2, 11), (1, 12), (2, 12),
            (21, 11), (22, 11), (21, 12), (22, 12),
            (4, 4), (5, 5), (19, 19), (20, 20),
            (19, 5), (20, 4), (4, 20), (5, 19),
        )
        for x, y in rays:
            image.put(
                palette["text"],
                to=(scale_pixels(x), scale_pixels(y)),
            )
        return image

    theme_icons = {
        name: create_theme_icon(palette)
        for name, palette in THEMES.items()
    }

    def hide_theme_tooltip(event=None):
        theme_tooltip_label.place_forget()

    def show_theme_tooltip(event=None):
        palette = THEMES[selected_theme]
        theme_tooltip_label.configure(
            text=f"Cycle themes; current theme: {selected_theme}.",
            bg=palette["text"],
            fg=palette["background"],
            padx=scale_pixels(6),
            pady=scale_pixels(3),
        )
        theme_tooltip_label.place(
            x=scale_pixels(4),
            y=theme_button.winfo_y()
            + theme_button.winfo_height()
            + scale_pixels(4),
            width=scale_pixels(84),
        )

    def focus_theme_button(event=None):
        nonlocal theme_button_focused
        theme_button_focused = True
        theme_button.configure(relief=tk.SUNKEN, bd=scale_pixels(3))
        show_theme_tooltip()

    def blur_theme_button(event=None):
        nonlocal theme_button_focused
        theme_button_focused = False
        theme_button.configure(relief=tk.RAISED, bd=scale_pixels(1))
        hide_theme_tooltip()

    def leave_theme_button(event=None):
        if not theme_button_focused:
            hide_theme_tooltip()

    theme_button.bind("<Enter>", show_theme_tooltip)
    theme_button.bind("<Leave>", leave_theme_button)
    theme_button.bind("<FocusIn>", focus_theme_button)
    theme_button.bind("<FocusOut>", blur_theme_button)

    def apply_theme():
        palette = THEMES[selected_theme]
        root.configure(bg=palette["background"])
        layout.configure(bg=palette["background"])
        sidebar.configure(bg=palette["rail"])
        content.configure(bg=palette["background"])
        puzzle_display.configure(
            bg=palette["background"],
            fg=palette["text"],
        )
        instruction.configure(
            bg=palette["background"],
            fg=palette["secondary"],
        )
        phrase_display.configure(
            bg=palette["background"],
            fg=palette["text"],
        )
        guess_entry.configure(
            bg=palette["entry"],
            fg=palette["text"],
            insertbackground=palette["text"],
            selectbackground=palette["accent"],
            selectforeground=palette["button_text"],
            highlightbackground=palette["border"],
            highlightcolor=palette["focus"],
        )
        feedback.configure(
            bg=palette["background"],
            fg=palette["feedback"],
        )
        punchline.configure(
            bg=palette["background"],
            fg=palette["text"],
        )
        theme_button.configure(
            image=theme_icons[selected_theme],
            bg=palette["rail"],
            fg=palette["text"],
            activebackground=palette["border"],
            activeforeground=palette["text"],
            highlightbackground=palette["border"],
            highlightcolor=palette["focus"],
        )
        theme_button.image = theme_icons[selected_theme]
        play_again_button.configure(
            bg=palette["accent"],
            fg=palette["button_text"],
            activebackground=palette["focus"],
            activeforeground=palette["button_text"],
            highlightbackground=palette["border"],
            highlightcolor=palette["focus"],
        )
        if root.winfo_ismapped():
            apply_windows_titlebar(root, palette)
        if theme_tooltip_label.winfo_manager() == "place":
            theme_tooltip_label.configure(
                text=f"Cycle themes; current theme: {selected_theme}.",
                bg=palette["text"],
                fg=palette["background"],
            )

    def cycle_theme():
        nonlocal selected_theme
        theme_names = tuple(THEMES)
        current_index = theme_names.index(selected_theme)
        selected_theme = theme_names[(current_index + 1) % len(theme_names)]
        apply_theme()

    def apply_titlebar_on_map(event):
        if event.widget is root:
            apply_windows_titlebar(root, THEMES[selected_theme])

    root.bind("<Map>", apply_titlebar_on_map, add="+")
    theme_button.configure(command=cycle_theme)

    puzzle_display = tk.Label(
        content,
        text="testtestedtestingtest",
        font=("TkFixedFont", 16, "bold"),
        wraplength=scale_pixels(324),
        justify="center",
    )
    puzzle_display.pack(
        pady=(scale_pixels(4), scale_pixels(3)),
    )
    instruction = tk.Label(content, text="Do you understand?")
    instruction.pack(pady=scale_pixels(3))

    revealed_words = set()
    phrase_display = tk.Label(
        content,
        text=render_hidden_phrase(revealed_words),
        font=("TkFixedFont", 16, "bold"),
        wraplength=scale_pixels(324),
        justify="center",
    )
    phrase_display.pack(pady=scale_pixels(5))

    guess_entry = tk.Entry(
        content,
        width=32,
        highlightthickness=scale_pixels(2),
    )
    guess_entry.pack(pady=scale_pixels(4))

    feedback = tk.Label(content, text="")
    feedback.pack(pady=scale_pixels(2))
    punchline = tk.Label(
        content,
        text="",
        wraplength=scale_pixels(408),
        justify="center",
    )
    play_again_button = tk.Button(
        content,
        text="Play Again",
        takefocus=True,
        highlightthickness=scale_pixels(2),
    )
    apply_theme()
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
        matching_words = matching_available_answer_words(words, revealed_words)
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
            puzzle_display.config(text="Test tested testing Test.")
            phrase_display.config(text="TWO PEOPLE NAMED TEST")
            if feedback_clear_id is not None:
                root.after_cancel(feedback_clear_id)
                feedback_clear_id = None
            feedback.config(text="")
            guess_entry.config(state=tk.DISABLED)
            guess_entry.pack_forget()
            feedback.pack_forget()
            sidebar.pack_forget()
            puzzle_display.configure(wraplength=scale_pixels(408))
            phrase_display.configure(wraplength=scale_pixels(408))
            punchline.config(
                text="That’s it. That’s the whole game. You passed the test."
            )
            punchline.pack(pady=scale_pixels(4))
            play_again_button.pack(
                pady=(scale_pixels(4), 0),
            )
        else:
            guess_entry.focus_set()

    def reset_game():
        nonlocal feedback_clear_id, game_won
        if feedback_clear_id is not None:
            root.after_cancel(feedback_clear_id)
            feedback_clear_id = None

        revealed_words.clear()
        game_won = False
        sidebar.pack(side="left", fill="y", before=content)
        puzzle_display.config(text="testtestedtestingtest")
        puzzle_display.configure(wraplength=scale_pixels(324))
        phrase_display.config(text=render_hidden_phrase(revealed_words))
        phrase_display.configure(wraplength=scale_pixels(324))
        feedback.config(text="")
        punchline.config(text="")
        punchline.pack_forget()
        play_again_button.pack_forget()
        guess_entry.config(state=tk.NORMAL)
        guess_entry.delete(0, tk.END)
        guess_entry.pack(pady=scale_pixels(4))
        feedback.pack(pady=scale_pixels(2))
        apply_theme()
        guess_entry.focus_set()

    play_again_button.config(command=reset_game)
    guess_entry.bind("<Return>", submit_guess)
    root.after_idle(guess_entry.focus_set)
    root.mainloop()


if __name__ == "__main__":
    main()
