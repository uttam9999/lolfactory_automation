import os
import requests

# GitHub Secrets वा Terminal export बाट credentials तान्ने
FB_PAGE_ID = os.environ.get("FB_PAGE_ID")
IG_USER_ID = os.environ.get("IG_USER_ID")
ACCESS_TOKEN = os.environ.get("META_ACCESS_TOKEN")

BASE_URL = "https://graph.facebook.com/v21.0"


def get_image_meme():
    """meme-api.com बाट JPG/JPEG/PNG format मा भएको fresh meme छान्ने"""
    subreddits = ["memes", "dankmemes", "funny", "wholesomememes"]
    for sub in subreddits:
        res = requests.get(f"https://meme-api.com/gimme/{sub}/50", timeout=20).json()
        print(f"Checking r/{sub}, got {len(res.get('memes', []))} memes")
        for meme in res.get("memes", []):
            url = meme.get("url", "")
            clean_url = url.split("?")[0].lower()
            if not meme.get("nsfw", False) and clean_url.endswith((".jpg", ".jpeg", ".png")):
                title = meme.get("title", "Daily Dose of Memes 😂")
                caption = f"{title}\n\nFollow @lolfactory for more! #memes #funny #lolfactory #relatable"
                return url, caption
    raise Exception("Image meme भेटिएन, अर्को पटक फेरि प्रयास गर्नुहोस्।")


def post_to_facebook(image_url, caption):
    """Facebook Page मा meme फोटो पोस्ट गर्ने"""
    url = f"{BASE_URL}/{FB_PAGE_ID}/photos"
    payload = {
        "url": image_url,
        "caption": caption,
        "access_token": ACCESS_TOKEN,
    }
    response = requests.post(url, data=payload, timeout=30)
    print("Facebook Response:", response.json())


def post_to_instagram(image_url, caption):
    """Instagram Business account मा meme फोटो पोस्ट गर्ने (२ स्टेप)"""
    # Step 1: Media container बनाउने
    container_url = f"{BASE_URL}/{IG_USER_ID}/media"
    container_payload = {
        "image_url": image_url,
        "caption": caption,
        "access_token": ACCESS_TOKEN,
    }
    container_res = requests.post(container_url, data=container_payload, timeout=30).json()
    print("IG Container Response:", container_res)

    creation_id = container_res.get("id")
    if not creation_id:
        raise Exception(f"Instagram container बनाउन सकिएन: {container_res}")

    # Step 2: Media publish गर्ने
    publish_url = f"{BASE_URL}/{IG_USER_ID}/media_publish"
    publish_payload = {
        "creation_id": creation_id,
        "access_token": ACCESS_TOKEN,
    }
    publish_res = requests.post(publish_url, data=publish_payload, timeout=30).json()
    print("IG Publish Response:", publish_res)


if __name__ == "__main__":
    if not all([FB_PAGE_ID, IG_USER_ID, ACCESS_TOKEN]):
        raise Exception("FB_PAGE_ID, IG_USER_ID, वा META_ACCESS_TOKEN सेट भएको छैन!")

    meme_url, meme_caption = get_image_meme()
    print("Selected Meme URL:", meme_url)

    post_to_facebook(meme_url, meme_caption)
    post_to_instagram(meme_url, meme_caption)
