import os
import tomllib

from google import genai


def leer_clave():
    clave = os.environ.get("GEMINI_API_KEY")
    if clave:
        return clave
    ruta = os.path.join(".streamlit", "secrets.toml")
    if os.path.exists(ruta):
        with open(ruta, "rb") as f:
            return tomllib.load(f).get("GEMINI_API_KEY")
    return None


clave = leer_clave()
if not clave:
    raise SystemExit("No encontré GEMINI_API_KEY (ni en el entorno ni en .streamlit/secrets.toml).")

client = genai.Client(api_key=clave)

print("Modelos que aceptan generateContent con tu clave:\n")
for m in client.models.list():
    acciones = m.supported_actions or []
    if "generateContent" in acciones:
        print(m.name.replace("models/", ""))
