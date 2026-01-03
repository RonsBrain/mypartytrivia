import asyncio
from dataclasses import dataclass, field
import random
from typing import AsyncGenerator
import string


def generate_game_code() -> str:
    return ''.join(random.choices(string.ascii_uppercase, k=6))


@dataclass
class GameInfo():
    code: str = field(default_factory=generate_game_code)
    counter: int = 0
    max_counter: int = 10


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
class Client():
    event_queue: asyncio.Queue = field(default_factory=asyncio.Queue)

    async def subscribe(self) -> AsyncGenerator[dict]:
        while True:
            message = await self.event_queue.get()
            yield message
            self.event_queue.task_done()
