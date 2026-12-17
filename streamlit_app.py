"""Dashboard Streamlit untuk memantau relay dan mengirim event simulasi."""

import os
from typing import Any

import requests
import streamlit as st

st.set_page_config(
    page_title="KOST GALAK 3D LIVE",
    page_icon="🏠",
    layout="wide",
)


def setting(name: str, default: str = "") -> str:
    """Baca Streamlit Secrets; gunakan environment variable saat lokal."""
    try:
        value = st.secrets.get(name, os.getenv(name, default))
    except Exception:
        value = os.getenv(name, default)
    return str(value or default).strip()


BACKEND_URL = setting("BACKEND_URL").rstrip("/")
CONTROL_TOKEN = setting("CONTROL_TOKEN")

st.title("🏠 KOST GALAK 3D LIVE")
st.caption("Dashboard monitoring relay TikTok LIVE dan pengujian event overlay.")

if not BACKEND_URL:
    st.error("BACKEND_URL belum diatur.")
    st.markdown(
        "Buka **App settings → Secrets** di Streamlit Community Cloud, lalu isi:\n\n"
        "```toml\nBACKEND_URL = \"https://NAMA-SERVICE.onrender.com\"\n"
        "CONTROL_TOKEN = \"TOKEN_YANG_SAMA_DENGAN_RENDER\"\n```"
    )
    st.stop()


def get_health(url: str) -> tuple[bool, dict[str, Any] | str]:
    try:
        response = requests.get(f"{url}/health", timeout=12)
        response.raise_for_status()
        return True, response.json()
    except requests.RequestException as exc:
        return False, str(exc)
    except ValueError:
        return False, "Respons backend bukan JSON yang valid."


def send_simulation(payload: dict[str, Any]) -> tuple[bool, str]:
    if not CONTROL_TOKEN:
        return False, "CONTROL_TOKEN belum dimasukkan ke Streamlit Secrets."
    try:
        response = requests.post(
            f"{BACKEND_URL}/simulate",
            json=payload,
            headers={"X-Control-Token": CONTROL_TOKEN},
            timeout=12,
        )
        if response.ok:
            return True, "Event simulasi berhasil dikirim ke overlay."
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        return False, f"Backend menjawab {response.status_code}: {detail}"
    except requests.RequestException as exc:
        return False, f"Gagal menghubungi backend: {exc}"


left, right = st.columns([2, 1])
with left:
    st.subheader("Status relay")
with right:
    if st.button("↻ Periksa ulang", use_container_width=True):
        st.cache_data.clear()

ok, health_data = get_health(BACKEND_URL)
if ok:
    st.success("Relay API dapat dihubungi")
    if isinstance(health_data, dict):
        c1, c2, c3 = st.columns(3)
        c1.metric("Status", str(health_data.get("status", "-")))
        c2.metric("Koneksi overlay", str(health_data.get("overlay_connections", 0)))
        c3.metric("TikTok LIVE", "TERHUBUNG" if health_data.get("tiktok_connected") else "BELUM TERHUBUNG")
        st.caption(
            f"Akun TikTok: {health_data.get('tiktok_username', '-')} · "
            f"Kontrol simulasi: {health_data.get('simulation_endpoint', '-')}"
        )
else:
    st.error("Relay belum dapat dihubungi")
    st.code(str(health_data))

st.divider()
st.subheader("Overlay OBS")
st.write("Buka overlay pada browser atau gunakan alamat yang sama sebagai Browser Source OBS.")
st.link_button("BUKA OVERLAY KOST GALAK", BACKEND_URL, use_container_width=True)
st.code(BACKEND_URL, language="text")

st.divider()
st.subheader("Kirim event simulasi")
st.caption("Event uji coba akan muncul pada overlay yang sedang tersambung ke relay.")
if not CONTROL_TOKEN:
    st.warning("Kontrol simulasi terkunci sampai CONTROL_TOKEN diisi di Streamlit Secrets.")

comment_col, gift_col = st.columns(2)
with comment_col:
    st.markdown("**Simulasi komentar / tiket**")
    with st.form("simulate_comment", clear_on_submit=False):
        comment_user = st.text_input("Nama penonton", value="tester_kost")
        comment_text = st.text_input("Isi komentar", value="mau ke kantor")
        comment_submit = st.form_submit_button(
            "Kirim komentar simulasi",
            use_container_width=True,
            disabled=not bool(CONTROL_TOKEN),
        )
    if comment_submit:
        sent, message = send_simulation({
            "type": "tiket",
            "user": comment_user.strip() or "tester_kost",
            "comment": comment_text.strip(),
        })
        (st.success if sent else st.error)(message)

with gift_col:
    st.markdown("**Simulasi gift**")
    with st.form("simulate_gift", clear_on_submit=False):
        gift_user = st.text_input("Nama pengirim gift", value="tester_gift")
        gift_name = st.selectbox(
            "Nama gift",
            ["Rose", "Heart Me", "TikTok", "Perfume", "Galaxy", "Lion"],
        )
        gift_submit = st.form_submit_button(
            "Kirim gift simulasi",
            use_container_width=True,
            disabled=not bool(CONTROL_TOKEN),
        )
    if gift_submit:
        sent, message = send_simulation({
            "type": "gift",
            "user": gift_user.strip() or "tester_gift",
            "gift": gift_name,
        })
        (st.success if sent else st.error)(message)

st.divider()
st.info(
    "Catatan: status Relay API online hanya memastikan server aktif. "
    "Itu belum otomatis membuktikan akun TikTok sedang LIVE atau listener berhasil tersambung. "
    "Periksa log Render dan uji event melalui panel simulasi."
)
