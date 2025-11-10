from flask import Flask, request, send_file, jsonify
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import requests
import math
import time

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

def filter_valid_ids(items):
    return [i for i in items if isinstance(i, int) and i > 100000000]

# ---------------------------
# Artistic Composite with Rounded Frames
# ---------------------------
def create_red_green_composite_rounded(data):
    bg_w, bg_h = 1800, 1800
    bg = Image.new("RGBA", (bg_w, bg_h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(bg)

    # Gradient background: Red to Green
    for y in range(bg_h):
        r = int(255 * (1 - y / bg_h))
        g = int(255 * (y / bg_h))
        draw.line([(0, y), (bg_w, y)], fill=(r, g, 0))

    skin_size = (220, 220)
    border_thickness = 12
    corner_radius = 30  # نصف قطر الزوايا المستديرة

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

    center_x, center_y = bg_w // 2, bg_h // 2

    # ---------------------------
    # Avatar in center with rounded frame
    # ---------------------------
    avatar_img = fetch_image(avatar_id, size=(300, 300)) if avatar_id else None
    if avatar_img:
        frame = Image.new("RGBA", (avatar_img.width + border_thickness*2, avatar_img.height + border_thickness*2), (0,0,0,0))
        frame_draw = ImageDraw.Draw(frame)
        for i in range(border_thickness):
            color = (255 - int(255*i/border_thickness), int(255*i/border_thickness), 0, 255)
            frame_draw.rounded_rectangle([i,i,frame.width-i-1, frame.height-i-1], radius=corner_radius, outline=color, width=2)
        frame.paste(avatar_img, (border_thickness, border_thickness), avatar_img)
        bg.paste(frame, (center_x - frame.width//2, center_y - frame.height//2), frame)

    # ---------------------------
    # Arrange skins in circle with rounded frames
    # ---------------------------
    radius = 600
    n = len(all_items) if all_items else 1
    for idx, item_id in enumerate(all_items):
        angle = 2 * math.pi * idx / n
        x = int(center_x + radius * math.cos(angle))
        y = int(center_y + radius * math.sin(angle))
        item_img = fetch_image(item_id, size=skin_size)
        if item_img:
            frame = Image.new("RGBA", (item_img.width + border_thickness*2, item_img.height + border_thickness*2), (0,0,0,0))
            frame_draw = ImageDraw.Draw(frame)
            for i in range(border_thickness):
                color = (255 - int(255*i/border_thickness), int(255*i/border_thickness), 0, 255)
                frame_draw.rounded_rectangle([i,i,frame.width-i-1, frame.height-i-1], radius=corner_radius, outline=color, width=2)
            frame.paste(item_img, (border_thickness, border_thickness), item_img)
            bg.paste(frame, (x - frame.width//2, y - frame.height//2), frame)

    # ---------------------------
    # Title: BL RX M9WD with larger RX M9WD
    # ---------------------------
    try:
        font_bl = ImageFont.truetype("arial.ttf", 90)
        font_rx = ImageFont.truetype("arial.ttf", 130)
    except:
        font_bl = ImageFont.load_default()
        font_rx = ImageFont.load_default()

    text_bl = "BL"
    text_rx = "RX M9WD"

    bbox_bl = draw.textbbox((0,0), text_bl, font=font_bl)
    w_bl = bbox_bl[2]-bbox_bl[0]
    bbox_rx = draw.textbbox((0,0), text_rx, font=font_rx)
    w_rx = bbox_rx[2]-bbox_rx[0]

    total_width = w_bl + w_rx + 20
    text_x = center_x - total_width//2
    text_y = 30

    draw.text((text_x, text_y), text_bl, font=font_bl, fill=(0,0,0,255))
    draw.text((text_x + w_bl + 20, text_y), text_rx, font=font_rx, fill=(0,0,0,255))

    return bg

# ---------------------------
# Routes
# ---------------------------
@app.route("/")
def index():
    return "✅ Free Fire Red & Green Outfit with Rounded Frames Ready!"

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

        img = create_red_green_composite_rounded(data)
        img_io = BytesIO()
        img.convert("RGB").save(img_io, 'JPEG', quality=95)
        img_io.seek(0)
        consume_key(key)
        return send_file(img_io, mimetype='image/jpeg')
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__=="__main__":
    app.run(host="0.0.0.0", port=5000)