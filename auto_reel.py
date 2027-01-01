import os
import random
import requests
from google import genai
from PIL import Image

if not hasattr(Image, "ANTIALIAS"):
  Image.ANTIALIAS = Image.LANCZOS

from moviepy.editor import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip

FB_PAGE_ID = os.environ["FB_PAGE_ID"]
META_ACCESS_TOKEN = os.environ["META_ACCESS_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]

RAW_VIDEO = "raw_clip.mp4"
FINAL_REEL = "lol_factory_reel.mp4"


def generate_caption():
  """Gemini बाट छोटो रमाइलो क्याप्सन बनाउँछ, सर्भर व्यस्त भए fallback क्याप्सन प्रयोग गर्छ"""
  fallbacks = [
      "When confidence is high but gravity wins",
      "Me trying to act normal in public",
      "Expectation vs reality hitting too hard today",
      "That moment you know you messed up",
      "My last two brain cells working overtime",
  ]
  try:
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = (
        "Write ONE very short, funny, relatable meme caption for a funny fail/clumsy "
        "video reel on a page named 'LOL Factory'. Max 10 words. "
        "No hashtags, no quotes, no emojis."
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text.strip().strip('"')
  except Exception as e:
    print(f"Gemini temporarily unavailable, using fallback caption: {e}")
    return random.choice(fallbacks)


def download_pixabay_video(output_path=RAW_VIDEO):
  """Pixabay Video API बाट copyright-free रमाइलो भिडियो डाउनलोड गर्छ"""
  keywords = ["funny", "laughing", "clumsy", "surprise", "fail", "dog funny"]
  query = random.choice(keywords)
  url = (
      f"https://pixabay.com/api/videos/"
      f"?key={PIXABAY_API_KEY}&q={requests.utils.quote(query)}&per_page=10"
  )
  res = requests.get(url).json()

  hits = res.get("hits", [])
  if not hits:
    raise Exception(f"No Pixabay videos found for query: {query}")

  video = random.choice(hits)
  # छिटो डाउनलोड र प्रोसेस हुन 'small' वा 'medium' भिडियो छान्ने
  video_url = (
      video["videos"].get("small", {}).get("url")
      or video["videos"]["medium"]["url"]
  )

  print(f"Downloading Pixabay video ({query}): {video_url}")
  r = requests.get(video_url, stream=True)
  with open(output_path, "wb") as f:
    for chunk in r.iter_content(chunk_size=1024 * 1024):
      if chunk:
        f.write(chunk)
  return output_path


def create_reel(video_path, caption_text, output_path=FINAL_REEL):
  """MoviePy बाट भिडियो काटेर audio/ फोल्डरको .mp3 र क्याप्सन मिसाइ Reel बनाउँछ"""
  clip = VideoFileClip(video_path)
  duration = min(clip.duration, 10)
  clip = clip.subclip(0, duration).resize(width=720)

  # audio/ फोल्डरबाटै अनियमित .mp3 छान्ने
  audio_dir = "audio"
  if os.path.isdir(audio_dir):
    mp3s = [f for f in os.listdir(audio_dir) if f.lower().endswith(".mp3")]
    if mp3s:
      audio_path = os.path.join(audio_dir, random.choice(mp3s))
      print(f"Using audio: {audio_path}")
      audio = AudioFileClip(audio_path).subclip(0, duration)
      clip = clip.set_audio(audio)

  # भिडियोको माथि सरल टेक्स्ट क्याप्सन राख्ने
  txt = (
      TextClip(
          caption_text,
          fontsize=34,
          color="white",
          bg_color="black",
          size=(clip.w - 60, None),
          method="caption",
      )
      .set_position(("center", 80))
      .set_duration(duration)
  )

  final = CompositeVideoClip([clip, txt])
  final.write_videofile(output_path, codec="libx264", audio_codec="aac", fps=24)
  clip.close()
  final.close()
  print(f"Reel saved to {output_path}")


def upload_facebook_reel(video_path, description):
  """Facebook Page मा भिडियो सिधै अपलोड गर्छ"""
  url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/videos"
  with open(video_path, "rb") as video_file:
    res = requests.post(
        url,
        data={
            "description": (
                f"{description}\n\n"
                "Follow LOL Factory for daily laughs!\n"
                "#LOLFactory #Reels #Funny #Memes"
            ),
            "access_token": META_ACCESS_TOKEN,
        },
        files={"source": video_file},
    ).json()
  print("Facebook Video Response:", res)
  if "id" not in res:
    raise Exception(f"Facebook video upload failed: {res}")
  return res["id"]


if __name__ == "__main__":
  caption = generate_caption()
  print("Reel Caption:", caption)
  download_pixabay_video(RAW_VIDEO)
  create_reel(RAW_VIDEO, caption, FINAL_REEL)
  upload_facebook_reel(FINAL_REEL, caption)
  print("Successfully posted Reel to Facebook!")
