import asyncio
from dataclasses import dataclass, field
from typing import AsyncGenerator

from mypartytrivia import models


class NoSuchGameException(Exception):
    ...


class NoSuchSessionException(Exception):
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
        return self.game.new_player(session_id, parameters)

    def get_players(self) -> list[models.PlayerScore]:
        return [player.get_score() for player in self.game.players]

    def get_player_from_session(self, session_id: str) -> models.PlayerInfo:
        try:
            return self.game.player_sessions[session_id]
        except KeyError:
            raise NoSuchSessionException()

    def set_answer(
        self,
        player_id: int,
        answer: models.PlayerAnswer
    ) -> models.PlayerInfo:
        player = self.game.players[player_id]
        player.current_answer = answer.answer_id
        return player


@dataclass
class Game():
    game_info: models.GameInfo = field(default_factory=models.GameInfo)
    task: asyncio.Task | None = None
    queues: dict[
        str,
        asyncio.Queue[models.Event]
    ] = field(default_factory=dict)
    player_sessions: dict[str, models.PlayerInfo] = field(default_factory=dict)
    players: list[models.PlayerInfo] = field(default_factory=list)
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
        self.running = False
        for queue in self.queues.values():
            queue.shutdown(immediate=True)

    async def ready(self) -> None:
        while self.game_info.current_question is None:
            await asyncio.sleep(0.01)

    def get_interface(self) -> GameInterface:
        return GameInterface(game=self)

    async def _broadcast(self, event: models.Event):
        for queue in self.queues.values():
            await queue.put(event)

    async def _countdown(self, max):
        self.game_info.counter = max
        self.game_info.max_counter = max
        while self.game_info.counter >= 0:
            counter = models.Counter(
                counter=self.game_info.counter,
                max_counter=self.game_info.max_counter,
            )
            await self._broadcast(counter)
            await asyncio.sleep(1)
            self.game_info.counter -= 1

    async def _fetch_question(self) -> tuple[models.Question, str]:
        answers = [
            models.Answer(text="One"),
            models.Answer(text="One hundred"),
            models.Answer(text="Sixty Nine"),
            models.Answer(text="Forty Two"),
        ]
        correct_id = answers[2].id
        question = models.Question(text="How many?", answers=answers)
        question.shuffle()
        return (question, correct_id)

    def _reset_answers(self):
        for player in self.players:
            player.current_answer = None

    def _update_scores(self, correct_id):
        for player in self.players:
            if player.current_answer == correct_id:
                player.score += 1

    async def run(self) -> None:
        while self.running:
            self._reset_answers()
            (question, correct_id) = await self._fetch_question()
            self.game_info.current_question = question
            question_update = models.QuestionUpdate(
                question=self.game_info.current_question
            )
            await self._broadcast(question_update)
            await self._countdown(20)
            question.correct_id = correct_id
            answer_info = models.AnswerInfo(correct_id=correct_id)
            await self._broadcast(answer_info)
            self._update_scores(correct_id)
            score_info = models.PlayersUpdate(players=[
                player.get_score() for player in self.players
            ])
            await self._broadcast(score_info)
            await self._countdown(10)

    def get_queue(self, session_id) -> asyncio.Queue:
        if session_id not in self.queues:
            self.queues[session_id] = asyncio.Queue()
        return self.queues[session_id]

    def new_player(
        self,
        session_id: str,
        parameters: models.PlayerParameters
    ) -> models.PlayerInfo:
        if session_id in self.player_sessions:
            return self.player_sessions[session_id]

        player_id = len(self.players)
        player = models.PlayerInfo(id=player_id, name=parameters.name)
        self.players.append(player)
        self.player_sessions[session_id] = player
        return player


class GameHall():
    def __init__(self) -> None:
        self.games: dict[str, Game] = {}

    def __call__(self):
        return self

    async def new_game(
        self,
        parameters: models.GameParameters
    ) -> models.GameInfo:
        game = Game()
        self.games[game.code] = game
        game.start()
        await game.ready()
        return game.info

    async def start(self) -> None:
        game_info = models.GameInfo(code="TEST")
        game = Game(game_info=game_info)
        self.games[game.code] = game
        game.start()
        await game.ready()

    async def stop(self):
        for game in self.games.values():
            game.stop()

    def get_game(self, game_code: str) -> GameInterface:
        if game_code not in self.games:
            raise NoSuchGameException()

        return self.games[game_code].get_interface()


default_game_hall = GameHall()
