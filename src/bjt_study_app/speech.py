"""Offline speech playback using installed system voices."""

from __future__ import annotations

from typing import Protocol


class SpeechProvider(Protocol):
    def speak(self, text: str) -> None: ...


class JapaneseSpeaker:
    def speak(self, text: str) -> None:
        import pyttsx3

        engine = pyttsx3.init()
        voices = engine.getProperty("voices")
        japanese_voice = next(
            (
                voice
                for voice in voices
                if "ja" in f"{voice.id} {voice.name} {voice.languages}".lower()
            ),
            None,
        )
        if japanese_voice is None:
            raise RuntimeError(
                "No Japanese system voice is installed. Install a Japanese text-to-speech "
                "voice and try again."
            )

        engine.setProperty("voice", japanese_voice.id)
        engine.say(text)
        engine.runAndWait()
