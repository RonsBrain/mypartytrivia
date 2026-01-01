import asyncio
from dataclasses import dataclass, field
import random
import string

from mypartytrivia import models


def generate_game_code() -> str:
    return ''.join(random.choices(string.ascii_uppercase, k=6))


@dataclass
class Channel():
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)


@dataclass
class Game():
    counter: int = 0
    max_counter: int = 10
    code: str = field(default_factory=generate_game_code)
    task: asyncio.Task | None = None
    channels: dict[str, Channel] = field(default_factory=dict)
    running: bool = False

    @property
    def info(self) -> models.GameInfo:
        return models.GameInfo(code=self.code)

    def start(self) -> None:
        self.task = asyncio.create_task(self.run())
        self.running = True

    def stop(self) -> None:
        print("Stopping...")
        self.running = False
        for channel in self.channels.values():
            channel.queue.shutdown(immediate=True)
        print("Stopped")

    async def run(self) -> None:
        self.counter = self.max_counter
        while self.running:
            await asyncio.sleep(1)
            self.counter -= 1
            for channel in self.channels.values():
                await channel.queue.put(
                    {
                        "counter": self.counter,
                        "max_counter": self.max_counter
                    }
                )
            if self.counter == 0:
                self.counter = self.max_counter + 1

    def get_client(self, session_id) -> models.Client:
        if session_id not in self.channels:
            self.channels[session_id] = Channel()
        channel = self.channels[session_id]
        return models.Client(event_queue=channel.queue)


class GameHall():
    def __init__(self) -> None:
        self.games: dict[str, Game] = {}
        self.clients: dict[str, models.Client] = {}

    def __call__(self):
        return self

    def new_game(self, parameters: models.GameParameters) -> models.GameInfo:
        game = Game()
        self.games[game.code] = game
        game.start()
        return game.info

    async def start(self):
        ...

    async def stop(self):
        for game in self.games.values():
            game.stop()

    def get_client(self, session_id: str, game_code: str) -> models.Client:
        game = self.games[game_code]
        return game.get_client(session_id)


default_game_hall = GameHall()
