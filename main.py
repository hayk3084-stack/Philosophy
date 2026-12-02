from fastapi import FastAPI

from routers import arguments, connections, philosophers, writings

app = FastAPI()
app.include_router(philosophers.router)
app.include_router(arguments.router)
app.include_router(writings.router)
app.include_router(connections.router)
