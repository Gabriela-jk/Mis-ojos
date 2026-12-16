import base64
import hashlib
import html
import inspect
import io
import os
from pathlib import Path

import edge_tts
import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS
from PIL import Image

# Si este modelo no te funciona, cámbialo por otro "flash" de tu lista
# (por ejemplo "gemini-2.5-flash") o define la variable GEMINI_MODEL.
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")

# Voz del audio. Otras opciones en español: "es-EC-LuisNeural" (hombre, Ecuador),
# "es-MX-DaliaNeural", "es-CO-SalomeNeural", "es-ES-ElviraNeural".
VOICE = os.environ.get("MIS_OJOS_VOICE", "es-EC-AndreaNeural")
VOICE_RATE = "-5%"  # un poco más lenta para que se entienda mejor

ASSETS = Path(__file__).parent / "assets"

BASE_PROMPT = (
    "Eres Mis Ojos, una amiga que ayuda a una persona con baja visión a entender lo que "
    "tiene enfrente. Tu respuesta se va a leer en voz alta, así que debe sonar como una "
    "persona hablando con naturalidad y calidez, no como un informe ni una ficha técnica. "
)

MODES = {
    "describe": {
        "title": "Describir imagen",
        "hint": "Identificar objetos y lugares.",
        "icon": ":material/visibility:",
        "prompt": BASE_PROMPT
        + (
            "Empieza con una frase que diga, en general, qué se ve (por ejemplo: "
            "'Es una cocina pequeña con...' o 'Es un dibujo en blanco y negro de...'). "
            "Sigue con lo más importante en frases fluidas y conectadas, sin enumerar. "
            "Ubica las cosas desde el punto de vista de quien mira la foto (a tu izquierda, "
            "al centro, al fondo), sin enredos como 'a la izquierda del objeto'. "
            "Si hay texto visible, léelo tal cual y di dónde está, sin traducirlo ni inventarlo. "
            "Si hay un peligro u obstáculo real (escalones, huecos, vehículos, cosas en el "
            "piso), dilo primero y con claridad. Si no hay ninguno, no lo menciones y nunca "
            "digas que no hay peligros. "
            "Si es una ilustración, un meme o una captura de pantalla, dilo y cuenta el tono "
            "o el chiste en una frase. "
            "Si la foto está oscura o borrosa, dilo y sugiere tomarla de nuevo. "
            "No adivines quién es una persona: describe cómo se ve y qué hace. "
            "Escribe en español natural, sin listas, sin símbolos y sin formato, "
            "entre 3 y 6 frases y máximo 120 palabras."
        ),
    },
    "read": {
        "title": "Leer textos",
        "hint": "Etiquetas, cajas y documentos.",
        "icon": ":material/description:",
        "prompt": BASE_PROMPT
        + (
            "Se te mostrará una etiqueta, caja, documento o letrero. "
            "Empieza diciendo qué es (por ejemplo: 'Es una caja de una medicina' o 'Es una "
            "factura'). Luego lee lo más importante primero: el nombre, para qué sirve, la "
            "fecha de vencimiento y las advertencias, y después el resto. "
            "Lee fechas y cantidades como las diría una persona. "
            "Si es un medicamento, lee únicamente lo que está impreso y termina con una frase "
            "breve recordando que se confirme con un farmacéutico o un familiar antes de "
            "tomarlo. Nunca recomiendes dosis ni interpretes. "
            "Si algo no se lee bien, dilo con claridad en lugar de adivinar y sugiere repetir "
            "la foto con más luz, más cerca y sin reflejos. "
            "Escribe en español natural, sin listas, sin símbolos y sin formato, "
            "máximo 150 palabras."
        ),
    },
}

SOURCES = {
    "camera": {"title": "Tomar foto", "icon": ":material/photo_camera:"},
    "upload": {"title": "Subir foto", "icon": ":material/upload:"},
}

# Ícono de ojo de líneas limpias (amarillo sobre el cuadro morado del logo).
EYE_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="#F8CC60" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>'
    '<circle cx="12" cy="12" r="3"/></svg>'
)

