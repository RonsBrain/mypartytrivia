from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from mypartytrivia.api import api
from mypartytrivia.controllers import default_game_hall


@asynccontextmanager
async def lifespan(app: FastAPI):
    await default_game_hall.start()
    yield
    await default_game_hall.stop()


app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/api", api)


@app.get("/")
async def index():
    return FileResponse("static/index.html")
