"""Веб-версия на FastAPI (серверные шаблоны Jinja2, формы, загрузка картинок)."""
import html
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, File, Form, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from gallery.bootstrap import build_service
from gallery.config import IMAGES_DIR, POSTGRES_URL, get_database_url
from gallery.exceptions import ArtworkNotFoundError, DatabaseConnectionError, GalleryError
from gallery.service import GalleryService
from gallery.storage import ImageSource

WEB_DIR = Path(__file__).parent


def create_app(service: GalleryService | None = None, database_url: str | None = None,
               seed: bool = True) -> FastAPI:
    """Фабрика приложения. Можно передать готовый сервис (так делают тесты)."""
    if service is None:
        service = build_service(database_url or get_database_url(POSTGRES_URL), IMAGES_DIR, seed=seed)

    app = FastAPI(title="Виртуальная галерея искусства")
    app.state.service = service
    templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
    app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
    app.mount("/media", StaticFiles(directory=str(service.images.directory)), name="media")

    def redirect(selected=None, msg="", error="", q="") -> RedirectResponse:
        params = {k: v for k, v in
                  (("selected", selected), ("msg", msg), ("error", error), ("q", q)) if v not in (None, "")}
        return RedirectResponse("/?" + urlencode(params), status_code=303)

    def read_image(image: UploadFile | None) -> ImageSource | None:
        if image is None or not image.filename:
            return None
        return ImageSource.from_upload(image.file.read(), image.filename)

    @app.exception_handler(GalleryError)
    async def gallery_error_handler(request: Request, exc: GalleryError):
        if isinstance(exc, ArtworkNotFoundError):
            status = 404
        elif isinstance(exc, DatabaseConnectionError):
            status = 503
        else:
            status = 400
        body = f"<h1>Ошибка</h1><p>{html.escape(str(exc))}</p><p><a href='/'>На главную</a></p>"
        return HTMLResponse(body, status_code=status)

    # ------------------------------------------------------------ страницы
    @app.get("/", response_class=HTMLResponse)
    def index(request: Request, q: str = "", selected: int | None = None,
              msg: str = "", error: str = ""):
        artworks = service.list_artworks(q)
        current = None
        if selected is not None:
            try:
                current = service.get_artwork(selected, log_view=True)
            except ArtworkNotFoundError as exc:
                error = str(exc)
        stats = [{"label": day.strftime("%d.%m"), "count": count}
                 for day, count in service.activity_by_day(7)]
        logs = service.recent_logs(60)
        return templates.TemplateResponse(request, "index.html", {
            "artworks": artworks, "current": current, "q": q, "msg": msg, "error": error,
            "stats": stats, "logs": logs,
        })

    @app.get("/about", response_class=HTMLResponse)
    def about(request: Request):
        return templates.TemplateResponse(request, "about.html", {})

    # ------------------------------------------------------------ действия
    @app.post("/artworks")
    def add_artwork(title: str = Form(""), artist: str = Form(""), year: str = Form(""),
                          style: str = Form(""), hall: str = Form(""), description: str = Form(""),
                          image: UploadFile | None = File(None)):
        try:
            art = service.add_artwork(title, artist, year, style, hall, description, read_image(image))
        except GalleryError as exc:
            service.log_event("error", str(exc))
            return redirect(error=str(exc))
        return redirect(selected=art.id, msg=f"Добавлено: {art.title}")

    @app.post("/artworks/{artwork_id}/update")
    def update_artwork(artwork_id: int, title: str = Form(""), artist: str = Form(""),
                             year: str = Form(""), style: str = Form(""), hall: str = Form(""),
                             description: str = Form(""), image: UploadFile | None = File(None)):
        try:
            art = service.update_artwork(artwork_id, title, artist, year, style, hall,
                                         description, read_image(image))
        except GalleryError as exc:
            service.log_event("error", str(exc))
            return redirect(selected=artwork_id, error=str(exc))
        return redirect(selected=art.id, msg=f"Сохранено: {art.title}")

    @app.post("/artworks/{artwork_id}/delete")
    def delete_artwork(artwork_id: int):
        try:
            service.delete_artwork(artwork_id)
        except GalleryError as exc:
            service.log_event("error", str(exc))
            return redirect(error=str(exc))
        return redirect(msg="Произведение удалено")

    @app.get("/export.csv")
    def export_csv():
        service.log_event("export", "Экспорт CSV из веб-версии")
        content = "\ufeff" + service.export_csv()
        return Response(content, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="gallery.csv"'})

    # ------------------------------------------------------------ JSON API
    @app.get("/api/artworks")
    def api_artworks(q: str = Query("")):
        return JSONResponse([a.as_dict() for a in service.list_artworks(q)])

    @app.get("/api/stats")
    def api_stats():
        return {"artworks": service.count_artworks(),
                "activity": [{"date": d.isoformat(), "count": c} for d, c in service.activity_by_day(7)]}

    return app
