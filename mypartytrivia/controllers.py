import asyncio
from dataclasses import dataclass, field
from typing import AsyncGenerator

from mypartytrivia import models


class NoSuchGameException(Exception):
    ...


@dataclass
class GameInterface():
    game: Game

    @property
    def info(self):
        return self.game.info

    async def subscribe(self, session_id) -> AsyncGenerator[models.Event]:
        queue = self.game.get_queue(session_id)
        while True:
            message = await queue.get()
            yield message
            queue.task_done()

    def new_player(
        self,
        session_id: str,
        parameters: models.PlayerParameters
    ) -> models.PlayerInfo:
        if session_id not in self.game.players:
            player = models.PlayerInfo(name=parameters.name)
            self.game.players[session_id] = player
        return self.game.players[session_id]

    def get_players(self) -> list[models.PlayerInfo]:
        return list(self.game.players.values())


@dataclass
class Game():
    game_info: models.GameInfo = field(default_factory=models.GameInfo)
    task: asyncio.Task | None = None
    queues: dict[
        str,
        asyncio.Queue[models.Event]
    ] = field(default_factory=dict)
    players: dict[str, models.PlayerInfo] = field(default_factory=dict)
    running: bool = False

    @property
    def code(self) -> str:
        return self.game_info.code

    @property
    def info(self) -> models.GameInfo:
        return self.game_info

    def start(self) -> None:
        self.task = asyncio.create_task(self.run())
        self.running = True

    def stop(self) -> None:
        print("Stopping...")
        self.running = False
        for queue in self.queues.values():
            queue.shutdown(immediate=True)
        print("Stopped")

    def get_interface(self) -> GameInterface:
        return GameInterface(game=self)

    async def _countdown(self, max):
        self.game_info.counter = max
        self.game_info.max_counter = max
        while self.running:
            await asyncio.sleep(1)
            self.game_info.counter -= 1
            counter = models.Counter(
                counter=self.game_info.counter,
                max_counter=self.game_info.max_counter,
            )
            for queue in self.queues.values():
                await queue.put(counter)
            if self.game_info.counter == 0:
                self.game_info.counter = self.game_info.max_counter + 1

    async def run(self) -> None:
        answers = [
            models.Answer(text="One"),
            models.Answer(text="One hundred"),
            models.Answer(text="Sixty Nine"),
            models.Answer(text="Forty Two"),
        ]
        question = models.Question(text="How many?", answers=answers)
        question.shuffle()
        self.game_info.current_question = question

        self.game_info.counter = self.game_info.max_counter
        while self.running:
            await self._countdown(20)

    def get_queue(self, session_id) -> asyncio.Queue:
        if session_id not in self.queues:
            self.queues[session_id] = asyncio.Queue()
        return self.queues[session_id]


class GameHall():
    def __init__(self) -> None:
        self.games: dict[str, Game] = {}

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

    def get_game(self, game_code: str) -> GameInterface:
        if game_code not in self.games:
            raise NoSuchGameException()

        return self.games[game_code].get_interface()


default_game_hall = GameHall()
