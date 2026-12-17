"""FastAPI relay untuk KOST GALAK 3D LIVE.

Menerima komentar/gift TikTok LIVE melalui TikTokLive, lalu meneruskannya
ke overlay browser melalui WebSocket /ws.
"""

import asyncio
import logging
import os
import secrets
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, WebSocket
from fastapi.responses import FileResponse
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, GiftEvent

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("kost-galak-relay")

app = FastAPI(
    title="KOST GALAK 3D LIVE Relay",
    description="Relay event TikTok LIVE ke overlay 3D melalui WebSocket.",
    version="1.0.0",
)

BASE_DIR = Path(__file__).resolve().parent
OVERLAY_FILE = BASE_DIR / "overlay.html"

clients: list[WebSocket] = []
mode_jam_sibuk_until = 0.0
TIKTOK_USERNAME = os.getenv("TIKTOK_USERNAME", "@alvn.xd").strip()
CONTROL_TOKEN = os.getenv("CONTROL_TOKEN", "").strip()

client = TikTokLiveClient(unique_id=TIKTOK_USERNAME)
_tiktok_task: asyncio.Task[Any] | None = None

KATA_DIIZINKAN = [
    "kantor", "kerja", "pulang", "kampung", "nenek", "sakit", "sekolah", "kampus",
    "kuliah", "belanja", "pasar", "rumah", "keluarga", "ibu", "bapak", "adik",
    "kakak", "teman", "kondangan", "wisuda", "liburan", "dinas", "interview",
    "kontrol", "dokter", "reuni", "nikahan",
]
KATA_DITOLAK = [
    "bulan", "mars", "tidur", "mimpi", "mantan", "game", "malas", "nggak tau",
    "gatau", "bebas", "iseng", "coba-coba", "nyanyi", "pacaran",
]


def nilai_tiket(alasan: str) -> tuple[str, str]:
    teks = alasan.lower().strip()
    if len(teks) < 4:
        return "TOLAK", "Tiket kosong atau terlalu pendek, dek."
    for kata in KATA_DITOLAK:
        if kata in teks:
            return "TOLAK", f"Alasan '{kata}' tidak valid untuk naik kereta ini."
    for kata in KATA_DIIZINKAN:
        if kata in teks:
            return "IZINKAN", f"Alasan '{kata}' masuk akal. Silakan naik."
    return "IZINKAN", "Alasan diterima."


async def broadcast(msg: dict[str, Any]) -> None:
    """Kirim event ke seluruh Browser Source yang sedang tersambung."""
    for ws in list(clients):
        try:
            await ws.send_json(msg)
        except Exception:
            if ws in clients:
                clients.remove(ws)


@client.on(GiftEvent)
async def on_gift(event: GiftEvent) -> None:
    global mode_jam_sibuk_until
    mode_jam_sibuk_until = asyncio.get_running_loop().time() + 120
    await broadcast({
        "type": "gift",
        "user": event.user.nickname,
        "gift": event.gift.name,
    })


@client.on(CommentEvent)
async def on_comment(event: CommentEvent) -> None:
    global mode_jam_sibuk_until
    alasan = event.comment.strip()
    if asyncio.get_running_loop().time() < mode_jam_sibuk_until:
        keputusan, alasan_keputusan = "IZINKAN", "Jam sibuk: semua tiket distempel."
    else:
        keputusan, alasan_keputusan = nilai_tiket(alasan)

    await broadcast({
        "type": "tiket",
        "user": event.user.nickname,
        "alasan": alasan,
        "decision": keputusan,
        "reason": alasan_keputusan,
    })


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    clients.append(ws)
    logger.info("Overlay tersambung. Total koneksi: %s", len(clients))
    try:
        while True:
            # Overlay mengirim frame kosong/ping agar koneksi tetap aktif.
            await ws.receive_text()
    except Exception:
        pass
    finally:
        if ws in clients:
            clients.remove(ws)
        logger.info("Overlay terputus. Total koneksi: %s", len(clients))


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    if not OVERLAY_FILE.is_file():
        raise HTTPException(status_code=500, detail="overlay.html tidak ditemukan")
    return FileResponse(OVERLAY_FILE)


@app.get("/health")
async def health() -> dict[str, Any]:
    task_state = "belum_dimulai"
    if _tiktok_task is not None:
        task_state = "selesai_atau_gagal" if _tiktok_task.done() else "berjalan"

    return {
        "status": "online",
        "project": "KOST GALAK 3D LIVE",
        "tiktok_username": TIKTOK_USERNAME,
        "tiktok_listener_task": task_state,
        "tiktok_connected": bool(getattr(client, "connected", False)),
        "overlay_connections": len(clients),
        "simulation_endpoint": "aktif" if CONTROL_TOKEN else "nonaktif_belum_ada_CONTROL_TOKEN",
    }


def verify_control_token(supplied_token: str) -> None:
    if not CONTROL_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="Kontrol simulasi belum diaktifkan. Atur CONTROL_TOKEN pada backend.",
        )
    if not supplied_token or not secrets.compare_digest(supplied_token, CONTROL_TOKEN):
        raise HTTPException(status_code=401, detail="CONTROL_TOKEN tidak valid")


@app.post("/simulate")
async def simulate(
    body: dict[str, Any],
    x_control_token: str = Header(default="", alias="X-Control-Token"),
) -> dict[str, bool]:
    """Kirim event uji coba dari dashboard. Wajib memakai X-Control-Token."""
    verify_control_token(x_control_token)

    if body.get("type") == "gift":
        await broadcast({
            "type": "gift",
            "user": body.get("user", "tester"),
            "gift": body.get("gift", "Rose"),
        })
    else:
        await broadcast({
            "type": "tiket",
            "user": body.get("user", "tester"),
            "alasan": body.get("comment", "mau ke kantor"),
            "decision": body.get("decision", "IZINKAN"),
            "reason": body.get("reason", "Simulasi dari dashboard"),
        })
    return {"ok": True}


async def run_tiktok_listener() -> None:
    """Jalankan listener tanpa membuat kegagalan TikTok mematikan API relay."""
    try:
        logger.info("Memulai TikTokLive listener untuk %s", TIKTOK_USERNAME)
        # connect() menunggu sampai koneksi LIVE berakhir. Berbeda dengan
        # start(), method ini tidak langsung selesai setelah membuat task internal.
        await client.connect()
        logger.info("TikTokLive listener berhenti.")
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception(
            "TikTokLive listener gagal/terputus. API overlay tetap berjalan; "
            "periksa username, status LIVE, dan log deploy."
        )


@app.on_event("startup")
async def startup() -> None:
    global _tiktok_task
    _tiktok_task = asyncio.create_task(run_tiktok_listener())
    logger.info("KOST GALAK relay siap. TikTok username: %s", TIKTOK_USERNAME)


@app.on_event("shutdown")
async def shutdown() -> None:
    try:
        if bool(getattr(client, "connected", False)):
            await client.disconnect()
    except Exception:
        logger.exception("Gagal memutus TikTokLive client dengan bersih.")

    if _tiktok_task and not _tiktok_task.done():
        _tiktok_task.cancel()
        try:
            await _tiktok_task
        except asyncio.CancelledError:
            pass
