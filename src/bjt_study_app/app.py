"""Textual terminal interface for local card study."""

from __future__ import annotations

from collections.abc import Sequence

from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, Static

from .cards import Card
from .speech import JapaneseSpeaker, SpeechProvider
from .statistics import StudyStatistics
from .settings import DailyGoals
from .study_log import StudyLog
from .study_modes import STUDY_MODES, assign_modes, reading_choices, romanize_reading


class StudyApp(App[None]):
    TITLE = "BJT Study"
    BINDINGS = [
        Binding("space", "reveal", "Reveal / Next"),
        Binding("l", "toggle_saved", "Save for later"),
        Binding("t", "speak", "Speak"),
        Binding("a", "rate_again", "Again"),
        Binding("h", "rate_hard", "Hard"),
        Binding("g", "rate_good", "Good"),
        Binding("e", "rate_easy", "Easy"),
        Binding("k", "mark_known", "Known"),
        Binding("s", "suspend", "Suspend"),
        Binding("x", "skip", "Skip"),
        Binding("r", "toggle_report", "Report"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(
        self,
        cards: Sequence[Card],
        study_log: StudyLog,
        speaker: SpeechProvider | None = None,
        mode_rotation: Sequence[str] | None = None,
        exclude_listening: bool = False,
        reference_cards: Sequence[Card] | None = None,
        all_cards: Sequence[Card] | None = None,
        daily_goals: DailyGoals | None = None,
    ) -> None:
        super().__init__()
        self.study_log = study_log
        states = study_log.states()
        active_cards = [card for card in cards if states.get(card.id, "active") == "active"]
        self.cards = study_log.order_cards(active_cards)
        self.mode_by_card_id = assign_modes(
            self.cards,
            modes=STUDY_MODES if mode_rotation is None else mode_rotation,
            exclude_listening=exclude_listening,
        )
        self.reference_cards = list(reference_cards or cards)
        self.all_cards = list(all_cards or cards)
        self.daily_goals = daily_goals or DailyGoals()
        self.reading_choices_by_card_id = {
            card.id: reading_choices(card, self.reference_cards)
            for card in self.cards
            if self.mode_by_card_id[card.id] == "kana_romaji"
        }
        self.speaker = speaker or JapaneseSpeaker()
        self.saved_card_ids = study_log.saved_card_ids()
        self.reviewed_card_ids = study_log.reviewed_card_ids()
        self.notes = study_log.notes()
        self.current_index = 0
        self.revealed = False
        self.selected_answer_index: int | None = None
        self.status_message = ""
        self.showing_report = False

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="card")
        yield Static(id="status")
        yield Footer()

    def on_mount(self) -> None:
        self._record_current_card_shown()
        self._render_card()
        if self._get_current_mode() == "listening":
            self.action_speak()

    def on_key(self, event) -> None:
        if (
            not self.showing_report
            and event.character
            and event.character in "123456789"
        ):
            event.stop()
            self._select_answer(int(event.character) - 1)

    def action_reveal(self) -> None:
        if self.showing_report:
            return
        if self.revealed:
            self._advance("Skipped rating. Next card.")
        else:
            self._reveal()

    def action_toggle_saved(self) -> None:
        if self.showing_report:
            return
        card = self._current_card()
        if card is None:
            return
        is_saved = card.id not in self.saved_card_ids
        self.study_log.append(card.id, "saved", is_saved)
        if is_saved:
            self.saved_card_ids.add(card.id)
            self.status_message = "Saved for later."
        else:
            self.saved_card_ids.remove(card.id)
            self.status_message = "Removed from saved cards."
        self._render_card()

    def action_speak(self) -> None:
        if self.showing_report:
            return
        card = self._current_card()
        if card is None:
            return
        self.status_message = "Playing Japanese audio..."
        self._render_card()
        self._speak(card.reading)

    def action_rate_again(self) -> None:
        if self.showing_report:
            return
        self._rate("again")

    def action_rate_hard(self) -> None:
        if self.showing_report:
            return
        self._rate("hard")

    def action_rate_good(self) -> None:
        if self.showing_report:
            return
        self._rate("good")

    def action_rate_easy(self) -> None:
        if self.showing_report:
            return
        self._rate("easy")

    def action_mark_known(self) -> None:
        if self.showing_report:
            return
        self._set_study_state("known")

    def action_suspend(self) -> None:
        if self.showing_report:
            return
        self._set_study_state("suspended")

    def action_skip(self) -> None:
        if self.showing_report:
            return
        card = self._current_card()
        if card is not None:
            self.study_log.append(card.id, "skip", True)
            self._remove_current_card("Skipped for this session.")

    def action_toggle_report(self) -> None:
        self.showing_report = not self.showing_report
        if self.showing_report:
            self.status_message = "Report card · Press R to return."
            self._render_report()
        else:
            self.status_message = ""
            self._render_card()

    def _select_answer(self, answer_index: int) -> None:
        card = self._current_card()
        if card is None or self.revealed:
            return
        choices = self._choices_for(card)
        correct_index = self._correct_answer_index(card)
        if not choices or correct_index is None or answer_index >= len(choices):
            return
        is_correct = answer_index == correct_index
        answer_value: int | bool = (
            answer_index if self._get_current_mode() == "mcq" else is_correct
        )
        self.study_log.append(card.id, "answer", answer_value)
        self.selected_answer_index = answer_index
        self._reveal(
            "Correct!" if is_correct else "Not quite. Review the answer."
        )

    def _reveal(
        self,
        status_message: str = "Answer revealed. Space: next; A/H/G/E: rate.",
    ) -> None:
        if not self.revealed:
            self.revealed = True
            self.status_message = status_message
            self._render_card()

    def _rate(self, rating: str) -> None:
        card = self._current_card()
        if card is None:
            return
        self.study_log.append(card.id, "rating", rating)
        self.reviewed_card_ids.add(card.id)
        self._advance(f"Rated {rating}. Next card.")

    def _advance(self, status_message: str) -> None:
        self._remove_current_card(status_message)

    def _record_current_card_shown(self) -> None:
        card = self._current_card()
        if card is not None:
            self.study_log.append(card.id, "shown", True)

    def _set_study_state(self, state: str) -> None:
        card = self._current_card()
        if card is None:
            return
        self.study_log.set_state(card.id, state)
        self._remove_current_card(f"Marked {state}. Next card.")

    def _remove_current_card(self, status_message: str) -> None:
        if not self.cards:
            return
        self.cards = self.cards[self.current_index + 1 :] + self.cards[: self.current_index]
        self.current_index = 0
        self.revealed = False
        self.selected_answer_index = None
        self.status_message = status_message
        self._record_current_card_shown()
        self._render_card()
        if self._get_current_mode() == "listening":
            self.action_speak()

    def _get_current_mode(self) -> str | None:
        card = self._current_card()
        return self.mode_by_card_id.get(card.id) if card is not None else None

    def _choices_for(self, card: Card) -> tuple[str, ...]:
        mode = self.mode_by_card_id.get(card.id)
        if mode == "mcq":
            return card.choices
        if mode == "kana_romaji":
            return self.reading_choices_by_card_id[card.id][0]
        return ()

    def _correct_answer_index(self, card: Card) -> int | None:
        mode = self.mode_by_card_id.get(card.id)
        if mode == "mcq":
            return card.answer_index
        if mode == "kana_romaji":
            return self.reading_choices_by_card_id[card.id][1]
        return None

    def _current_card(self) -> Card | None:
        return self.cards[self.current_index] if self.cards else None

    def _render_card(self) -> None:
        card = self._current_card()
        card_view = Text()
        if card is None:
            card_view.append("No cards are due for this session.", style="bold")
            self.query_one("#card", Static).update(card_view)
            self.query_one("#status", Static).update(self.status_message)
            return

        mode = self.mode_by_card_id[card.id]
        card_view.append(f"{mode.replace('_', ' ').title()} study\n", style="bold")
        if mode == "sentence":
            card_view.append(f"{card.example_sentence}\n", style="bold")
        elif mode == "listening":
            card_view.append("Listen to the Japanese reading, then reveal.\n")
        elif mode in ("kanji", "kana_romaji"):
            card_view.append(f"{card.term}\n", style="bold")
        else:
            card_view.append(f"{card.term}  [{card.reading}]\n", style="bold")
        card_view.append(f"{card.domain} · {card.level}\n\n", style="dim")

        prompts = {
            "kanji": "Read the word, then reveal to check.",
            "kana_romaji": "Choose the romaji reading:",
            "meaning": "Recall the meaning, then reveal.",
            "mcq": "Choose the meaning:",
            "sentence": "Understand the sentence, then reveal.",
            "listening": "Identify the word, then reveal.",
        }
        card_view.append(f"{prompts[mode]}\n", style="bold")
        choices = self._choices_for(card)
        correct_index = self._correct_answer_index(card)
        for index, choice in enumerate(choices, start=1):
            style = ""
            if self.revealed:
                if index - 1 == correct_index:
                    style = "green bold"
                elif index - 1 == self.selected_answer_index:
                    style = "red bold"
            card_view.append(f"  {index}. {choice}\n", style=style)

        if self.revealed:
            if mode == "kana_romaji":
                card_view.append(f"\nReading: {card.reading}\n", style="bold")
                card_view.append(f"Romaji: {self._romanized_reading(card.reading)}\n")
            elif mode == "kanji":
                card_view.append(f"\nReading: {card.reading}\n", style="bold")
                card_view.append(f"Meaning: {card.meaning}\n")
            elif mode == "sentence":
                card_view.append(f"\nTranslation: {card.example_translation}\n", style="bold")
            elif mode == "listening":
                card_view.append(f"\n{card.term}  [{card.reading}]\n", style="bold")
                card_view.append(f"Meaning: {card.meaning}\n")
                card_view.append(f"Example: {card.example_sentence}\n")
                card_view.append(f"         {card.example_translation}\n", style="dim")
            elif mode == "meaning":
                card_view.append(f"\nMeaning: {card.meaning}\n", style="bold")
                card_view.append(f"Example: {card.example_sentence}\n")
                card_view.append(f"         {card.example_translation}\n", style="dim")
            elif mode == "mcq":
                card_view.append(f"\nMeaning: {card.meaning}\n", style="bold")
                card_view.append(f"Example: {card.example_sentence}\n")
                card_view.append(f"         {card.example_translation}\n", style="dim")
            else:
                card_view.append(f"\nMeaning: {card.meaning}\n", style="bold")
                card_view.append(f"Example: {card.example_sentence}\n")
                card_view.append(f"         {card.example_translation}\n", style="dim")
        note = self.notes.get(card.id)
        if note:
            card_view.append(f"\nNote: {note}\n", style="italic")

        progress = f"Card {self.current_index + 1} of {len(self.cards)} · {mode}"
        flags = []
        if card.id in self.saved_card_ids:
            flags.append("Saved")
        if card.id in self.reviewed_card_ids:
            flags.append("Reviewed")
        if flags:
            progress += " · " + " · ".join(flags)

        self.query_one("#card", Static).update(card_view)
        self.query_one("#status", Static).update(f"{progress}  |  {self.status_message}")

    def _render_report(self) -> None:
        statistics = StudyStatistics(self.study_log, self.daily_goals)
        summary = statistics.summary(self.all_cards)
        accuracy = (
            f"{summary.answer_accuracy:.1%}"
            if summary.answer_accuracy is not None
            else "No answers"
        )
        report = Text()
        report.append("Study Report Card\n", style="bold")
        report.append(f"Today reviews: {summary.daily_reviews}\n")
        report.append(
            f"Daily review goal: {summary.daily_reviews}/{summary.daily_review_goal} "
            f"({summary.daily_review_progress:.0%})\n"
        )
        report.append(f"Last 7 days reviews: {summary.weekly_reviews}\n")
        report.append(f"Answer accuracy: {accuracy}\n")
        report.append(f"Study time: {summary.study_minutes} minutes\n")
        report.append(
            f"Daily study goal: {summary.study_minutes}/{summary.daily_minutes_goal} minutes "
            f"({summary.daily_minutes_progress:.0%})\n"
        )
        report.append(f"Study streak: {summary.study_streak} day(s)\n\n")
        report.append(f"Due: {summary.due_count}\n")
        report.append(f"Saved: {summary.saved_count}\n")
        report.append(f"New: {summary.new_count}\n")
        report.append(f"Mastered: {summary.mastered_count}\n")
        report.append(f"Struggling: {summary.struggling_count}\n\n")
        report.append("Difficult cards:\n", style="bold")
        for item in statistics.difficult_cards(self.all_cards):
            item_accuracy = (
                f"{item.recent_accuracy:.0%}"
                if item.recent_accuracy is not None
                else "n/a"
            )
            report.append(f"- {item.card.term} ({item_accuracy}, {item.review_count} reviews)\n")
        if not statistics.difficult_cards(self.all_cards):
            report.append("- None\n")
        report.append("\nAced cards:\n", style="bold")
        for item in statistics.aced_cards(self.all_cards):
            item_accuracy = (
                f"{item.recent_accuracy:.0%}"
                if item.recent_accuracy is not None
                else "n/a"
            )
            report.append(f"- {item.card.term} ({item_accuracy}, {item.review_count} reviews)\n")
        if not statistics.aced_cards(self.all_cards):
            report.append("- None\n")
        self.query_one("#card", Static).update(report)
        self.query_one("#status", Static).update(self.status_message)

    @work(thread=True, exclusive=True)
    def _speak(self, reading: str) -> None:
        try:
            self.speaker.speak(reading)
        except Exception as error:
            self.call_from_thread(self._set_status, f"Audio error: {error}")
        else:
            self.call_from_thread(self._set_status, "Audio playback finished.")

    def _set_status(self, message: str) -> None:
        self.status_message = message
        self._render_card()

    @staticmethod
    def _romanized_reading(reading: str) -> str:
        return romanize_reading(reading)
