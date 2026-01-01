from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from mypartytrivia.api import api


app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/api", api)


@app.get("/")
async def index():
    return FileResponse("static/index.html")
