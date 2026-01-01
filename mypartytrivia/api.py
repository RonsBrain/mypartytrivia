from contextlib import asynccontextmanager
import json
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from sse_starlette import EventSourceResponse, JSONServerSentEvent
from starlette.middleware.sessions import SessionMiddleware

from mypartytrivia.controllers import GameHall, default_game_hall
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


@api.get("/games/{game_code}/events")
async def events(
    request: Request,
    game_code: str,
    game_hall: GameHallDependency
):
    client = game_hall.get_client(request.session["id"], game_code)

    async def stream_events():
        async for event in client.subscribe():
            yield JSONServerSentEvent(data=event)

    return EventSourceResponse(stream_events())
