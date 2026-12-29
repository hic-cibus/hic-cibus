from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

# Configuración de rutas y plantillas
CURRENT_DIR = Path(__file__).parent.resolve()
TEMPLATE_DIR = CURRENT_DIR / "templates"
STATIC_DIR = CURRENT_DIR / "static"

router = APIRouter(tags=["Home"])
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


@router.get(
    "/",
    summary="Página de inicio",
    response_class=HTMLResponse,
)
def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
    )