# Streamlit cambió use_container_width por width="stretch" en versiones nuevas.
if "width" in inspect.signature(st.button).parameters:
    STRETCH = {"width": "stretch"}
else:
    STRETCH = {"use_container_width": True}


def svg_uri(name: str):
    path = ASSETS / name
    if not path.exists():
        return None
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()


def get_api_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.environ.get("GEMINI_API_KEY")


@st.cache_resource
def get_client(api_key: str):
    return genai.Client(api_key=api_key)


def prepare_image(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((1568, 1568))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def analyze(client, image_bytes: bytes, prompt: str) -> str:
    response = client.models.generate_content(
        model=MODEL,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
            "Mira esta imagen y responde siguiendo tus instrucciones.",
        ],
        config=types.GenerateContentConfig(system_instruction=prompt),
    )
    return (response.text or "").strip()


def to_audio(text: str) -> bytes:
    """Voz neuronal natural; si falla (sin internet o servicio caído), usa gTTS."""
    try:
        communicate = edge_tts.Communicate(text, VOICE, rate=VOICE_RATE)
        data = b"".join(
            chunk["data"] for chunk in communicate.stream_sync() if chunk["type"] == "audio"
        )
        if data:
            return data
    except Exception:
        pass
    buf = io.BytesIO()
    gTTS(text=text, lang="es", tld="com.mx").write_to_fp(buf)
    return buf.getvalue()


def set_state(key: str, value: str):
    st.session_state[key] = value


try:
    st.set_page_config(page_title="Mis Ojos", page_icon=":material/visibility:", layout="centered")
