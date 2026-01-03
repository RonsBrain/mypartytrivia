import asyncio
from dataclasses import dataclass, field
from typing import AsyncGenerator


@dataclass
class GameInfo():
    code: str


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
