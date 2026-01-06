from dataclasses import dataclass, field
import random
import string
from uuid import uuid4


def generate_game_code() -> str:
    return ''.join(random.choices(string.ascii_uppercase, k=6))


@dataclass
class PlayerInfo():
    name: str
    score: int = 0


@dataclass
class GameParameters():
    score_type: str


@dataclass
class PlayerParameters():
    name: str


@dataclass
class Answer():
    text: str
    id: str = field(default_factory=lambda: uuid4().hex)


@dataclass
class Question():
    text: str
    answers: list[Answer]

    def shuffle(self) -> None:
        random.shuffle(self.answers)


@dataclass
class GameInfo():
    code: str = field(default_factory=generate_game_code)
    counter: int = 0
    max_counter: int = 10
    current_question: Question | None = None


@dataclass
class Event():
    ...


@dataclass
class Counter(Event):
    counter: int
    max_counter: int
