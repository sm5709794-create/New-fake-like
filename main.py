import random
import json
import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import httpx

# ===== CONFIG =====

INFO_API = "https://sb-x-hacker-all-info.vercel.app/player-info?uid={}"
LIKE_VALUES = [50]

client = httpx.AsyncClient(timeout=10)

# ===== PLAYER MODEL =====

class PlayerData:

    def __init__(self, uid, nickname, likes_before, likes_given, region):
        self.uid = uid
        self.nickname = nickname
        self.likes_before = likes_before
        self.likes_given = likes_given
        self.likes_after = likes_before + likes_given
        self.region = region

    def to_dict(self, status=1):
        return {
            "LikesGivenByAPI": self.likes_given,
            "LikesafterCommand": self.likes_after,
            "LikesbeforeCommand": self.likes_before,
            "PlayerNickname": self.nickname,
            "UID": int(self.uid) if str(self.uid).isdigit() else self.uid,
            "region": self.region,
            "status": status
        }

# ===== MAIN API =====

class LikeAPI:

    async def fetch_player(self, uid):
        try:
            url = INFO_API.format(uid)
            r = await client.get(url)
            r.raise_for_status()
            return r.json()
        except:
            return None

    def extract_info(self, data):
        basic = data.get("basicInfo", {})
        nickname = basic.get("nickname", "Unknown")
        likes = basic.get("liked", 0)
        region = basic.get("region", "UNKNOWN")
        return nickname, likes, region

    def random_likes(self):
        return random.choice(LIKE_VALUES)

    async def process(self, uid, region_param):

        data = await self.fetch_player(uid)

        # ❌ FAIL CASE
        if not data:
            final_region = region_param if region_param else "UNKNOWN"
            player = PlayerData(uid, "Unknown", 0, 0, final_region)
            return player.to_dict(status=0)

        nickname, likes_before, api_region = self.extract_info(data)

        # 👇 region priority: query > api
        final_region = region_param if region_param else api_region

        success = True

        if success:
            likes_given = self.random_likes()
            status = 1
        else:
            likes_given = 0
            status = 0

        player = PlayerData(uid, nickname, likes_before, likes_given, final_region)

        return player.to_dict(status=status)


like_api = LikeAPI()

# ===== HTTP HANDLER =====

class handler(BaseHTTPRequestHandler):

    def do_GET(self):

        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        if path == "/":
            self.wfile.write(json.dumps({
                "message": "Ultra Fast Like API running",
                "endpoint": "/like?uid=UID&region=REGION(optional)"
            }).encode())
            return

        if path == "/like":

            uid = query.get("uid", [""])[0]
            region = query.get("region", [""])[0]

            if not uid:
                self.wfile.write(json.dumps({
                    "status": 0,
                    "error": "UID required"
                }).encode())
                return

            result = asyncio.run(like_api.process(uid, region))
            self.wfile.write(json.dumps(result).encode())
            return

        self.wfile.write(json.dumps({
            "status": 0,
            "error": "Invalid endpoint"
        }).encode())

    def log_message(self, format, *args):
        return


# ===== SERVER START =====

PORT = 1148

if __name__ == "__main__":

    server = ThreadingHTTPServer(("0.0.0.0", PORT), handler)

    print(f"🚀 API Running: http://localhost:{PORT}")

    server.serve_forever()