except Exception:
    st.set_page_config(page_title="Mis Ojos", layout="centered")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    /* Tipografía: se aplica a textos, NO a los íconos (si no, los íconos salen como palabras) */
    .stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp button, .stApp input, .stApp textarea, .stMarkdown {
        font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
    }
    [data-testid="stIconMaterial"], .material-symbols-rounded {
        font-family: 'Material Symbols Rounded' !important;
        font-weight: normal !important;
    }

    .stApp {background: #F7EFEE;}
    [data-testid="stHeader"] {background: transparent;}
    .block-container {max-width: 720px; padding-top: 1.6rem; padding-bottom: 3rem;}

    /* Encabezado */
    .brand {display: flex; align-items: center; gap: 14px; margin-bottom: 1rem;}
    .brand-logo {
        width: 58px; height: 58px; border-radius: 18px; background: #594C63;
        display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    }
    .brand-logo svg {width: 32px; height: 32px;}
    .brand-title {font-size: 2rem; font-weight: 800; line-height: 1.1; color: #3E3347;}
    .brand-sub {font-size: 1.05rem; color: #6E6277;}

    /* Banner coral con ilustración */
    .hero {
        display: flex; align-items: center; justify-content: space-between; gap: 12px;
        background: #F77B7E; border-radius: 28px; padding: 1.3rem 1.5rem;
        margin-bottom: 1rem; overflow: hidden;
    }
    .hero-title {font-size: 1.55rem; font-weight: 800; color: #3E3347; line-height: 1.25;}
    .hero-sub {margin-top: 0.5rem; font-size: 1.05rem; font-weight: 500; color: #3E3347;}
    .hero-img {height: 150px; flex-shrink: 0;}
    @media (max-width: 520px) {.hero-img {height: 105px;} .hero-title {font-size: 1.25rem;}}

    /* Tarjetas */
    [class*="st-key-card_"] {
        background: #FFFFFF; border-radius: 28px; padding: 1.5rem 1.4rem 1.3rem;
        box-shadow: 0 4px 20px rgba(89, 76, 99, 0.10); margin-bottom: 1rem;
    }
    .st-key-card_result {background: #F8CC60;}
    .card-title {font-size: 1.4rem; font-weight: 800; color: #3E3347; margin-bottom: 0.2rem;}
    .card-sub {color: #6E6277; margin-bottom: 0.9rem; font-size: 1.05rem;}
    .st-key-card_result .card-title {color: #3E3347;}
    .hint {color: #6E6277; font-size: 0.95rem; margin-top: 0.35rem; padding-left: 0.3rem;}

    /* Botones: morado = elegido, lila claro = opción */
    [data-testid="stButton"], .stButton {width: 100% !important;}
    [data-testid="stButton"] button, .stButton button {
        width: 100% !important; min-height: 3.6rem; border-radius: 18px; border: none;
        font-size: 1.1rem; font-weight: 700; padding: 0.8rem 1rem;
    }
    [data-testid="stButton"] button *, .stButton button * {color: inherit !important;}
    [data-testid="stButton"] button[kind="primary"],
    [data-testid="stButton"] button[data-testid="stBaseButton-primary"] {
        background: #594C63; color: #FFFFFF;
    }
    [data-testid="stButton"] button[kind="primary"]:hover,
    [data-testid="stButton"] button[data-testid="stBaseButton-primary"]:hover {
        background: #3E3347; color: #FFFFFF;
    }
    [data-testid="stButton"] button[kind="primary"] [data-testid="stIconMaterial"],
    [data-testid="stButton"] button[data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"] {
        color: #F8CC60 !important;
    }
    [data-testid="stButton"] button[kind="secondary"],
    [data-testid="stButton"] button[data-testid="stBaseButton-secondary"] {
        background: #F2ECF3; color: #594C63;
    }
    [data-testid="stButton"] button[kind="secondary"]:hover,
    [data-testid="stButton"] button[data-testid="stBaseButton-secondary"]:hover {
        background: #E6DCE8; color: #594C63;
    }
    /* Botón de acción principal: amarillo con texto oscuro (alto contraste) */
    .st-key-btn_analyze button {background: #F8CC60 !important; color: #3E3347 !important;}
    .st-key-btn_analyze button:hover {background: #F2BE3D !important;}
    .st-key-btn_analyze button:disabled {background: #EFE3C2 !important; opacity: 0.8;}

    /* Cámara y subida de archivos */
    [data-testid="stCameraInput"] > div, [data-testid="stCameraInput"] img,
    [data-testid="stCameraInput"] video {border-radius: 22px; overflow: hidden;}
    [data-testid="stFileUploaderDropzone"] {
        border: 2px dashed #DEAEB0; border-radius: 22px; background: #FCF7F7; padding: 1.6rem;
    }
    [data-testid="stImage"] img {border-radius: 22px;}
    .empty-state {text-align: center; padding: 0.2rem 0 1rem;}
    .empty-state img {width: 60%; max-width: 240px;}
    .empty-state .empty-title {font-weight: 800; color: #3E3347; margin-top: 0.4rem; font-size: 1.15rem;}

    /* Resultado */
    .result {
        font-size: 1.45rem; line-height: 1.7; color: #2B2231; background: #FFFFFF;
        border-radius: 22px; padding: 1.2rem 1.4rem; margin: 0.4rem 0 0.9rem;
    }
    .st-key-card_result p {color: #3E3347;}
    [data-testid="stAudio"] audio {width: 100%; border-radius: 16px;}
    </style>
    """,
    unsafe_allow_html=True,
)

# Estado inicial
st.session_state.setdefault("mode", "describe")
st.session_state.setdefault("source", "camera")

# Encabezado
st.markdown(
    f"""
    <div class="brand">
        <div class="brand-logo">{EYE_SVG}</div>
        <div>
            <div class="brand-title">Mis Ojos</div>
            <div class="brand-sub">Tu asistente visual inteligente</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Banner con ilustración
hero_img = svg_uri("tomar-foto.svg")
hero_img_tag = f'<img class="hero-img" src="{hero_img}" alt="">' if hero_img else ""
st.markdown(
    f"""
    <div class="hero">
        <div>
            <div class="hero-title">Apunta, toma la foto y te cuento qué hay.</div>
            <div class="hero-sub">Descripciones claras, en voz alta, de lo que tienes enfrente.</div>
        </div>
        {hero_img_tag}
    </div>
    """,
    unsafe_allow_html=True,
)

api_key = get_api_key()
if not api_key:
    st.error("Falta la clave GEMINI_API_KEY (variable de entorno o secrets de Streamlit).")
    st.stop()

client = get_client(api_key)

# Tarjeta 1: qué necesita
with st.container(key="card_mode"):
    st.markdown('<div class="card-title">¿En qué puedo ayudarte?</div>', unsafe_allow_html=True)
    st.markdown('<div class="card-sub">Selecciona lo que necesitas hacer.</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    for col, (mode_id, m) in zip(cols, MODES.items()):
        with col:
            st.button(
                m["title"],
                icon=m["icon"],
                key=f"btn_mode_{mode_id}",
                type="primary" if st.session_state.mode == mode_id else "secondary",
                on_click=set_state,
                args=("mode", mode_id),
                **STRETCH,
            )
            st.markdown(f'<div class="hint">{m["hint"]}</div>', unsafe_allow_html=True)

mode = st.session_state.mode

# Tarjeta 2: la foto
with st.container(key="card_photo"):
    st.markdown('<div class="card-title">Captura una imagen</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="card-sub">Toma una foto o selecciónala desde tu dispositivo.</div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(2)
    for col, (src_id, s) in zip(cols, SOURCES.items()):
        with col:
            st.button(
                s["title"],
                icon=s["icon"],
                key=f"btn_src_{src_id}",
                type="primary" if st.session_state.source == src_id else "secondary",
                on_click=set_state,
                args=("source", src_id),
                **STRETCH,
            )

    # Solo se crea UN widget a la vez: la cámara se apaga al elegir "Subir foto".
    if st.session_state.source == "camera":
        photo = st.camera_input("Apunta al objeto y toma la foto", label_visibility="collapsed")
    else:
        upload_img = svg_uri("subir-foto.svg")
        photo = st.file_uploader(
            "Elige una imagen", type=["jpg", "jpeg", "png"], label_visibility="collapsed"
        )
        if photo is not None:
            st.image(photo)
        elif upload_img:
            st.markdown(
                f"""
                <div class="empty-state">
                    <img src="{upload_img}" alt="">
                    <div class="empty-title">Agrega una fotografía</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    photo_bytes = photo.getvalue() if photo is not None else None
    current_key = (
        hashlib.md5(photo_bytes).hexdigest() + "|" + mode if photo_bytes is not None else None
    )

    if st.button(
        "Analizar imagen",
        icon=":material/auto_awesome:",
        key="btn_analyze",
        disabled=photo is None,
        **STRETCH,
    ):
        with st.spinner("Mirando la imagen..."):
            try:
                text = analyze(client, prepare_image(photo_bytes), MODES[mode]["prompt"])
                try:
                    audio = to_audio(text)
                except Exception:
                    audio = None
                st.session_state["result"] = {
                    "key": current_key,
                    "text": text,
                    "audio": audio,
                    "played": False,
                }
            except Exception as e:
                st.session_state["result"] = None
                st.error("No pude analizar la imagen. Intenta de nuevo en unos segundos.")
                with st.expander("Detalles técnicos"):
                    st.code(str(e))

# Tarjeta 3: resultado
with st.container(key="card_result"):
    st.markdown('<div class="card-title">Resultado</div>', unsafe_allow_html=True)
    res = st.session_state.get("result")
    # Solo se muestra si corresponde a la foto y al modo actuales.
    if res and res["key"] == current_key:
        safe = html.escape(res["text"]).replace("\n", "<br>")
        st.markdown(f'<div class="result">{safe}</div>', unsafe_allow_html=True)
        if res["audio"]:
            autoplay = not res["played"]
            try:
                st.audio(res["audio"], format="audio/mp3", autoplay=autoplay)
            except TypeError:
                st.audio(res["audio"], format="audio/mp3")
            res["played"] = True
    else:
        st.markdown(":material/auto_awesome: Tu descripción aparecerá aquí.")

st.caption(
    "Esta herramienta orienta y no reemplaza el criterio de una persona. "
    "Para medicinas, confirma siempre con un farmacéutico o un familiar."
)
