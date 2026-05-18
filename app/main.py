from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from app.routers import site_router, block_router, publish_router
import os

from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Mini Site Builder API")

app.include_router(site_router)
app.include_router(block_router)
app.include_router(publish_router)

# Serve published multi-page static websites seamlessly at /sites/:siteSlug/
os.makedirs("published-sites", exist_ok=True)
app.mount("/sites", StaticFiles(directory="published-sites", html=True), name="public")

@app.get("/admin", response_class=HTMLResponse)
async def get_admin_page():
    admin_path = os.path.join("app", "static", "admin.html")
    if not os.path.exists(admin_path):
        return HTMLResponse("<h3>Admin Portal Under Construction. Please reload in a few seconds...</h3>", status_code=503)
    with open(admin_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/admin/edit", response_class=HTMLResponse)
async def get_edit_page():
    edit_path = os.path.join("app", "static", "edit.html")
    if not os.path.exists(edit_path):
        return HTMLResponse("<h3>Editor Portal Under Construction. Please reload in a few seconds...</h3>", status_code=503)
    with open(edit_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/")
async def root():
    return {"status": "alive", "service": "Mini Site Builder"}
