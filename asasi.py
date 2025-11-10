from flask import Flask, request, send_file, jsonify
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import requests
import math
import time
import random

app = Flask(__name__)
session = requests.Session()

# ---------------------------
# Keys API
# ---------------------------
API_KEYS = {"S1X-TEAM": 9999}
HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; MyBot/1.0)'}
ICON_URL = "https://www.dl.cdn.freefireofficial.com/icons/{}.png"

def is_valid_key(key):
    return key in API_KEYS and API_KEYS[key] > 0

def consume_key(key):
    if API_KEYS[key] > 0:
        API_KEYS[key] -= 1

# ---------------------------
# Fetch image from Free Fire CDN
# ---------------------------
def fetch_image(id_, size=None):
    if not id_:
        return None
    url = ICON_URL.format(id_)
    for attempt in range(3):
        try:
            r = session.get(url, timeout=10, headers=HEADERS)
            if r.status_code == 200 and r.content:
                img = Image.open(BytesIO(r.content)).convert("RGBA")
                if size:
                    img = img.resize(size, Image.LANCZOS)
                return img
        except Exception as e:
            print(f"⚠️ Error fetching image {id_}: {e}")
        time.sleep(1)
    return None

# ---------------------------
# Filter valid item IDs
# ---------------------------
def filter_valid_ids(items):
    return [i for i in items if isinstance(i, int) and i > 100000000]

# ---------------------------
# Create artistic composite with large text
# ---------------------------
def create_artistic_composite(data):
    bg_w, bg_h = 1800, 1800
    scale = 3  # مضاعف الحجم للنصوص
    large_bg = Image.new("RGBA", (bg_w*scale, bg_h*scale), (255, 255, 255, 255))
    draw = ImageDraw.Draw(large_bg)

    # Gradient background
    for y in range(bg_h*scale):
        r = int(255 * (y / (bg_h*scale)))
        g = int(100 + 155 * (y / (bg_h*scale)))
        b = int(255 - 100 * (y / (bg_h*scale)))
        draw.line([(0, y), (bg_w*scale, y)], fill=(r, g, b))

    # Light dots
    for _ in range(500*scale):
        x = random.randint(0, bg_w*scale-1)
        y = random.randint(0, bg_h*scale-1)
        radius = random.randint(3*scale, 8*scale)
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=(255,255,255,100))

    # Account info
    account_info = data.get("basicInfo", {})
    profile_info = data.get("profileInfo", {})
    pet_info = data.get("petInfo", {})

    avatar_id = profile_info.get("avatarId")
    clothes = profile_info.get("clothes", [])
    skills = profile_info.get("equipedSkills", [])
    weapons = account_info.get("weaponSkinShows", [])
    pet_id = pet_info.get("id") if pet_info.get("isSelected") else None

    all_items_raw = clothes + skills + weapons
    all_items = filter_valid_ids(all_items_raw)
    if pet_id and pet_id > 100000000:
        all_items.append(pet_id)

    center_x, center_y = bg_w*scale // 2, bg_h*scale // 2

    # Avatar in center
    avatar_img = fetch_image(avatar_id, size=(300*scale, 300*scale)) if avatar_id else None
    border_thickness = 15*scale
    if avatar_img:
        frame = Image.new("RGBA", (avatar_img.width + border_thickness*2, avatar_img.height + border_thickness*2), (0,0,0,255))
        frame_draw = ImageDraw.Draw(frame)
        for i in range(border_thickness):
            color = (255, 50 + i*10, 50, 255)
            frame_draw.rectangle([i,i,frame.width-i-1, frame.height-i-1], outline=color)
        frame.paste(avatar_img, (border_thickness, border_thickness), avatar_img)
        large_bg.paste(frame, (center_x - frame.width//2, center_y - frame.height//2), frame)

    # Arrange items in circle
    skin_size = (220*scale, 220*scale)
    radius = 600*scale
    n = len(all_items) if all_items else 1
    for idx, item_id in enumerate(all_items):
        angle = 2 * math.pi * idx / n
        x = int(center_x + radius * math.cos(angle))
        y = int(center_y + radius * math.sin(angle))
        item_img = fetch_image(item_id, size=skin_size)
        if item_img:
            frame = Image.new("RGBA", (item_img.width + border_thickness*2, item_img.height + border_thickness*2), (0,0,0,255))
            frame_draw = ImageDraw.Draw(frame)
            for i in range(border_thickness):
                color = (255, 50 + i*5, 50 + i*5, 255)
                frame_draw.rectangle([i,i,frame.width-i-1, frame.height-i-1], outline=color)
            frame.paste(item_img, (border_thickness, border_thickness), item_img)
            large_bg.paste(frame, (x - frame.width//2, y - frame.height//2), frame)

    # Title text
    try:
        font = ImageFont.truetype("arial.ttf", 220*scale)
    except:
        font = ImageFont.load_default()
    text = "BLRX M9WD"
    # رسم كل حرف مع مسافات مضبوطة
    total_width = sum(draw.textlength(c, font=font) for c in text)
    x = center_x - total_width // 2
    y = 30*scale
    for c in text:
        draw.text((x, y), c, font=font, fill=(0,0,0,255))
        x += draw.textlength(c, font=font)

    # تصغير الصورة مرة أخرى للحجم الأصلي
    bg = large_bg.resize((bg_w, bg_h), Image.LANCZOS)
    return bg

# ---------------------------
# Routes
# ---------------------------
@app.route("/")
def index():
    return "✅ Free Fire Artistic Outfit Ready!"

@app.route("/addkey/<key>/<int:limit>")
def add_key(key, limit):
    API_KEYS[key] = limit
    return jsonify({"status": "✅ Key added", "key": key, "limit": limit})

@app.route("/outfit", methods=["GET"])
def render():
    uid = request.args.get("uid")
    key = request.args.get("key")
    if not key or not is_valid_key(key): 
        return jsonify({"error": "Unauthorized or invalid key"}), 403
    if not uid: 
        return jsonify({"error": "Missing uid"}), 400
    try:
        url = f"https://masry-info.vercel.app/info?uid={uid}"
        r = session.get(url, timeout=20, headers=HEADERS)
        if r.status_code != 200: return jsonify({"error": "Failed to fetch player info"}), 502
        data = r.json()
        if not data.get("basicInfo"): return jsonify({"error": "Player not found"}), 404

        img = create_artistic_composite(data)
        img_io = BytesIO()
        img.convert("RGB").save(img_io, 'JPEG', quality=95)
        img_io.seek(0)
        consume_key(key)
        return send_file(img_io, mimetype='image/jpeg')
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__=="__main__":
    app.run(host="0.0.0.0", port=5000)