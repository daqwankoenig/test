import importlib
import unittest
from unittest.mock import patch

import main


class GuessMatchingTests(unittest.TestCase):
    def test_normalization_ignores_case_spaces_and_punctuation(self):
        self.assertEqual(
            main.normalize_guess("  TWO, PeOpLe! "),
            ["two", "people"],
        )

    def test_matching_answer_words_in_a_guess(self):
        words = main.normalize_guess("2 people named")
        self.assertEqual(
            main.matching_answer_words(words),
            ["TWO", "PEOPLE", "NAMED"],
        )

    def test_test_is_gated_until_all_prerequisites_are_available(self):
        words = main.normalize_guess("test")
        self.assertEqual(main.matching_available_answer_words(words, set()), [])
        self.assertEqual(
            main.matching_available_answer_words(words, {"TWO", "PEOPLE"}),
            [],
        )

    def test_test_is_available_after_prerequisites_are_discovered(self):
        words = main.normalize_guess("test")
        self.assertEqual(
            main.matching_available_answer_words(
                words,
                {"TWO", "PEOPLE", "NAMED"},
            ),
            ["TEST"],
        )

    def test_one_guess_can_discover_prerequisites_and_test(self):
        words = main.normalize_guess("two people named test")
        self.assertEqual(
            main.matching_available_answer_words(words, set()),
            ["TWO", "PEOPLE", "NAMED", "TEST"],
        )

    def test_answer_words_do_not_match_inside_longer_tokens(self):
        words = main.normalize_guess("testing testament twosome")
        self.assertEqual(main.matching_answer_words(words), [])

    def test_import_does_not_create_a_tk_window(self):
        with patch("tkinter.Tk", side_effect=AssertionError("Tk root created")):
            importlib.reload(main)


if __name__ == "__main__":
    unittest.main()
