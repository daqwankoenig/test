import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import main
from PySide6.QtTest import QTest
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent
from PySide6.QtWidgets import QApplication


class GuiStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.window = None

    def tearDown(self):
        if self.window is not None:
            self.window.close()
            self.app.processEvents()

    def open_window(self):
        self.window = main.GameWindow()
        self.window.show()
        self.app.processEvents()
        return self.window

    def test_theme_cycle_and_replay_restore_the_current_theme_and_gui_state(self):
        with patch("main.apply_windows_titlebar_safely"):
            window = self.open_window()
            self.assertEqual((window.width(), window.height()), (440, 320))
            self.assertEqual(QApplication.focusWidget(), window.guess_entry)
            self.assertEqual(window.guess_entry.text(), "")

            for expected_theme in ("Dark", "Terminal", "Light", "Dark"):
                window.theme_button.click()
                self.assertEqual(window.selected_theme, expected_theme)
                self.assertEqual(
                    window.theme_button.accessibleName(),
                    f"Cycle themes. Current theme: {expected_theme}.",
                )

            window.guess_entry.setText("two people named test")
            window.submit_guess()
            self.app.processEvents()
            self.assertTrue(window.sidebar.isHidden())
            self.assertFalse(window.theme_button.isVisible())
            self.assertTrue(window.guess_entry.isHidden())
            self.assertTrue(window.feedback_label.isHidden())
            self.assertEqual(window.guess_entry.text(), "")
            self.assertEqual(window.punchline.text(),
                             "That’s it. That’s the whole game. You passed the test.")
            solved_names = (
                QAccessible.queryAccessibleInterface(
                    window.puzzle_label
                ).text(QAccessible.Text.Name),
                QAccessible.queryAccessibleInterface(
                    window.phrase_label
                ).text(QAccessible.Text.Name),
                QAccessible.queryAccessibleInterface(
                    window.punchline
                ).text(QAccessible.Text.Name),
            )
            self.assertEqual(
                solved_names,
                (
                    "The resolved sentence is Test tested testing Test.",
                    "The answer is two people named Test.",
                    "That’s it. That’s the whole game. You passed the test.",
                ),
            )

            window.play_again_button.click()
            self.app.processEvents()
            self.assertFalse(window.sidebar.isHidden())
            self.assertFalse(window.guess_entry.isHidden())
            self.assertTrue(window.guess_entry.isEnabled())
            self.assertEqual(window.guess_entry.text(), "")
            self.assertEqual(window.feedback_label.text(), "")
            self.assertEqual(QApplication.focusWidget(), window.guess_entry)
            self.assertEqual(window.selected_theme, "Dark")
            self.assertEqual(
                window.theme_button.accessibleName(),
                "Cycle themes. Current theme: Dark.",
            )
            self.assertEqual(
                window.phrase_label.text(),
                main.render_hidden_phrase(set()),
            )
            self.assertEqual(
                window.phrase_label.accessibleName(),
                "No answer words have been revealed yet.",
            )

    def test_accessible_names_roles_and_live_announcements(self):
        with patch("main.apply_windows_titlebar_safely"):
            window = self.open_window()
            expected_names = (
                (
                    window.puzzle_label,
                    "The puzzle is test, tested, testing, test.",
                ),
                (window.instruction, "Do you understand?"),
                (
                    window.phrase_label,
                    "No answer words have been revealed yet.",
                ),
                (window.guess_entry, "Your guess"),
                (window.theme_button, "Cycle themes. Current theme: Light."),
            )
            for widget, expected_name in expected_names:
                interface = QAccessible.queryAccessibleInterface(widget)
                self.assertIsNotNone(interface)
                self.assertEqual(
                    interface.text(QAccessible.Text.Name),
                    expected_name,
                )

            self.assertEqual(
                QAccessible.queryAccessibleInterface(
                    window.guess_entry
                ).text(QAccessible.Text.Description),
                "Enter a guess and press Enter to submit it.",
            )
            expected_descriptions = (
                (
                    window.puzzle_label,
                    "The displayed text is written without spaces.",
                ),
                (
                    window.instruction,
                    "Enter a guess to explain what the puzzle means.",
                ),
                (
                    window.theme_button,
                    "Activate to switch to the next theme.",
                ),
                (
                    window.feedback_label,
                    "Feedback appears here after you submit a guess.",
                ),
                (
                    window.play_again_button,
                    "Start a new game and clear all discoveries.",
                ),
            )
            for widget, expected_description in expected_descriptions:
                interface = QAccessible.queryAccessibleInterface(widget)
                self.assertEqual(
                    interface.text(QAccessible.Text.Description),
                    expected_description,
                )
            self.assertEqual(
                QAccessible.queryAccessibleInterface(
                    window.phrase_label
                ).text(QAccessible.Text.Description),
                "This area describes which answer words have been revealed.",
            )

            entry_interface = QAccessible.queryAccessibleInterface(
                window.guess_entry
            )
            theme_interface = QAccessible.queryAccessibleInterface(
                window.theme_button
            )
            self.assertEqual(
                entry_interface.role(),
                QAccessible.Role.EditableText,
            )
            self.assertEqual(
                theme_interface.role(),
                QAccessible.Role.Button,
            )

            announcements = []
            with patch.object(QAccessible, "isActive", return_value=True), patch.object(
                QAccessible,
                "updateAccessibility",
                side_effect=announcements.append,
            ):
                QTest.qWait(275)
                window.cycle_theme()
                window.cycle_theme()
                window.cycle_theme()
                window.guess_entry.setText("two")
                window.submit_guess()
                window.guess_entry.setText("two")
                window.submit_guess()
                feedback_count = len(announcements)
                window.clear_feedback()
                self.assertEqual(len(announcements), feedback_count)
                window.guess_entry.setText("family")
                window.submit_guess()
                window.guess_entry.setText("unrelated")
                window.submit_guess()
                window.guess_entry.setText("people named")
                window.submit_guess()
                phrase_interface = QAccessible.queryAccessibleInterface(
                    window.phrase_label
                )
                feedback_interface = QAccessible.queryAccessibleInterface(
                    window.feedback_label
                )
                self.assertEqual(
                    phrase_interface.text(QAccessible.Text.Name),
                    "Three answer words have been revealed: "
                    "two, people, and named.",
                )
                self.assertEqual(
                    feedback_interface.text(QAccessible.Text.Name),
                    "That connects several ideas.",
                )
                self.assertNotIn(
                    "_", phrase_interface.text(QAccessible.Text.Name)
                )
                window.guess_entry.setText("test")
                window.submit_guess()
                self.assertEqual(
                    window.puzzle_label.accessibleDescription(),
                    "The puzzle is solved.",
                )
                self.assertEqual(
                    window.phrase_label.accessibleDescription(),
                    "All four answer words have been revealed.",
                )
                self.assertEqual(
                    window.punchline.accessibleDescription(),
                    "The closing message for the solved puzzle.",
                )
                window.play_again_button.click()

            messages = [
                event.message()
                for event in announcements
                if isinstance(event, QAccessibleAnnouncementEvent)
            ]
            self.assertEqual(
                messages,
                [
                    "The puzzle is test, tested, testing, test. "
                    "Do you understand? Enter a guess, then press Enter.",
                    "The theme changed to Dark.",
                    "The theme changed to Terminal.",
                    "The theme changed to Light.",
                    "That fits. The word two is now revealed.",
                    "You already found that. No additional words are revealed.",
                    "You’re getting warmer. No additional words are revealed.",
                    "Try again. No additional words are revealed.",
                    "That connects several ideas. The words people and named "
                    "are now revealed.",
                    "Puzzle solved. The answer is two people named Test. "
                    "That’s it. That’s the whole game. You passed the test.",
                    "A new game has started. The puzzle is test, tested, "
                    "testing, test. Do you understand?",
                ],
            )
            self.assertTrue(all("_" not in message for message in messages))

    def test_titlebar_failure_does_not_break_startup_or_theme_changes(self):
        with patch(
            "main.apply_windows_titlebar",
            side_effect=OSError("simulated DWM failure"),
        ) as style_titlebar, patch(
            "main.restore_native_windows_titlebar"
        ) as restore_titlebar, self.assertLogs("main", level="WARNING") as logs:
            window = self.open_window()
            window.cycle_theme()

        self.assertEqual(style_titlebar.call_count, 2)
        self.assertEqual(restore_titlebar.call_count, 2)
        self.assertTrue(
            any("restoring native colors" in message for message in logs.output)
        )
        self.assertEqual(window.selected_theme, "Dark")


if __name__ == "__main__":
    unittest.main()
