from flask import Flask, request, send_file, jsonify
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import requests, random

app = Flask(__name__)
session = requests.Session()

# ---------------------------
# إعدادات المفتاح
# ---------------------------
API_KEYS = {"S1X-TEAM": 9999}
HEADERS = {'User-Agent': 'Mozilla/5.0'}
ICON_URL = "https://www.dl.cdn.freefireofficial.com/icons/{}.png"

def is_valid_key(key):
    return key in API_KEYS and API_KEYS[key] > 0

def consume_key(key):
    if API_KEYS.get(key,0) > 0:
        API_KEYS[key] -= 1

# ---------------------------
# تحميل الصورة من الإنترنت
# ---------------------------
def fetch_image(id_, size=None):
    if not id_ or not str(id_).isdigit():
        return None
    url = ICON_URL.format(id_)
    try:
        r = session.get(url, timeout=10, headers=HEADERS, verify=False)
        if r.status_code == 200 and r.content:
            img = Image.open(BytesIO(r.content)).convert("RGBA")
            if size:
                img = img.resize(size, Image.LANCZOS)
            return img
    except:
        return None
    return None

# ---------------------------
# البحث عن Avatar و Banner فقط
# ---------------------------
def find_avatar_banner_ids(player_data):
    avatar_id = None
    banner_id = None

    for key in ("avatar", "avatarId", "AvatarId", "profileAvatar"):  
        if key in player_data and player_data[key]:  
            try:   
                avatar_id = int(player_data[key])  
                break  
            except:   
                pass  

    for key in ("banner", "bannerId", "BannerId", "profileBanner"):  
        if key in player_data and player_data[key]:  
            try:   
                banner_id = int(player_data[key])  
                break  
            except:   
                pass  

    return avatar_id, banner_id

# ---------------------------
# إنشاء الصورة المركبة
# ---------------------------
def create_composite(player, uid):
    bg_w, bg_h = 1200, 600
    scale = 2
    bg = Image.new("RGBA", (bg_w*scale, bg_h*scale), (10, 15, 30, 255))
    draw = ImageDraw.Draw(bg)

    # خلفية متدرجة جميلة
    for y in range(bg_h*scale):
        # تدرج من الأزرق الداكن إلى البنفسجي
        r = int(20 + 10 * (y/(bg_h*scale)))
        g = int(25 + 20 * (y/(bg_h*scale)))
        b = int(40 + 50 * (y/(bg_h*scale)))
        draw.line([(0,y), (bg_w*scale,y)], fill=(r, g, b, 255))

    # إضافة جزيئات نجوم
    for _ in range(300):
        x = random.randint(0, bg_w*scale-1)
        y = random.randint(0, bg_h*scale-1)
        r = random.randint(1, 3)
        brightness = random.randint(200, 255)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=(brightness, brightness, 255, random.randint(150, 255)))

    # إضافة خطوط زخرفية
    for i in range(5):
        y_pos = random.randint(100, bg_h*scale-100)
        alpha = random.randint(30, 80)
        draw.line([(0, y_pos), (bg_w*scale, y_pos)], fill=(255, 255, 255, alpha), width=1)

    # Avatar و Banner
    avatar_id, banner_id = find_avatar_banner_ids(player)
    avatar_img = fetch_image(avatar_id, size=(250*scale,250*scale)) if avatar_id else None
    if avatar_img:
        border = 8*scale
        avatar_frame_size = (avatar_img.width + border*2, avatar_img.height + border*2)
        avatar_frame = Image.new("RGBA", avatar_frame_size, (0,0,0,0))
        draw_avatar_frame = ImageDraw.Draw(avatar_frame)
        for i in range(border):
            color = (255, 215, 0, 255) if i < border//2 else (255, 165, 0, 255)
            draw_avatar_frame.rectangle([i, i, avatar_frame_size[0]-i-1, avatar_frame_size[1]-i-1], outline=color, width=2)
        avatar_frame.paste(avatar_img, (border, border), avatar_img)
        avatar_x = 40*scale
        avatar_y = (bg_h*scale - avatar_frame_size[1]) // 2
        bg.paste(avatar_frame, (avatar_x, avatar_y), avatar_frame)

    # Banner
    banner_img = fetch_image(banner_id, size=(850*scale,250*scale)) if banner_id else None
    if banner_img:
        banner_x = bg_w*scale - banner_img.width - 40*scale
        banner_y = (bg_h*scale - banner_img.height) // 2
        bg.paste(banner_img, (banner_x, banner_y), banner_img)

    # النصو

    # تحسينات نهائية
    bg = ImageEnhance.Brightness(bg).enhance(1.1)
    bg = ImageEnhance.Contrast(bg).enhance(1.1)
    
    return bg.resize((bg_w, bg_h), Image.LANCZOS)

# ---------------------------
# Routes
# ---------------------------
@app.route("/")
def index():
    return "✅ Free Fire Outfit Ready!"

@app.route("/addkey/<key>/<int:limit>")
def add_key(key, limit):
    API_KEYS[key] = limit
    return jsonify({"status":"✅ Key added","key":key,"limit":limit})

@app.route("/outfit")
def render():
    uid = request.args.get("uid")
    key = request.args.get("key")
    if not key or not is_valid_key(key):
        return jsonify({"error":"Unauthorized"}),403
    if not uid:
        return jsonify({"error":"Missing uid"}),400
    try:
        r = session.get(f"https://foubia-info-ff.vercel.app/{uid}", timeout=20, headers=HEADERS, verify=False)
        if r.status_code != 200:
            return jsonify({"error":"Failed to fetch player info"}),502

        data = r.json()
        basic = data.get("basicinfo") or data.get("basicInfo") or data.get("player") or data.get("result") or data
        player = basic[0] if isinstance(basic,list) else basic if isinstance(basic,dict) else data

        img = create_composite(player, uid)
        buf = BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=95)
        buf.seek(0)
        consume_key(key)
        return send_file(buf, mimetype='image/jpeg')
    except Exception as e:
        return jsonify({"error": str(e)}),500

# ---------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)