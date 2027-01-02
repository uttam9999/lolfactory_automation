import json
import os
import random
import textwrap
import time
import cloudinary
import cloudinary.uploader
import requests
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont

if not hasattr(Image, "ANTIALIAS"):
  Image.ANTIALIAS = Image.LANCZOS

from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip

FB_PAGE_ID = os.environ["FB_PAGE_ID"]
IG_USER_ID = os.environ["IG_USER_ID"]
META_ACCESS_TOKEN = os.environ["META_ACCESS_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]

cloudinary.config(
    cloud_name=os.environ["CLOUDINARY_CLOUD_NAME"],
    api_key=os.environ["CLOUDINARY_API_KEY"],
    api_secret=os.environ["CLOUDINARY_API_SECRET"],
    secure=True,
)

RAW_VIDEO = "raw_clip.mp4"
FINAL_REEL = "lol_factory_reel.mp4"
HISTORY_FILE = "history.json"

TOPICS = [
    "overthinking at 2 AM",
    "broke right after getting paid",
    "avoiding phone calls",
    "fake confidence at work or college",
    "group project freeloaders",
    "friends who say 'on my way' while still in bed",
    "ordering food when there is food at home",
    "gym motivation vs momo cravings",
    "reading a text in your head and forgetting to reply",
    "pretending to understand a technical problem",
    "opening the fridge 5 times expecting new food",
    "WiFi disconnecting at the worst moment",
    "saying 'I will sleep early' and scrolling until 3 AM",
]

REEL_STRUCTURES = [
    "POV: (classic relatable scenario with a sarcastic twist)",
    "Me pretending to... (expectation vs reality)",
    "When someone says... and my last brain cell...",
    "My brain at 3 AM reminding me of...",
]


def load_history():
  """पहिला पोस्ट भइसकेका meme/reel captions history.json बाट लोड गर्छ"""
  if os.path.exists(HISTORY_FILE):
    try:
      with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, list):
          return data
    except Exception as e:
      print("Warning: Could not read history.json:", e)
  return []


def save_history(caption_text):
  """नयाँ पोस्ट भएको reel caption लाई history.json मा सेभ गर्छ (अन्तिम ४० वटा मात्र)"""
  history = load_history()
  history.append(caption_text.strip())
  history = history[-40:]
  with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(history, f, ensure_ascii=False, indent=2)
  print(f"Saved reel caption to {HISTORY_FILE} (total saved: {len(history)})")


def generate_caption():
  """Classic meme tropes लाई twist गरेर fresh, sharp POV / reaction caption बनाउँछ"""
  fallbacks = [
      "POV: Reading a text in your head and replying 3 days later",
      "Me pretending the WiFi didn't just ruin my mood",
      "When someone says 'we need to talk' and you erase your life",
      "Me watching my salary vanish right after rent",
      "POV: Waving back at someone waving behind you",
      "My last two brain cells fighting during a deadline",
  ]
  try:
    client = genai.Client(api_key=GEMINI_API_KEY)
    history = load_history()
    recent_jokes = "\n- ".join(history[-25:]) if history else "None yet"
    chosen_topic = random.choice(TOPICS)
    chosen_structure = random.choice(REEL_STRUCTURES)

    prompt = (
        "You are the funniest meme caption writer on Instagram Reels.\n"
        f"Topic: {chosen_topic}\n"
        f"Format: {chosen_structure}\n\n"
        "Process:\n"
        "1. Silently brainstorm 5 punchy, sarcastic captions inspired by classic viral meme tropes that fit ANY funny animal or reaction clip.\n"
        "2. Pick ONLY the single sharpest, funniest one.\n\n"
        "Rules:\n"
        "- Original wording so it stays copyright-free.\n"
        "- Max 12 words.\n"
        "- No hashtags, no quotes, no emojis, no cliché words like 'Monday' or 'coffee'.\n"
        "- Do NOT repeat any of these past jokes:\n"
        f"- {recent_jokes}\n\n"
        "Output ONLY the winning caption text."
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(temperature=1.15),
    )
    return response.text.strip().strip('"')
  except Exception as e:
    print(f"Gemini temporarily unavailable, using fallback caption: {e}")
    return random.choice(fallbacks)


def download_pixabay_video(output_path=RAW_VIDEO):
  """Pixabay Video API बाट copyright-free रमाइलो भिडियो डाउनलोड गर्छ"""
  keywords = [
      "funny dog",
      "funny cat",
      "laughing",
      "happy dance",
      "cute puppy",
      "monkey",
      "surprised",
      "confused",
      "cat staring",
      "dog running",
      "dramatic",
  ]
  query = random.choice(keywords)
  url = (
      f"https://pixabay.com/api/videos/"
      f"?key={PIXABAY_API_KEY}&q={requests.utils.quote(query)}&per_page=20"
  )
  res = requests.get(url).json()

  hits = res.get("hits", [])
  if not hits:
    raise Exception(f"No Pixabay videos found for query: {query}")

  video = random.choice(hits)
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


def create_caption_image(caption_text, width, output_path="caption_overlay.png"):
  """Pillow बाट टेक्स्ट बक्स इमेज बनाउँछ (ImageMagick चाहिँदैन)"""
  font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
  try:
    font = ImageFont.truetype(font_path, 32)
  except Exception:
    font = ImageFont.load_default()

  wrapped = textwrap.fill(caption_text, width=26)
  box_w = width - 60

  dummy_img = Image.new("RGBA", (box_w, 300), (0, 0, 0, 0))
  dummy_draw = ImageDraw.Draw(dummy_img)
  bbox = dummy_draw.multiline_textbbox(
      (0, 0), wrapped, font=font, spacing=10, align="center"
  )
  text_w = bbox[2] - bbox[0]
  text_h = bbox[3] - bbox[1]
  box_h = text_h + 44

  img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 195))
  draw = ImageDraw.Draw(img)
  x = (box_w - text_w) // 2
  y = 22
  draw.multiline_text(
      (x, y), wrapped, fill="white", font=font, spacing=10, align="center"
  )
  img.save(output_path)
  return output_path


