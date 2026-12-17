from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["demo"])
_PAGE = Path(__file__).with_name("demo.html")


@router.get("/demo", response_class=HTMLResponse)
def demo_page():
    return HTMLResponse(_PAGE.read_text(encoding="utf-8"))
