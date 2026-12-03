import ctypes
import logging
import re
import sys

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import (
    QAccessible,
    QAccessibleAnnouncementEvent,
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


logger = logging.getLogger(__name__)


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
SPOKEN_ANSWER_WORDS = {
    "TWO": "two",
    "PEOPLE": "people",
    "NAMED": "named",
    "TEST": "Test",
}
SPOKEN_COUNTS = {2: "Two", 3: "Three", 4: "Four"}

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
DWMWA_COLOR_DEFAULT = 0xFFFFFFFF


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
    _set_windows_titlebar_attributes(
        root,
        (
            (DWMWA_BORDER_COLOR, palette["border"]),
            (DWMWA_CAPTION_COLOR, palette["background"]),
            (DWMWA_TEXT_COLOR, palette["text"]),
        ),
    )


def restore_native_windows_titlebar(root):
    errors = []
    for attribute in (
        DWMWA_BORDER_COLOR,
        DWMWA_CAPTION_COLOR,
        DWMWA_TEXT_COLOR,
    ):
        try:
            _set_windows_titlebar_attributes(root, ((attribute, None),))
        except (AttributeError, OSError, RuntimeError, ctypes.ArgumentError) as error:
            errors.append(error)
    if errors:
        raise OSError("Could not restore every native title-bar color") from errors[0]


def apply_windows_titlebar_safely(root, palette):
    try:
        apply_windows_titlebar(root, palette)
    except (AttributeError, OSError, RuntimeError, ctypes.ArgumentError) as error:
        logger.warning(
            "Windows title-bar styling failed; restoring native colors: %s",
            error,
        )
        try:
            restore_native_windows_titlebar(root)
        except (
            AttributeError,
            OSError,
            RuntimeError,
            ctypes.ArgumentError,
        ) as reset_error:
            logger.warning(
                "Could not restore native Windows title-bar colors: %s",
                reset_error,
            )


def _set_windows_titlebar_attributes(root, attributes):
    if sys.platform != "win32" or sys.getwindowsversion().build < 22000:
        return

    window_handle = ctypes.c_void_p(int(root.winId()))
    if not window_handle:
        raise OSError("Could not find the native Qt window handle")

    dwm_set_window_attribute = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
    dwm_set_window_attribute.argtypes = (
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_uint,
    )
    dwm_set_window_attribute.restype = ctypes.c_long

    for attribute, color in attributes:
        if color is None:
            color_value = DWMWA_COLOR_DEFAULT
        else:
            red, green, blue = (
                int(color[index : index + 2], 16) for index in (1, 3, 5)
            )
            color_value = red | green << 8 | blue << 16
        color_ref = ctypes.c_uint32(color_value)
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


def spoken_word_list(words):
    spoken_words = [SPOKEN_ANSWER_WORDS[word] for word in words]
    if len(spoken_words) == 1:
        return spoken_words[0]
    if len(spoken_words) == 2:
        return f"{spoken_words[0]} and {spoken_words[1]}"
    return f"{', '.join(spoken_words[:-1])}, and {spoken_words[-1]}"


def describe_answer_progress(revealed_words):
    words = [word for word in PHRASE_WORDS if word in revealed_words]
    count = len(words)
    if count == 0:
        return "No answer words have been revealed yet."
    if count == 1:
        return f"One answer word has been revealed: {spoken_word_list(words)}."
    return (
        f"{SPOKEN_COUNTS[count]} answer words have been revealed: "
        f"{spoken_word_list(words)}."
    )


def create_theme_icon(palette):
    pixmap = QPixmap(24, 24)
    pixmap.fill(QColor(palette["rail"]))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(palette["text"]), 1.5))
    painter.drawEllipse(3, 3, 18, 18)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(palette["accent"]))
    painter.drawPie(3, 3, 18, 18, 90 * 16, 180 * 16)
    painter.end()
    return QIcon(pixmap)


class GameWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("test")
        self.setAccessibleName("test word puzzle")
        self.setAccessibleDescription(
            "A word puzzle about two people named Test."
        )
        self.setFixedSize(440, 320)

        self.selected_theme = "Light"
        self.revealed_words = set()
        self.game_won = False
        self.initial_announcement_sent = False

        self._create_widgets()
        self._create_layout()
        self._connect_signals()
        self.apply_theme()

        self.feedback_timer = QTimer(self)
        self.feedback_timer.setSingleShot(True)
        self.feedback_timer.timeout.connect(self.clear_feedback)

    def _create_widgets(self):
        self.central_widget = QWidget(self)
        self.central_widget.setObjectName("centralWidget")
        self.setCentralWidget(self.central_widget)

        self.sidebar = QFrame(self.central_widget)
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(92)

        self.theme_button = QPushButton(self.sidebar)
        self.theme_button.setObjectName("themeButton")
        self.theme_button.setAccessibleDescription(
            "Activate to switch to the next theme."
        )
        self.theme_button.setToolTip(
            "Cycle themes; current theme: Light."
        )
        self.theme_button.setIconSize(QSize(24, 24))
        self.theme_button.setFixedSize(40, 40)
        self.theme_button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.content = QWidget(self.central_widget)
        self.content.setObjectName("contentArea")

        self.puzzle_label = QLabel("testtestedtestingtest", self.content)
        self.puzzle_label.setObjectName("puzzleDisplay")
        self.puzzle_label.setWordWrap(True)
        self.puzzle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        puzzle_font = QFontDatabase.systemFont(
            QFontDatabase.SystemFont.FixedFont
        )
        puzzle_font.setPointSize(16)
        puzzle_font.setBold(True)
        self.puzzle_label.setFont(puzzle_font)
        self.puzzle_label.setAccessibleName(
            "The puzzle is test, tested, testing, test."
        )
        self.puzzle_label.setAccessibleDescription(
            "The displayed text is written without spaces."
        )

        self.instruction = QLabel("Do you understand?", self.content)
        self.instruction.setObjectName("instruction")
        self.instruction.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.instruction.setAccessibleName("Do you understand?")
        self.instruction.setAccessibleDescription(
            "Enter a guess to explain what the puzzle means."
        )

        self.phrase_label = QLabel(
            render_hidden_phrase(self.revealed_words), self.content
        )
        self.phrase_label.setObjectName("phraseDisplay")
        self.phrase_label.setWordWrap(True)
        self.phrase_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        phrase_font = QFont(puzzle_font)
        phrase_font.setPointSize(15)
        self.phrase_label.setFont(phrase_font)
        self.update_phrase_accessible_name()

        self.guess_entry = QLineEdit(self.content)
        self.guess_entry.setObjectName("guessEntry")
        self.guess_entry.setAccessibleName("Your guess")
        self.guess_entry.setAccessibleDescription(
            "Enter a guess and press Enter to submit it."
        )
        self.guess_entry.setFixedWidth(280)
        self.guess_entry.setMaxLength(200)
        self.guess_entry.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.feedback_label = QLabel("", self.content)
        self.feedback_label.setObjectName("feedback")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback_label.setAccessibleDescription(
            "Feedback appears here after you submit a guess."
        )

        self.punchline = QLabel("", self.content)
        self.punchline.setObjectName("punchline")
        self.punchline.setWordWrap(True)
        self.punchline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.punchline.hide()

        self.play_again_button = QPushButton("Play Again", self.content)
        self.play_again_button.setObjectName("playAgainButton")
        self.play_again_button.setAccessibleName("Play Again")
        self.play_again_button.setAccessibleDescription(
            "Start a new game and clear all discoveries."
        )
        self.play_again_button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.play_again_button.hide()

    def _create_layout(self):
        outer_layout = QHBoxLayout(self.central_widget)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(4, 8, 4, 8)
        sidebar_layout.addWidget(
            self.theme_button, alignment=Qt.AlignmentFlag.AlignHCenter
        )
        sidebar_layout.addStretch(1)

        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(6, 8, 6, 8)
        content_layout.setSpacing(4)
        content_layout.addWidget(self.puzzle_label)
        content_layout.addWidget(self.instruction)
        content_layout.addWidget(self.phrase_label)
        content_layout.addWidget(
            self.guess_entry, alignment=Qt.AlignmentFlag.AlignHCenter
        )
        content_layout.addWidget(self.feedback_label)
        content_layout.addWidget(self.punchline)
        content_layout.addWidget(
            self.play_again_button, alignment=Qt.AlignmentFlag.AlignHCenter
        )
        content_layout.addStretch(1)

        outer_layout.addWidget(self.sidebar)
        outer_layout.addWidget(self.content, 1)
        QWidget.setTabOrder(self.theme_button, self.guess_entry)
        QWidget.setTabOrder(self.guess_entry, self.play_again_button)

    def _connect_signals(self):
        self.theme_button.clicked.connect(self.cycle_theme)
        self.guess_entry.returnPressed.connect(self.submit_guess)
        self.play_again_button.clicked.connect(self.reset_game)

    def apply_theme(self):
        palette = THEMES[self.selected_theme]
        self.setStyleSheet(
            f"""
            QMainWindow, QWidget#centralWidget, QWidget#contentArea {{
                background-color: {palette["background"]};
                color: {palette["text"]};
            }}
            QFrame#sidebar {{
                background-color: {palette["rail"]};
            }}
            QLabel {{
                color: {palette["text"]};
            }}
            QLabel#instruction {{
                color: {palette["secondary"]};
            }}
            QLabel#feedback {{
                color: {palette["feedback"]};
            }}
            QLineEdit {{
                background-color: {palette["entry"]};
                color: {palette["text"]};
                border: 2px solid {palette["border"]};
                selection-background-color: {palette["accent"]};
                selection-color: {palette["button_text"]};
                padding: 3px;
            }}
            QLineEdit:focus {{
                border: 2px solid {palette["focus"]};
            }}
            QPushButton {{
                background-color: {palette["accent"]};
                color: {palette["button_text"]};
                border: 2px solid {palette["border"]};
                padding: 5px 10px;
            }}
            QPushButton:focus {{
                border: 3px solid {palette["focus"]};
            }}
            QPushButton#themeButton {{
                background-color: {palette["rail"]};
                padding: 2px;
            }}
            QPushButton#themeButton:hover {{
                background-color: {palette["border"]};
            }}
            """
        )
        self.theme_button.setIcon(create_theme_icon(palette))
        accessible_name = (
            f"Cycle themes. Current theme: {self.selected_theme}."
        )
        self.theme_button.setAccessibleName(accessible_name)
        self.theme_button.setToolTip(accessible_name)
        if self.isVisible():
            apply_windows_titlebar_safely(self, palette)

    def cycle_theme(self):
        theme_names = tuple(THEMES)
        current_index = theme_names.index(self.selected_theme)
        self.selected_theme = theme_names[(current_index + 1) % len(theme_names)]
        self.apply_theme()
        self.announce(f"The theme changed to {self.selected_theme}.")

    def update_phrase_accessible_name(self):
        if self.game_won:
            self.phrase_label.setAccessibleName(
                "The answer is two people named Test."
            )
            self.phrase_label.setAccessibleDescription(
                "All four answer words have been revealed."
            )
        else:
            self.phrase_label.setAccessibleName(
                describe_answer_progress(self.revealed_words)
            )
            self.phrase_label.setAccessibleDescription(
                "This area describes which answer words have been revealed."
            )

    def set_puzzle_text(self, text):
        self.puzzle_label.setText(text)
        if self.game_won:
            self.puzzle_label.setAccessibleName(
                "The resolved sentence is Test tested testing Test."
            )
            self.puzzle_label.setAccessibleDescription("The puzzle is solved.")
        else:
            self.puzzle_label.setAccessibleName(
                "The puzzle is test, tested, testing, test."
            )
            self.puzzle_label.setAccessibleDescription(
                "The displayed text is written without spaces."
            )

    def set_feedback(self, message):
        self.feedback_label.setText(message)
        self.feedback_label.setAccessibleName(message)
        if message:
            self.feedback_timer.start(2000)

    def clear_feedback(self):
        self.feedback_timer.stop()
        self.set_feedback("")

    def submit_guess(self):
        if self.game_won:
            return

        words = normalize_guess(self.guess_entry.text())
        matching_words = matching_available_answer_words(
            words, self.revealed_words
        )
        previously_revealed = set(self.revealed_words)
        self.revealed_words.update(matching_words)

        newly_revealed = self.revealed_words - previously_revealed
        self.phrase_label.setText(render_hidden_phrase(self.revealed_words))
        self.update_phrase_accessible_name()

        if newly_revealed:
            revealed_word_names = spoken_word_list(
                [word for word in PHRASE_WORDS if word in newly_revealed]
            )
            if len(newly_revealed) == 1:
                message = "That fits."
                progress = f"The word {revealed_word_names} is now revealed."
            else:
                message = "That connects several ideas."
                progress = f"The words {revealed_word_names} are now revealed."
            announcement = f"{message} {progress}"
        else:
            if matching_words:
                message = "You already found that."
            elif is_warm_guess(words):
                message = "You’re getting warmer."
            else:
                message = "Try again."
            announcement = f"{message} No additional words are revealed."

        self.set_feedback(message)
        self.guess_entry.clear()

        if set(PHRASE_WORDS).issubset(self.revealed_words) and not self.game_won:
            self.finish_game()
        else:
            self.announce(announcement)
            self.guess_entry.setFocus()

    def finish_game(self):
        self.game_won = True
        self.feedback_timer.stop()
        self.set_puzzle_text("Test tested testing Test.")
        self.phrase_label.setText("TWO PEOPLE NAMED TEST")
        self.update_phrase_accessible_name()
        self.set_feedback("")
        self.guess_entry.setEnabled(False)
        self.sidebar.hide()
        self.guess_entry.hide()
        self.feedback_label.hide()
        self.punchline.setText(
            "That’s it. That’s the whole game. You passed the test."
        )
        self.punchline.setAccessibleName(self.punchline.text())
        self.punchline.setAccessibleDescription(
            "The closing message for the solved puzzle."
        )
        self.punchline.show()
        self.play_again_button.show()
        self.play_again_button.setFocus()
        self.announce(
            "Puzzle solved. The answer is two people named Test. "
            "That’s it. That’s the whole game. You passed the test."
        )

    def reset_game(self):
        self.feedback_timer.stop()
        self.revealed_words.clear()
        self.game_won = False
        self.set_puzzle_text("testtestedtestingtest")
        self.phrase_label.setText(render_hidden_phrase(self.revealed_words))
        self.update_phrase_accessible_name()
        self.set_feedback("")
        self.punchline.clear()
        self.punchline.setAccessibleName("")
        self.punchline.setAccessibleDescription("")
        self.punchline.hide()
        self.play_again_button.hide()
        self.guess_entry.setEnabled(True)
        self.guess_entry.clear()
        self.sidebar.show()
        self.guess_entry.show()
        self.feedback_label.show()
        self.apply_theme()
        QTimer.singleShot(0, self.guess_entry.setFocus)
        self.announce(
            "A new game has started. The puzzle is test, tested, "
            "testing, test. Do you understand?"
        )

    def announce(self, message):
        if not QAccessible.isActive():
            return
        event = QAccessibleAnnouncementEvent(self, message)
        event.setPoliteness(QAccessible.AnnouncementPoliteness.Polite)
        QAccessible.updateAccessibility(event)

    def showEvent(self, event):
        super().showEvent(event)
        apply_windows_titlebar_safely(self, THEMES[self.selected_theme])
        if not self.game_won:
            QTimer.singleShot(0, self.guess_entry.setFocus)
        if not self.initial_announcement_sent:
            self.initial_announcement_sent = True
            QTimer.singleShot(
                250,
                lambda: self.announce(
                    "The puzzle is test, tested, testing, test. "
                    "Do you understand? Enter a guess, then press Enter."
                ),
            )


def main():
    enable_windows_dpi_awareness()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("test")
    window = GameWindow()
    window.show()
    window.activateWindow()
    window.guess_entry.setFocus()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
