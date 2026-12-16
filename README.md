# Mis Ojos – Your Visual Assistant

**Point, take a photo, and hear what's in front of you.**

Mis Ojos is a web app for people with low vision. The user takes or uploads a photo and gets a clear, natural description in Spanish, read aloud. It was built for the [ML Empowerment Build Challenge 4.0](https://ml-build-challenge-4.devpost.com/).

## Why

Reading a medicine box, a bill or a street sign is something most of us do without thinking. For people with low vision it can be a daily obstacle, and many assistive tools are expensive or not available in Spanish. Mis Ojos aims to be free, simple and only need a camera.

## Features

- **Two modes**
  - *Describe image*: explains the scene in natural language, with positions from the user's point of view and hazards first, if there are any.
  - *Read text*: reads labels, boxes, documents and signs, starting with the most important information.
- **Natural voice**: the answer is played automatically with a Spanish neural voice (`edge-tts`), with `gTTS` as a fallback.
- **Accessible design**: large text, high contrast and big buttons.
- **Safe by design**: for medicines it only reads what is printed, never suggests doses, and reminds the user to confirm with a pharmacist or a relative. If a photo is unclear, it says so instead of guessing.

## How it works

1. The user takes a photo with the camera or uploads one.
2. The image is resized and sent to the Google Gemini API (multimodal vision) with a system prompt designed for the chosen mode. The prompts ask for speech-like text, since the answer is meant to be heard.
3. The text is converted to audio and shown with the result.

## Tech stack

Python · Streamlit · Google Gemini API (`google-genai`) · edge-tts · gTTS · Pillow

## Run it locally

1. Clone the repo and install the dependencies (Python 3.10+):

   ```bash
   pip install -r requirements.txt
   ```

2. Get a free API key in [Google AI Studio](https://aistudio.google.com/) and create the file `.streamlit/secrets.toml`:

   ```toml
   GEMINI_API_KEY = "your-key-here"
   ```

   You can also set the `GEMINI_API_KEY` environment variable instead. Never commit your key: `secrets.toml` is already in `.gitignore`.

3. Start the app:

   ```bash
   streamlit run app.py
   ```

### Optional settings

| Variable | What it does | Default |
|---|---|---|
| `GEMINI_MODEL` | Gemini model used for the images | `gemini-3.5-flash` |
| `MIS_OJOS_VOICE` | Spanish voice for the audio | `es-EC-AndreaNeural` |

If the default model is not available for your key, set `GEMINI_MODEL` to another Flash model from your AI Studio account.

## Project structure

```
app.py                 # Streamlit app (UI, prompts, Gemini call, audio)
assets/                # Illustrations used in the interface
.streamlit/config.toml # Theme
requirements.txt
```

## Limitations

Mis Ojos is an assistive tool, not a replacement for human judgment or professional advice. It can make mistakes, especially with small, blurry or reflective text. For medicines, always confirm doses and schedules with a pharmacist or a doctor. Photos are processed by the Gemini API, so avoid sensitive documents.

## What's next

- Test with real low-vision users and improve with their feedback.
- History of past results and adjustable voice speed.
- More languages, including Quichua, and a mobile-first version.

## Author

Gabriela Chafla – student of Artificial Intelligence Engineering, Universidad de las Américas (UDLA), Quito, Ecuador.
