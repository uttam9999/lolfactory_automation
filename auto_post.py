import json
import os
import random
import textwrap
import time
from datetime import datetime
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types

# Environment variables (GitHub Secrets बाट आउँछन्)
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
IG_USER_ID = os.environ["IG_USER_ID"]
META_ACCESS_TOKEN = os.environ["META_ACCESS_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

IMAGE_PATH = "lol_factory_meme.png"
HISTORY_FILE = "history.json"

# हरेक पोस्टमा पालैपालो आउने आकर्षक Gradient रङहरू
GRADIENTS = [
    ((15, 23, 42), (88, 28, 135)),     # Dark Navy -> Purple
    ((17, 24, 39), (14, 116, 144)),    # Charcoal -> Teal
    ((30, 27, 75), (190, 24, 93)),     # Indigo -> Pink
    ((20, 83, 45), (15, 118, 110)),    # Forest -> Emerald
    ((67, 20, 7), (180, 83, 9)),       # Deep Brown -> Amber
    ((15, 23, 42), (37, 99, 235)),     # Slate -> Royal Blue
]

# Diverse topics ताकि joke repeat नहोस्
TOPICS = [
    "overthinking at 2 AM",
    "broke right after getting paid",
    "avoiding phone calls",
    "fake confidence at work or college",
    "group project freeloaders",
    "friends who say 'on my way' while still in bed",
    "ordering food when there is food at home",
    "gym motivation vs momo cravings",
    "reading a text in your head and forgetting to reply for 3 days",
    "pretending to understand a technical problem",
    "strict parents logic",
    "opening the fridge 5 times expecting new food",
    "rehearsing an argument in the shower",
    "WiFi disconnecting right when something gets important",
    "saying 'I will sleep early tonight' and scrolling until 3 AM",
]

# Classic viral meme structures (copyright-free remix को लागि)
MEME_STRUCTURES = [
    "classic 'expectation vs reality' twist",
    "turning a famous proverb or common life advice into a cynical joke",
    "starting like a serious motivational quote, then ruining it with a brutally honest punchline",
    "fake scientific fact or 'studies show' parody",
    "comparing how I act in public vs alone in my room",
    "dramatic movie-trailer setup for a ridiculously minor daily problem",
    "customer service / corporate email tone applied to personal life or friends",
]


def load_history():
  """पहिला पोस्ट भइसकेका meme हरू history.json बाट लोड गर्छ"""
  if os.path.exists(HISTORY_FILE):
    try:
      with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, list):
          return data
    except Exception as e:
      print("Warning: Could not read history.json:", e)
  return []


def save_history(joke_text):
  """नयाँ पोस्ट भएको meme लाई history.json मा सेभ गर्छ (अन्तिम ४० वटा मात्र)"""
  history = load_history()
  history.append(joke_text.strip())
  history = history[-40:]
  with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(history, f, ensure_ascii=False, indent=2)
  print(f"Saved joke to {HISTORY_FILE} (total saved: {len(history)})")


def generate_joke():
  """Gemini API बाट classic joke premise लाई twist गरेर fresh, copyright-free joke बनाउँछ"""
  client = genai.Client(api_key=GEMINI_API_KEY)

  history = load_history()
  recent_jokes = "\n- ".join(history[-25:]) if history else "None yet"
  chosen_topic = random.choice(TOPICS)
  chosen_structure = random.choice(MEME_STRUCTURES)

  prompt = (
      "You are the funniest, sharpest meme writer on X/Twitter.\n"
      f"Topic: {chosen_topic}\n"
      f"Comedy Structure (inspired by classic viral meme formats): {chosen_structure}\n\n"
      "Process:\n"
      "1. Silently brainstorm 5 completely different jokes that take a universally known, popular joke trope or saying and twist it with a fresh, unexpected punchline.\n"
      "2. Pick ONLY the single sharpest, funniest, most viral-worthy one.\n\n"
      "Rules:\n"
      "- Write original wording so it stays copyright-free (do NOT copy existing famous tweets verbatim).\n"
      "- Keep it under 26 words (max 2-3 short lines).\n"
      "- Dry, sarcastic, punchy English.\n"
      "- Do NOT use cliché words like 'adulting', 'Monday', 'coffee', or 'relatable'.\n"
      "- Do NOT include hashtags, emojis, quotes, numbering, or explanations.\n"
      "- Do NOT repeat any of these previous jokes or ideas:\n"
      f"- {recent_jokes}\n\n"
      "Output ONLY the final winning joke text."
  )

  response = client.models.generate_content(
      model="gemini-2.5-flash",
      contents=prompt,
      config=types.GenerateContentConfig(temperature=1.15),
  )
  return response.text.strip().strip('"')


