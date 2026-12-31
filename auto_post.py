import os
import textwrap
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai

# Environment variables (GitHub Secrets बाट आउँछन्)
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
IG_USER_ID = os.environ["IG_USER_ID"]
META_ACCESS_TOKEN = os.environ["META_ACCESS_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

IMAGE_PATH = "lol_factory_meme.png"


def generate_joke():
  """Gemini API बाट छोटो र रमाइलो relatable joke जेनेरेट गर्छ"""
  client = genai.Client(api_key=GEMINI_API_KEY)
  prompt = (
      "Write ONE short, very funny, relatable meme joke or one-liner "
      "for a social media page named 'LOL Factory'. "
      "Topic can be daily life, sleep, coffee, office, college, money, or friends. "
      "Use clean, punchy English (max 2-3 short lines, under 25 words). "
      "Do NOT include hashtags, emojis, quotes, or explanations—only the joke text."
  )
  response = client.models.generate_content(
      model="gemini-2.5-flash",
      contents=prompt,
  )
  return response.text.strip().strip('"')


def create_meme_card(joke_text, output_path=IMAGE_PATH):
  """Pillow बाट 1080x1080 को branded LOL Factory meme card बनाउँछ"""
  width, height = 1080, 1080
  bg_color = (18, 18, 24)  # Dark sleek background
  text_color = (245, 245, 245)  # Off-white text
  accent_color = (255, 204, 0)  # Yellow branding accent

  img = Image.new("RGB", (width, height), color=bg_color)
  draw = ImageDraw.Draw(img)

  # Font load (GitHub ubuntu-latest मा हुने standard font)
  font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
  if os.path.exists(font_path):
    joke_font = ImageFont.truetype(font_path, 58)
    brand_font = ImageFont.truetype(font_path, 42)
    tag_font = ImageFont.truetype(font_path, 30)
  else:
    joke_font = ImageFont.load_default()
    brand_font = ImageFont.load_default()
    tag_font = ImageFont.load_default()

  # Border frame
  draw.rectangle([40, 40, width - 40, height - 40], outline=accent_color, width=6)

  # Header Branding
  draw.text((width // 2, 120), "LOL FACTORY", font=brand_font, fill=accent_color, anchor="mm")
  draw.line([340, 165, width - 340, 165], fill=accent_color, width=3)

  # Wrap joke text and center vertically
  wrapped_lines = textwrap.wrap(joke_text, width=22)
  line_spacing = 80
  total_text_height = len(wrapped_lines) * line_spacing
  start_y = (height - total_text_height) // 2

  for i, line in enumerate(wrapped_lines):
    y_pos = start_y + i * line_spacing
    draw.text((width // 2, y_pos), line, font=joke_font, fill=text_color, anchor="mm")

  # Footer
  draw.text((width // 2, height - 110), "Tag someone who needs this", font=tag_font, fill=(160, 160, 175), anchor="mm")

  img.save(output_path)
  print(f"Meme card saved to {output_path}")


def post_to_facebook(image_path, caption):
  """Facebook Page मा फोटो अपलोड गर्छ र पोस्टको photo_id फर्काउँछ"""
  url = f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/photos"
  with open(image_path, "rb") as img_file:
    response = requests.post(
        url,
        data={"caption": caption, "access_token": META_ACCESS_TOKEN},
        files={"source": img_file},
    )
  res = response.json()
  print("Facebook Response:", res)
  if "id" not in res:
    raise Exception(f"Facebook post failed: {res}")
  return res["id"]


def get_fb_photo_url(photo_id):
  """Facebook मा भर्खरै अपलोड भएको फोटोको public image URL निकाल्छ (Instagram को लागि)"""
  url = f"https://graph.facebook.com/v21.0/{photo_id}"
  params = {"fields": "images", "access_token": META_ACCESS_TOKEN}
  res = requests.get(url, params=params).json()
  if "images" in res and len(res["images"]) > 0:
    return res["images"][0]["source"]
  raise Exception(f"Could not fetch public image URL from Facebook: {res}")


def post_to_instagram(image_url, caption):
  """Instagram मा पब्लिक image URL प्रयोग गरेर पोस्ट गर्छ"""
  # Step 1: Create media container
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

  # Step 2: Publish container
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

  create_meme_card(joke, IMAGE_PATH)

  caption = f"{joke}\n\nFollow @lolfactory for daily laughs!\n#LOLFactory #Memes #Relatable #Funny #Comedy"

  fb_photo_id = post_to_facebook(IMAGE_PATH, caption)
  public_image_url = get_fb_photo_url(fb_photo_id)
  post_to_instagram(public_image_url, caption)
  print("Successfully posted to both Facebook and Instagram!")