def create_reel(video_path, caption_text, output_path=FINAL_REEL):
  """MoviePy बाट भिडियोलाई 9:16 Vertical (720x1280) Reel बनाएर अडियो र क्याप्सन जोड्छ"""
  clip = VideoFileClip(video_path)
  duration = min(clip.duration, 10)
  clip = clip.subclip(0, duration)

  target_w, target_h = 720, 1280
  clip = clip.resize(height=target_h)
  if clip.w > target_w:
    x_center = clip.w / 2
    clip = clip.crop(x_center=x_center, width=target_w, height=target_h)
  else:
    clip = clip.resize(width=target_w)

  txt_img_path = create_caption_image(caption_text, target_w)
  txt = (
      ImageClip(txt_img_path)
      .set_position(("center", 140))
      .set_duration(duration)
  )

  final = CompositeVideoClip([clip, txt], size=(target_w, target_h))

  audio_dir = "audio"
  audio = None
  if os.path.isdir(audio_dir):
    mp3s = [f for f in os.listdir(audio_dir) if f.lower().endswith(".mp3")]
    print(f"Found mp3 files in audio/: {mp3s}")
    if mp3s:
      audio_path = os.path.join(audio_dir, random.choice(mp3s))
      print(f"Using audio: {audio_path}")
      audio = AudioFileClip(audio_path)
      if audio.duration >= duration:
        audio = audio.subclip(0, duration)
      final = final.set_audio(audio)
    else:
      print("WARNING: No .mp3 files found inside audio/ folder!")
  else:
    print("WARNING: audio/ directory not found!")

  final.write_videofile(
      output_path,
      codec="libx264",
      audio_codec="aac",
      fps=24,
      temp_audiofile="temp-audio.m4a",
      remove_temp=True,
  )
  if audio:
    audio.close()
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


def upload_to_cloudinary(video_path):
  """Instagram को लागि भिडियो Cloudinary मा अपलोड गरेर Public URL र public_id निकाल्छ"""
  print("Uploading reel to Cloudinary...")
  res = cloudinary.uploader.upload(
      video_path,
      resource_type="video",
      folder="lol_factory_reels",
  )
  video_url = res["secure_url"]
  public_id = res["public_id"]
  print("Cloudinary Public URL:", video_url)
  return video_url, public_id


def delete_from_cloudinary(public_id):
  """फ्री स्टोरेज सफा राख्न Cloudinary बाट पुरानो भिडियो डिलिट गर्छ"""
  try:
    res = cloudinary.uploader.destroy(public_id, resource_type="video")
    print("Cloudinary Cleanup Response:", res)
  except Exception as e:
    print(f"Cloudinary cleanup warning (non-critical): {e}")


def upload_instagram_reel(video_url, description):
  """Instagram Graph API बाट Reel अपलोड र Publish गर्छ"""
  full_caption = (
      f"{description}\n\n"
      "Follow @lolfactory_memes for daily laughs!\n"
      "#LOLFactory #Reels #Funny #Memes"
  )
  create_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media"
  res = requests.post(
      create_url,
      data={
          "media_type": "REELS",
          "video_url": video_url,
          "caption": full_caption,
          "share_to_feed": "true",
          "access_token": META_ACCESS_TOKEN,
      },
  ).json()
  print("IG Create Container Response:", res)
  if "id" not in res:
    raise Exception(f"IG Reel container creation failed: {res}")

  container_id = res["id"]

  status_url = f"https://graph.facebook.com/v21.0/{container_id}"
  for attempt in range(20):
    status_res = requests.get(
        status_url,
        params={"fields": "status_code", "access_token": META_ACCESS_TOKEN},
    ).json()
    status = status_res.get("status_code")
    print(f"IG Processing status (attempt {attempt + 1}): {status}")
    if status == "FINISHED":
      break
    if status == "ERROR":
      raise Exception(f"IG Reel processing failed: {status_res}")
    time.sleep(5)
  else:
    raise Exception("IG Reel processing timed out.")

  publish_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media_publish"
  pub_res = requests.post(
      publish_url,
      data={
          "creation_id": container_id,
          "access_token": META_ACCESS_TOKEN,
      },
  ).json()
  print("IG Publish Response:", pub_res)
  if "id" not in pub_res:
    raise Exception(f"IG Reel publish failed: {pub_res}")
  return pub_res["id"]


if __name__ == "__main__":
  caption = generate_caption()
  print("Reel Caption:", caption)
  download_pixabay_video(RAW_VIDEO)
  create_reel(RAW_VIDEO, caption, FINAL_REEL)
  upload_facebook_reel(FINAL_REEL, caption)
  print("Successfully posted Reel to Facebook!")

  reel_url, public_id = upload_to_cloudinary(FINAL_REEL)
  try:
    upload_instagram_reel(reel_url, caption)
    print("Successfully posted Reel to Instagram!")
  finally:
    delete_from_cloudinary(public_id)

  # दुवै प्लेटफर्ममा Reel पोस्ट सफल भएपछि history.json मा सेभ गर्ने
  save_history(caption)
