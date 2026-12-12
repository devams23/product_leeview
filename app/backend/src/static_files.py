"""Serve the built dashboard and the extension zip from the same port as the API.

Registered after every API route. The Docker image sets FRONTEND_DIR and EXTENSION_ZIP; in
development and tests they are empty or missing, and this adds nothing.
"""
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

# Paths the dashboard must never answer: the API has its own JSON 404.
_RESERVED = ("api", "extension.zip")


def mount_frontend(app: FastAPI, dashboard_dir: str, extension_zip: str) -> None:
    if extension_zip and os.path.isfile(extension_zip):
        zip_path = os.path.abspath(extension_zip)

        @app.get("/extension.zip", include_in_schema=False)
        async def download_extension():
            return FileResponse(zip_path, media_type="application/zip", filename="leeview-extension.zip")

    index = os.path.join(dashboard_dir, "index.html") if dashboard_dir else ""
    if not index or not os.path.isfile(index):
        return
    root = os.path.realpath(dashboard_dir)

    @app.get("/{path:path}", include_in_schema=False)
    async def dashboard(path: str):
        first = path.split("/", 1)[0]
        if first in _RESERVED:
            raise HTTPException(status_code=404, detail="Not found")
        if path:
            candidate = os.path.realpath(os.path.join(root, path))
            # A real file inside the build (an asset, the favicon); never anything outside it.
            if candidate.startswith(root + os.sep) and os.path.isfile(candidate):
                return FileResponse(candidate)
        # Every other path is a dashboard route (/session/abc, /profile): the SPA handles it.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
