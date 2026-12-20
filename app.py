import json
import os
import streamlit as st
from google import genai
from google.genai import types

# Check AI Studio for the current free Flash model name if this one isn't available
MODEL = "gemini-3.5-flash-lite"

st.set_page_config(page_title="Story-to-Promo Toolkit")

# API key: environment variable first, then Streamlit secrets
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    try:
        API_KEY = st.secrets["GEMINI_API_KEY"]
    except Exception:
        API_KEY = None

PROMPT = """You are a content marketing assistant for an Indian audio and video storytelling platform.

Read the story below and return ONLY valid JSON with exactly these keys:
- "synopsis": 3 sentences. Do not reveal the ending.
- "genre_tags": a list of 3 short tags.
- "mood": one word.
- "cliffhanger_hook": one punchy line under 20 words that makes people want the next episode.
- "captions": a list of 3 social media captions, each under 150 characters.

Rules:
- Use only facts that appear in the story. Do not invent characters or events.
- Write every value in {language}. If Hindi, use natural, conversational Hindi (Devanagari), not a literal translation.

Story:
{story}
"""


def generate_pack(story: str, language: str) -> dict:
    client = genai.Client(api_key=API_KEY)
    response = client.models.generate_content(
        model=MODEL,
        contents=PROMPT.format(language=language, story=story),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    return json.loads(response.text)


def pack_to_text(pack: dict) -> str:
    lines = [
        "SYNOPSIS",
        pack.get("synopsis", ""),
        "",
        "TAGS: " + ", ".join(pack.get("genre_tags", [])),
        "MOOD: " + str(pack.get("mood", "")),
        "",
        "CLIFFHANGER HOOK",
        pack.get("cliffhanger_hook", ""),
        "",
        "CAPTIONS",
    ]
    for i, c in enumerate(pack.get("captions", []), 1):
        lines.append(f"{i}. {c}")
    return "\n".join(lines)

# UI section
st.title("AI Story-to-Promo Toolkit")
st.caption("Paste a short story or micro-drama script and get a promo content pack.")

language = st.selectbox("Output language", ["English", "Hindi"])
story = st.text_area("Story or script", height=250)

if st.button("Generate"):
    if len(story.strip()) < 50:
        st.warning("Please paste at least a few sentences of the story.")
    elif not API_KEY:
        st.error("API key not found. Set GEMINI_API_KEY first.")
    else:
        with st.spinner("Generating..."):
            try:
                pack = generate_pack(story, language)
            except json.JSONDecodeError:
                st.error("The model returned invalid JSON. Please try again.")
            except Exception as e:
                st.error(f"Something went wrong: {e}")
            else:
                st.subheader("Synopsis")
                st.write(pack.get("synopsis", ""))

                st.subheader("Tags and mood")
                tags = ", ".join(pack.get("genre_tags", []))
                mood = str(pack.get("mood", ""))
                st.write(f"{tags} | {mood}")

                st.subheader("Cliffhanger hook")
                st.write(pack.get("cliffhanger_hook", ""))

                st.subheader("Social captions")
                for c in pack.get("captions", []):
                    st.write(f"- {c}")

                st.download_button(
                    "Download pack",
                    pack_to_text(pack),
                    file_name="promo_pack.txt",
                )