def draw_gradient(width, height, color1, color2):
  """ब्याकग्राउन्डको लागि सफा linear gradient बनाउँछ"""
  base = Image.new("RGB", (width, height), color1)
  top = Image.new("RGB", (width, height), color2)
  mask = Image.new("L", (width, height))
  mask_data = []
  for y in range(height):
    mask_data.extend([int(255 * (y / height))] * width)
  mask.putdata(mask_data)
  base.paste(top, (0, 0), mask)
  return base


def create_tweet_meme_card(joke_text, output_path=IMAGE_PATH):
  """Pillow बाट 1080x1080 को आधुनिक X / Twitter Style Meme Card बनाउँछ"""
  width, height = 1080, 1080
  c1, c2 = random.choice(GRADIENTS)
  img = draw_gradient(width, height, c1, c2).convert("RGBA")
  overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
  draw = ImageDraw.Draw(overlay)

  # Fonts (GitHub ubuntu-latest मा उपलब्ध standard fonts)
  font_bold_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
  font_reg_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

  if os.path.exists(font_bold_path) and os.path.exists(font_reg_path):
    name_font = ImageFont.truetype(font_bold_path, 38)
    handle_font = ImageFont.truetype(font_reg_path, 28)
    joke_font = ImageFont.truetype(font_bold_path, 48)
    meta_font = ImageFont.truetype(font_reg_path, 26)
    stats_font = ImageFont.truetype(font_reg_path, 26)
    avatar_font = ImageFont.truetype(font_bold_path, 42)
    check_font = ImageFont.truetype(font_bold_path, 22)
  else:
    name_font = handle_font = joke_font = meta_font = stats_font = avatar_font = check_font = ImageFont.load_default()

  # Text wrap & card को उचाइ हिसाब गर्ने
  wrapped_lines = textwrap.wrap(joke_text, width=28)
  line_height = 68
  joke_block_height = len(wrapped_lines) * line_height

  card_w = 920
  card_h = max(520, 340 + joke_block_height)
  card_x1 = (width - card_w) // 2
  card_y1 = (height - card_h) // 2
  card_x2 = card_x1 + card_w
  card_y2 = card_y1 + card_h

  # Card को हल्का Shadow
  draw.rounded_rectangle(
      [card_x1 + 10, card_y1 + 16, card_x2 + 10, card_y2 + 16],
      radius=36,
      fill=(0, 0, 0, 85),
  )

  # मुख्य White Card
  draw.rounded_rectangle(
      [card_x1, card_y1, card_x2, card_y2],
      radius=36,
      fill=(255, 255, 255, 255),
  )

  # --- Header: Avatar + Name + Verified Tick + Handle ---
  pad_x = card_x1 + 56
  header_y = card_y1 + 56

  # गोलो Avatar (Yellow brand circle + 'LF')
  avatar_size = 96
  draw.ellipse(
      [pad_x, header_y, pad_x + avatar_size, header_y + avatar_size],
      fill=(255, 204, 0, 255),
  )
  draw.text(
      (pad_x + avatar_size // 2, header_y + avatar_size // 2),
      "LF",
      font=avatar_font,
      fill=(15, 23, 42, 255),
      anchor="mm",
  )

  # Name & Verified badge
  text_x = pad_x + avatar_size + 26
  draw.text((text_x, header_y + 10), "LOL Factory", font=name_font, fill=(15, 23, 42, 255))

  # Blue Verified Tick circle
  badge_x = text_x + 265
  badge_y = header_y + 14
  draw.ellipse([badge_x, badge_y, badge_x + 34, badge_y + 34], fill=(29, 155, 240, 255))
  draw.text((badge_x + 17, badge_y + 17), "✓", font=check_font, fill=(255, 255, 255, 255), anchor="mm")

  # Handle
  draw.text((text_x, header_y + 56), "@lolfactory", font=handle_font, fill=(100, 116, 139, 255))

  # --- Joke Body ---
  joke_y = header_y + avatar_size + 56
  for line in wrapped_lines:
    draw.text((pad_x, joke_y), line, font=joke_font, fill=(15, 23, 42, 255))
    joke_y += line_height

  # --- Divider & Engagement Footer ---
  footer_y = card_y2 - 115
  draw.text(
      (pad_x, footer_y),
      f"{datetime.now().strftime('%I:%M %p · %b %d, %Y')}  ·  LOL Factory",
      font=meta_font,
      fill=(100, 116, 139, 255),
  )

  line_y = footer_y + 44
  draw.line([pad_x, line_y, card_x2 - 56, line_y], fill=(226, 232, 240, 255), width=2)

  # Random believable stats
  likes = f"{random.uniform(4.2, 28.9):.1f}K"
  reposts = f"{random.uniform(1.1, 7.4):.1f}K"
  views = f"{random.randint(45, 290)}K"

  stats_text = f"{reposts} Shares     {likes} Likes     {views} Views"
  draw.text((pad_x, line_y + 20), stats_text, font=stats_font, fill=(51, 65, 85, 255))

  # Save final image
  final_img = Image.alpha_composite(img, overlay).convert("RGB")
  final_img.save(output_path)
  print(f"X-style meme card saved to {output_path}")


def post_to_facebook(image_path, caption):
  """फोटो पहिले unpublished अपलोड गरेर /feed बाट मुख्य Posts मा पब्लिश गर्छ"""
  upload_url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/photos"
  with open(image_path, "rb") as img_file:
    upload_res = requests.post(
        upload_url,
        data={
            "published": "false",
            "access_token": META_ACCESS_TOKEN,
        },
        files={"source": img_file},
    ).json()

  print("FB Photo Upload Response:", upload_res)
  if "id" not in upload_res:
    raise Exception(f"Facebook photo upload failed: {upload_res}")

  photo_id = upload_res["id"]

  feed_url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/feed"
  feed_res = requests.post(
      feed_url,
      data={
          "message": caption,
          "attached_media[0]": f'{{"media_fbid":"{photo_id}"}}',
          "access_token": META_ACCESS_TOKEN,
      },
  ).json()

  print("FB Feed Publish Response:", feed_res)
  if "id" not in feed_res:
    raise Exception(f"Facebook feed publish failed: {feed_res}")

  return photo_id


def get_fb_photo_url(photo_id):
  """Facebook बाट public image URL निकाल्छ (Instagram को लागि)"""
  url = f"https://graph.facebook.com/v21.0/{photo_id}"
  params = {"fields": "images", "access_token": META_ACCESS_TOKEN}
  res = requests.get(url, params=params).json()
  if "images" in res and len(res["images"]) > 0:
    return res["images"][0]["source"]
  raise Exception(f"Could not fetch public image URL from Facebook: {res}")


def post_to_instagram(image_url, caption):
  """Instagram मा पब्लिक image URL बाट पोस्ट गर्छ"""
  container_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media"
  container_res = requests.post(
      container_url,
      data={
          "image_url": image_url,
          "caption": caption,
          "access_token": META_ACCESS_TOKEN,
      },
  ).json()
  print("IG Container Response:", container_res)
  if "id" not in container_res:
    raise Exception(f"Instagram container creation failed: {container_res}")

  time.sleep(15)

  publish_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media_publish"
  publish_res = requests.post(
      publish_url,
      data={
          "creation_id": container_res["id"],
          "access_token": META_ACCESS_TOKEN,
      },
  ).json()
  print("IG Publish Response:", publish_res)
  if "id" not in publish_res:
    raise Exception(f"Instagram publish failed: {publish_res}")


if __name__ == "__main__":
  joke = generate_joke()
  print("Generated Joke:", joke)

  create_tweet_meme_card(joke, IMAGE_PATH)

  caption = f"{joke}\n\nFollow @lolfactory for daily laughs!\n#LOLFactory #Memes #Relatable #Funny #Comedy"

  fb_photo_id = post_to_facebook(IMAGE_PATH, caption)
  public_image_url = get_fb_photo_url(fb_photo_id)
  post_to_instagram(public_image_url, caption)

  # दुवै प्लेटफर्ममा पोस्ट सफल भएपछि history.json मा सेभ गर्ने
  save_history(joke)

  print("Successfully posted X-style meme card to both Facebook and Instagram!")
