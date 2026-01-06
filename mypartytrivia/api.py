from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from sse_starlette import EventSourceResponse, JSONServerSentEvent
from starlette.middleware.sessions import SessionMiddleware

from mypartytrivia.controllers import (
    GameHall,
    NoSuchGameException,
    default_game_hall,
)
from mypartytrivia import models


api = FastAPI()


@asynccontextmanager
async def lifespan(app: FastAPI):
    default_game_hall.start()
    yield
    default_game_hall.stop()


@api.middleware("http")
async def make_session_id(request: Request, call_next):
    if not request.session.get("id"):
        request.session.update({"id": uuid4().hex})
    response = await call_next(request)
    return response


api.add_middleware(
    SessionMiddleware,
    same_site="strict",
    session_cookie="session_id",
    secret_key="supersecret",
)


def _generate_session_id():
    uuid = uuid4()
    return uuid.hex


GameHallDependency = Annotated[GameHall, Depends(default_game_hall)]


@api.post("/games")
async def new_game(
    request: Request,
    parameters: models.GameParameters,
    game_hall: GameHallDependency,
):
    return game_hall.new_game(parameters)


@api.head("/games/{game_code}", status_code=204)
async def game(
    request: Request,
    game_code: str,
    game_hall: GameHallDependency
):
    try:
        game_hall.get_game(game_code)
    except NoSuchGameException:
        return HTTPException(status_code=404, detail="No such game")


@api.get("/games/{game_code}")
async def game_info(
    request: Request,
    game_code: str,
    game_hall: GameHallDependency
):
    client = game_hall.get_game(game_code)
    return client.info


@api.post("/games/{game_code}")
async def new_player(
    request: Request,
    game_code: str,
    parameters: models.PlayerParameters,
    game_hall: GameHallDependency
):
    client = game_hall.get_game(game_code)
    return client.new_player(request.session["id"], parameters)


@api.get("/games/{game_code}/events")
async def events(
    request: Request,
    game_code: str,
    game_hall: GameHallDependency
):
    client = game_hall.get_game(game_code)

    async def stream_events():
        async for event in client.subscribe(request.session["id"]):
            yield JSONServerSentEvent(
                event=event.__class__.__name__.lower(),
                data=asdict(event),
            )

    return EventSourceResponse(stream_events())


@api.get("/games/{game_code}/players")
async def players(game_code: str, game_hall: GameHallDependency):
    client = game_hall.get_game(game_code)
    return client.get_players()
