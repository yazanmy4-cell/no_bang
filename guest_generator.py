# -*- coding: utf-8 -*-
import hmac
import hashlib
import re
import requests
import string
import random
import json
import time
import os
import sys
import uuid
import threading
import socket
import codecs
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Optional, List, Any, Tuple

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
try:
    import urllib3.util.connection as _u3_conn
    _u3_conn.allowed_gai_family = lambda: socket.AF_INET
except Exception:
    pass

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
_FILE_LOCK = threading.Lock()


class Config:
    ACCOUNTS_FILE = ACCOUNTS_FILE
    API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    API_SECRET_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

    AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
    AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

    CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    APP_ID = 100067
    RELEASE_VER = "OB55"
    GAME_VERSION = "1.134.21"
    GAME_VERSION_CODE = "2019121229"
    GA_SV = "1794926872"
    UNITY_VERSION = "2018.4.12f1"

    URL_GUEST_REGISTER = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
    URL_TOKEN_GRANT = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    URL_MAJOR_LOGIN = "https://loginbp.ppmainecoonghj.com/MajorLogin"
    URL_MAJOR_REGISTER = "https://loginbp.ppmainecoonghj.com/MajorRegister"

    REGION_LANG = {
        "BD": "bn", "IND": "hi", "PK": "ur", "SG": "en", "ID": "id",
        "ME": "ar", "CIS": "ru", "TH": "th", "EU": "en", "US": "en",
        "SAC": "es", "LK": "en", "VN": "vi", "BR": "pt", "NA": "en"
    }

    BRAND = "ffglory"
    PASSWORD_PREFIX = "ffglory"
    NICK_PREFIX = "ffglory"


REGIONAL_IPS = {
    "BD": ["103.145.210.140", "103.191.178.178", "103.191.179.228", "103.205.180.12", "103.108.144.50"],
    "IND": ["103.212.144.10", "49.36.128.45", "106.51.72.18", "117.211.89.20"],
    "ME": ["178.130.120.15", "82.167.12.33", "212.100.220.14"],
    "SG": ["103.252.112.5", "118.189.15.22", "165.225.112.44"],
    "ID": ["103.10.66.12", "180.252.88.19", "114.124.200.55"],
    "PK": ["110.37.224.15", "182.185.120.25"],
}

REGIONAL_AREAS = {
    "BD": [("Dhaka", "A"), ("Chittagong", "B"), ("Rajshahi", "C"), ("Sylhet", "E"), ("Khulna", "D")],
    "IND": [("Mumbai", "A"), ("Delhi", "B"), ("Bangalore", "C"), ("Kolkata", "D")],
    "ME": [("Riyadh", "A"), ("Dubai", "B"), ("Jeddah", "C"), ("Cairo", "D")],
    "SG": [("Singapore", "A")],
    "ID": [("Jakarta", "A"), ("Surabaya", "B"), ("Bandung", "C")],
    "PK": [("Karachi", "A"), ("Lahore", "B"), ("Islamabad", "C")],
}

DEVICES = [
    ("Asus ASUS_AI2501_B", "Android OS 12 / API-31 (SP1A.210812.016.C2)", "Adreno (TM) 640", "OpenGL ES 3.2"),
    ("Redmi Note 12 Pro", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 618", "OpenGL ES 3.2"),
    ("Samsung SM-M135F", "Android OS 13 / API-33 (TP1A.220624.014)", "Mali-G68", "OpenGL ES 3.2"),
    ("Realme RMX3630", "Android OS 12 / API-31 (SP1A.210812.016)", "Adreno (TM) 610", "OpenGL ES 3.2"),
    ("Vivo V2149", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 642L", "OpenGL ES 3.2"),
    ("OnePlus CPH2411", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 730", "OpenGL ES 3.2"),
    ("Poco M4 Pro 5G", "Android OS 12 / API-31 (SP1A.210812.016)", "Mali-G57 MC2", "OpenGL ES 3.2"),
]

USER_AGENTS = [
    "GarenaMSDK/4.0.44(Redmi Note 12 Pro;Android 13;bn;BD;app 1.134.21 2019121229;)",
    "GarenaMSDK/4.0.44(Samsung SM-M135F;Android 13;bn;BD;app 1.134.21 2019121229;)",
    "GarenaMSDK/4.0.44(Realme RMX3630;Android 12;bn;BD;app 1.134.21 2019121229;)",
    "GarenaMSDK/4.0.44(Vivo V2149;Android 13;en;BD;app 1.134.21 2019121229;)",
    "GarenaMSDK/4.0.44(OnePlus CPH2411;Android 13;en;BD;app 1.134.21 2019121229;)",
]

FIELD_22 = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded757764991ca31a8373cdd26eab"
    "91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb"
    "0bec4018d142e49df9bb236675b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619cbd815fa8"
    "78bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f92640abe3f6317834a42e"
    "5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70"
    "a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7cf7"
    "1e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8af"
    "d66dfde56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303df"
    "b846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea557693c0a8d491395b8a23ca844b3887dd"
    "5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d064"
    "40aca3fc180926d75d4a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28e8f994e12ebf4c"
    "79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)

KEYSTREAM = bytes([0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
                   0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30])

_VERSION_CONFIG_CACHE: Dict[str, Tuple[str, str, str, str, str]] = {}
_VERCFG_SIGN_CACHE: Dict[str, str] = {"IND": "1.763c4ba554933976", "BD": "1.ca0297f5195a4bdf"}
DEFAULT_VERCFG_SIGN = "1.ca0297f5195a4bdf"


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _vi(n: int) -> bytes:
    r = []
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        r.append(b)
        if not n: break
    return bytes(r)


def _pf(k: int, v: Any) -> bytes:
    if isinstance(v, bool): return _vi((k << 3) | 0) + _vi(1 if v else 0)
    if isinstance(v, int): return _vi((k << 3) | 0) + _vi(v)
    if isinstance(v, str):
        e = v.encode(); return _vi((k << 3) | 2) + _vi(len(e)) + e
    if isinstance(v, (bytes, bytearray)):
        e = bytes(v); return _vi((k << 3) | 2) + _vi(len(e)) + e
    return b""


def _bp(f: Dict[int, Any]) -> bytes:
    return b"".join(_pf(k, v) for k, v in f.items())


def _rv(b: bytes, o: int) -> Tuple[int, int]:
    v = 0; s = 0
    while o < len(b):
        x = b[o]; o += 1; v |= (x & 0x7f) << s
        if not (x & 0x80): break
        s += 7
    return v, o


def _parse(b: bytes) -> Dict[int, List[Any]]:
    o = 0; out = {}
    while o < len(b):
        t, o = _rv(b, o); f, w = t >> 3, t & 7
        if w == 0: v, o = _rv(b, o)
        elif w == 2:
            l, o = _rv(b, o); v = b[o:o+l]; o += l
        elif w == 5: v = b[o:o+4]; o += 4
        elif w == 1: v = b[o:o+8]; o += 8
        else: break
        out.setdefault(f, []).append(v)
    return out


def _gv(f: Dict[int, List[Any]], n: int) -> Any:
    v = f.get(n)
    if v is None: return None
    if isinstance(v, list): v = v[0]
    return v


def _enc(h: str) -> str:
    d = bytes.fromhex(h)
    n = 16 - len(d) % 16
    d = d + bytes([n]) * n
    c = Cipher(algorithms.AES(Config.AES_KEY), modes.CBC(Config.AES_IV), backend=default_backend()).encryptor()
    return (c.update(d) + c.finalize()).hex()


def _pk(d: bytes) -> bytes:
    n = 16 - len(d) % 16
    return d + bytes([n]) * n


def _dec(rb: bytes) -> Optional[dict]:
    if not rb:
        return None
    body = rb
    if len(rb) > 64:
        try:
            if 8 in _parse(rb): body = rb
            elif 8 in _parse(rb[64:]): body = rb[64:]
            else: body = rb[64:]
        except Exception:
            body = rb[64:]
    try:
        f = _parse(body)
    except Exception:
        return None
    jb = _gv(f, 8); ub = _gv(f, 10); ts = _gv(f, 21); kb = _gv(f, 22); ib = _gv(f, 23); acct = _gv(f, 1)
    if not isinstance(kb, bytes) or not isinstance(ib, bytes):
        return None
    tx = lambda v: v.decode("utf-8", "ignore") if isinstance(v, bytes) else (str(v) if v is not None else "")
    return {"jwt": tx(jb), "url": tx(ub), "ts": ts if isinstance(ts, int) else None,
            "key": kb, "iv": ib, "account_uid": acct if isinstance(acct, int) else None}


def _hdr(jwt: Optional[str] = None) -> Dict[str, str]:
    return {"User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*", "Accept-Encoding": "identity",
            "X-GA-SV": str(int(time.time())),
            "Authorization": "Bearer " + jwt if jwt else "Bearer",
            "X-GA": "v1 1", "ReleaseVersion": "OB55",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2018.4.12f1",
            "Host": "loginbp.ppmainecoonghj.com"}


def _fields(at: str, oid: str, lang: str, region: str = "BD", client_ip: Optional[str] = None,
            device_id: Optional[str] = None, game_version: str = "1.132.9") -> Dict[int, Any]:
    reg = str(region or "BD").upper()
    ip = client_ip or random.choice(REGIONAL_IPS.get(reg, REGIONAL_IPS["BD"]))
    city, state = random.choice(REGIONAL_AREAS.get(reg, REGIONAL_AREAS["BD"]))
    did = device_id or f"Google|{uuid.uuid4()}"
    return {
        3: time.strftime("%Y-%m-%d %H:%M:%S"),
        4: "free fire",
        5: 1,
        7: game_version,
        8: "Android OS 14 / API-34 (UP1A.231005.007/V816.0.15.0.UNQMIXM)",
        9: "Handheld",
        10: "Grameenphone",
        11: "CarrierDataNetwork",
        12: 1666,
        13: 750,
        14: "352",
        15: "ARM64 FP ASIMD AES | 2400 | 8",
        16: 5563,
        17: "Mali-G57 MC2",
        18: "OpenGL ES 3.2 v1.r32p1-01eac0.0a0b917d9265b4c01be9925306306139",
        19: did,
        20: ip,
        21: lang or "en",
        22: oid,
        23: "8",
        24: "Handheld",
        25: "Xiaomi 2312DRAABI",
        26: reg,
        29: at,
        30: 1,
        41: "Grameenphone",
        42: "Cellular",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 109685,
        61: 58294,
        62: 797,
        63: 18000,
        64: 58818,
        65: 109685,
        66: 58818,
        67: 109685,
        73: 2,
        74: "/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/base.apk",
        78: 3,
        79: 2,
        81: "64",
        83: "2019121229",
        85: 3,
        86: "OpenGLES2",
        87: 4095,
        88: 8,
        89: b"FwQVTgUPX1UaUllDDwcWCRBpWAUOUgsvA1snWlBaO1kFYg==",
        90: city,
        91: state,
        92: 8043,
        93: "android",
        94: "KqsHT4XbSZhqerDNUhjbS3DxG/4+I62zQU2tZFJN91kBUICAlZ5yujshLKvjlk/KiShfKfis8EeB1PMhFHIodWPncZC4fCHYF3TcTwNj95aWY/S3",
        95: 111207,
        96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1,
        98: 1,
        99: "4",
        100: "4",
        102: "GQ]        e",
        103: 1,
        104: 45174,
        105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|a4332cb1c1a84e51dd77441e4856ed5a",
        107: "1.9393e7b8e53e8aeb"
    }


def build_login_and_data_payloads(access_token: str, open_id: str, platform: Any, game_version: str,
                                   lang_code: str = "en", region: str = "BD", client_ip: Optional[str] = None,
                                   device_id: Optional[str] = None, device_profile: Optional[Dict[str, Any]] = None
                                   ) -> Tuple[bytes, bytes]:
    fields = _fields(access_token, open_id, lang_code, region, client_ip, device_id, game_version)
    if isinstance(device_profile, dict):
        if device_profile.get("system_software"): fields[8] = str(device_profile["system_software"])
        if device_profile.get("gpu_renderer"): fields[17] = str(device_profile["gpu_renderer"])
        if device_profile.get("gpu_version"): fields[18] = str(device_profile["gpu_version"])
        if device_profile.get("model"): fields[25] = str(device_profile["model"])
    enc = bytes.fromhex(_enc(_bp(fields).hex()))
    return enc, enc


def _login(at: str, oid: str, lang: str, region: str = "BD", client_ip: Optional[str] = None,
           device_id: Optional[str] = None, game_version: str = "1.132.9") -> Optional[dict]:
    try:
        pl = bytes.fromhex(_enc(_bp(_fields(at, oid, lang, region, client_ip, device_id, game_version)).hex()))
        r = requests.post("https://loginbp.ppmainecoonghj.com/MajorLogin",
                          headers=_hdr(), data=pl, verify=False, timeout=15)
        if r.status_code != 200:
            return None
        a = _dec(r.content)
        if not a or not a["jwt"]:
            return None
        base = a["url"] or "https://clientbp.ppmainecoonghj.com"
        if not base.startswith("http"): base = "https://" + base
        base = base.rstrip("/")
        ld = None
        for h in [base, "https://clientbp.ppmainecoonghj.com"]:
            try:
                rr = requests.post(h + "/GetLoginData", headers=_hdr(a["jwt"]),
                                   data=pl, verify=False, timeout=15)
                if rr.status_code == 200 and rr.content:
                    ld = rr.content; base = h; break
            except Exception:
                continue
        if not ld:
            return None
        return {**a, "url": base, "login_data": ld, "payload": pl}
    except Exception:
        return None


def _claim_avatar(jwt, client_url, avatar_id=102000007):
    if not client_url.endswith("/"):
        client_url += "/"
    host = client_url.replace("https://", "").replace("http://", "").split("/")[0]
    payload = _bp({1: avatar_id, 2: 1})
    enc = bytes.fromhex(_enc(payload.hex()))
    headers = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Host": host,
        "Content-Length": str(len(enc)),
    }
    try:
        r = requests.post(client_url + "ClaimAvatarProficiencyAward",
                          data=enc, headers=headers, verify=False, timeout=15)
        if r.status_code != 200:
            return None
        try:
            parsed = _parse(r.content)
            root = parsed.get(1)
            if isinstance(root, list):
                root = root[0]
            if isinstance(root, dict):
                f2 = root.get(2)
                if isinstance(f2, list):
                    f2 = f2[0]
                if isinstance(f2, dict):
                    return f2.get(1)
        except Exception:
            pass
        return None
    except Exception:
        return None


def _choose_head_pic(jwt, client_url, head_pic_id):
    if not client_url.endswith("/"):
        client_url += "/"
    host = client_url.replace("https://", "").replace("http://", "").split("/")[0]
    payload = _bp({1: head_pic_id})
    enc = bytes.fromhex(_enc(payload.hex()))
    headers = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Host": host,
        "Content-Length": str(len(enc)),
    }
    try:
        r = requests.post(client_url + "ChooseHeadPic",
                          data=enc, headers=headers, verify=False, timeout=15)
        return r.status_code == 200
    except Exception:
        return False


def _update_bio(jwt, bio_url, max_retries=4):
    for attempt in range(max_retries):
        try:
            bio_headers = {
                "Expect": "100-continue",
                "X-Unity-Version": "2018.4.11f1",
                "X-GA": "v1 1",
                "ReleaseVersion": "OB55",
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; SM-A305F Build/RP1A.200720.012)",
                "Connection": "Keep-Alive",
                "Accept-Encoding": "gzip",
                "Authorization": f"Bearer {jwt}",
            }
            fields = {2: 17, 5: {}, 6: {}, 8: "[b][c]FFGLORY BOT BY :   YAZAN", 9: 1, 11: {}, 12: {}}
            enc = bytes.fromhex(_enc(_bp(fields).hex()))
            r = requests.post(bio_url, headers=bio_headers, data=enc, verify=False, timeout=12)
            if r.status_code == 200:
                return True
            time.sleep(random.uniform(0.3, 0.9) * (attempt + 1))
        except Exception:
            time.sleep(random.uniform(0.2, 0.7) * (attempt + 1))
    return False


def _save_device_entry(uid_key: str, device_id: str, client_ip: str, dev_tuple: Optional[Tuple[str, str, str, str]] = None) -> None:
    model, sys_sw, gpu_r, gpu_v = dev_tuple or random.choice(DEVICES)
    brand = model.split()[0] if model else "Xiaomi"
    with _FILE_LOCK:
        try:
            devs = {}
            if os.path.exists(DEVICES_FILE):
                with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        devs = d
            devs[str(uid_key)] = {
                "unique_device_id": device_id,
                "client_ip": client_ip,
                "brand": brand,
                "model": model,
                "gpu_renderer": gpu_r,
                "gpu_version": gpu_v,
                "system_software": sys_sw,
            }
            tmp = DEVICES_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(devs, f, indent=2)
            os.replace(tmp, DEVICES_FILE)
        except Exception:
            pass


def _save_account_record(data: Dict[str, Any], output_filename: Optional[str] = None) -> None:
    filename = output_filename or Config.ACCOUNTS_FILE
    with _FILE_LOCK:
        existing = []
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    content = json.load(f)
                    if isinstance(content, list):
                        existing = content
            except Exception:
                existing = []
        for acc in existing:
            if str(acc.get("uid")) == str(data.get("uid")):
                return
        existing.append(data)
        try:
            tmp = filename + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2)
            os.replace(tmp, filename)
        except Exception:
            pass


def generate_random_name(prefix: str = "ffglory") -> str:
    clean_pfx = (prefix or "ffglory").strip().rstrip("_")
    chars = string.ascii_uppercase + string.digits
    suffix = "".join(random.choices(chars, k=4))
    return f"{clean_pfx}ㅤ{suffix}"


def generate_password() -> str:
    suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=20))
    return f"FFGLORY-{suffix}"


def fetch_version_config(region: str = "BD", session: Optional[requests.Session] = None) -> Tuple[str, str, str, str, str]:
    reg = region.upper()
    if reg in _VERSION_CONFIG_CACHE:
        return _VERSION_CONFIG_CACHE[reg]
    app_version = "2.133.1" if reg == "IND" else "1.134.1"
    s = session or requests.Session()
    _ps_pkg = "com.dts.freefiremax" if reg == "IND" else "com.dts.freefireth"
    try:
        ps = s.get(f"https://play.google.com/store/apps/details?id={_ps_pkg}&hl=en&gl=US",
                   headers={"User-Agent": "Mozilla/5.0"}, timeout=3, verify=False)
        if ps.status_code == 200:
            matches = re.findall(r'\[\[\["(\d+\.\d+\.\d+)"\]\]', ps.text)
            if matches:
                best = max(matches, key=lambda v: tuple(int(x) for x in v.split(".")))
                if tuple(int(x) for x in best.split(".")) >= (1, 134, 1):
                    app_version = best
    except Exception:
        pass
    lang = Config.REGION_LANG.get(reg, "en")
    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
        f"&lang={lang}&device=android&channel=android&appstore=googleplay"
        f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    res = ("OB55", "1.134.21", "https://loginbp.ppmainecoonghj.com/", "https://ffmconnect.ppmainecoonghj.com", app_version)
    try:
        r = s.get(url, timeout=5, verify=False)
        if r.status_code == 200:
            j = r.json()
            server_url = j.get("server_url") or "https://loginbp.ppmainecoonghj.com/"
            remote_version = j.get("remote_version") or "1.134.21"
            latest_release = j.get("latest_release_version") or "OB55"
            gops = [u.strip() for u in j.get("gop_url", "").split(";") if u.strip()]
            gop_1 = gops[0] if gops else "https://ffmconnect.ppmainecoonghj.com"
            if j.get("vercfg_sign"):
                _VERCFG_SIGN_CACHE[reg] = str(j["vercfg_sign"])
            res = (latest_release, remote_version, server_url, gop_1, app_version)
    except Exception:
        pass
    _VERSION_CONFIG_CACHE[reg] = res
    return res


class AccountGenerator:
    @classmethod
    def create_one(
        cls,
        region: str = "BD",
        prefix: str = "ffglory",
        session: Optional[requests.Session] = None,
        custom_password: Optional[str] = None,
        output_filename: Optional[str] = None,
        active_mode: bool = True,
        callback=None,
    ) -> Optional[Dict[str, Any]]:
        s = session or requests.Session()
        reg = str(region or "BD").upper()
        lang = Config.REGION_LANG.get(reg, "en")

        for _attempt in range(3):
            try:
                password = custom_password or generate_password()

                pr = json.dumps({"app_id": Config.APP_ID, "client_type": 2, "password": password, "source": 2},
                                separators=(",", ":"))
                sig = hmac.new(Config.API_SECRET_KEY.encode(), pr.encode(), hashlib.sha256).hexdigest()
                hr = {"User-Agent": random.choice(USER_AGENTS),
                      "Accept": "application/json", "Authorization": f"Signature {sig}",
                      "Content-Type": "application/json; charset=utf-8",
                      "Host": "100067.connect.garena.com"}
                rr = s.post(Config.URL_GUEST_REGISTER, headers=hr, data=pr, timeout=12, verify=False)
                if rr.status_code != 200:
                    if rr.status_code == 429:
                        time.sleep(2 ** _attempt)
                    continue
                rj = rr.json()
                if rj.get("code") != 0:
                    continue
                uid = rj["data"]["uid"]

                pt = json.dumps({"client_id": Config.APP_ID,
                                 "client_secret": Config.CLIENT_SECRET,
                                 "client_type": 2,
                                 "device_id": "02-%s" % hashlib.md5(str(uid).encode()).hexdigest()[:36],
                                 "password": password, "response_type": "token", "uid": uid},
                                separators=(",", ":"))
                ht = {"User-Agent": random.choice(USER_AGENTS),
                      "Accept": "application/json", "Content-Type": "application/json; charset=utf-8",
                      "Host": "100067.connect.garena.com"}
                rt = s.post(Config.URL_TOKEN_GRANT, headers=ht, data=pt, timeout=12, verify=False)
                if rt.status_code != 200:
                    continue
                tj = rt.json()
                if tj.get("code") != 0:
                    continue
                at = tj["data"]["access_token"]
                oid = tj["data"]["open_id"]

                fld = codecs.decode("".join(chr(ord(oid[i]) ^ KEYSTREAM[i % len(KEYSTREAM)]) for i in range(len(oid)))
                                    .encode("unicode_escape").decode("utf-8"), "unicode_escape").encode("latin1")

                nick = generate_random_name(prefix)

                client_ip = random.choice(REGIONAL_IPS.get(reg, REGIONAL_IPS["BD"]))
                device_id = f"Google|{uuid.uuid4()}"
                dev_tuple = random.choice(DEVICES)
                dev_prof = {
                    "model": dev_tuple[0],
                    "system_software": dev_tuple[1],
                    "gpu_renderer": dev_tuple[2],
                    "gpu_version": dev_tuple[3],
                }
                _save_device_entry(uid, device_id, client_ip, dev_tuple=dev_tuple)
                _save_device_entry(oid, device_id, client_ip, dev_tuple=dev_tuple)

                reg_fields = {
                    1: nick, 2: at, 3: oid, 5: 102000007, 6: 4, 7: 1, 13: 1, 14: fld,
                    15: lang, 16: 1, 17: 1, 20: "1.132.6", 21: 1, 22: FIELD_22,
                }
                ep = bytes.fromhex(_enc(_bp(reg_fields).hex()))
                mreg_resp = s.post(Config.URL_MAJOR_REGISTER, headers=_hdr(), data=ep, verify=False, timeout=12)
                if mreg_resp.status_code != 200:
                    if callback:
                        callback(f"[WARN] MajorRegister failed for {uid}: {mreg_resp.status_code} | {mreg_resp.text[:120]}")
                    continue

                lr = _login(at, oid, lang, reg, client_ip, device_id)
                if not lr or not lr.get("jwt") or not lr.get("ts"):
                    if callback:
                        callback(f"[WARN] MajorLogin failed for {uid}")
                    continue

                client_url = lr.get("url") or "https://clientbp.ppmainecoonghj.com"

                award_id = _claim_avatar(lr["jwt"], client_url, 102000007)
                head_pic_id = int(award_id) if award_id else 902000030
                _choose_head_pic(lr["jwt"], client_url, head_pic_id)
                bio_url = f"{client_url.rstrip('/')}/UpdateSocialBasicInfo"
                _update_bio(lr["jwt"], bio_url)

                gl = _parse(lr["login_data"])
                fa = _gv(gl, 14)
                ia = _gv(gl, 32)
                func_addrs = ""
                info_addrs = ""
                if fa and ia:
                    try:
                        fa = fa.decode() if isinstance(fa, bytes) else str(fa)
                        ia = ia.decode() if isinstance(ia, bytes) else str(ia)
                        func_addrs = fa
                        info_addrs = ia
                    except Exception:
                        pass

                aid = lr.get("account_uid") or 0
                level = 1
                exp = 0
                if gl:
                    try:
                        lv = _gv(gl, 6)
                        if lv: level = int(lv) if not isinstance(lv, bytes) else level
                        ex_v = _gv(gl, 7)
                        if ex_v: exp = int(ex_v) if not isinstance(ex_v, bytes) else exp
                    except Exception:
                        pass

                record = {
                    "uid": str(uid),
                    "password": password,
                    "account_id": str(aid or uid),
                    "name": nick,
                    "region": reg,
                    "date_created": now_str(),
                    "jwt_token": lr["jwt"],
                    "server_url": client_url,
                    "functional_addrs": func_addrs or ("202.81.106.94:39699" if reg != "IND" else ""),
                    "informational_addrs": info_addrs or ("202.81.106.13:39801" if reg != "IND" else ""),
                    "access_token": at,
                    "server_time": lr["ts"],
                    "aes_ak": lr["key"].hex(),
                    "iv_i": lr["iv"].hex(),
                    "activation": bool(active_mode),
                    "activated": bool(active_mode),
                    "status": "ACTIVE" if active_mode else "NON-ACTIVE",
                    "password_source": "custom" if custom_password else "generated",
                    "level": level,
                    "exp": exp,
                    "bio": None,
                    "bio_status": False,
                }

                _save_account_record(record, output_filename)
                if callback:
                    try:
                        callback(f"[OK] Generated {nick} | UID: {uid}")
                    except Exception:
                        pass
                return record

            except Exception as e:
                if callback:
                    try:
                        callback(f"[WARN] create_one error: {e}")
                    except Exception:
                        pass
                time.sleep(0.3)

        return None

    @classmethod
    def generate_batch(
        cls,
        count: int = 4,
        region: str = "BD",
        prefix: str = "ffglory",
        active_mode: bool = True,
        callback=None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        cb_lock = threading.Lock()

        def _emit(msg: str):
            if callback:
                with cb_lock:
                    callback(msg)

        _emit(f"Initializing Guest Generation ({count} accounts, Region: {region})...")

        def _worker(idx: int) -> Optional[Dict[str, Any]]:
            _emit(f"[Account {idx}/{count}] Generating guest credentials ({prefix}_)...")
            acc = cls.create_one(region=region, prefix=prefix, active_mode=active_mode, callback=_emit)
            if acc:
                _emit(f"[OK] [Account {idx}/{count}] Created: {acc.get('name')} | UID: {acc.get('uid')}")
                return acc
            _emit(f"[WARN] [Account {idx}/{count}] Generation failed, retrying...")
            retry_acc = cls.create_one(region=region, prefix=prefix, active_mode=active_mode, callback=_emit)
            if retry_acc:
                _emit(f"[OK] [Account {idx}/{count}] Created: {retry_acc.get('name')} | UID: {retry_acc.get('uid')}")
                return retry_acc
            return None

        max_workers = min(max(1, count), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_worker, idx) for idx in range(1, count + 1)]
            for fut in as_completed(futures):
                try:
                    acc = fut.result()
                    if acc:
                        results.append(acc)
                except Exception:
                    pass

        _emit(f"Generated {len(results)}/{count} accounts successfully.")
        return results


if __name__ == "__main__":
    print("=" * 60)
    print("  GUEST ACCOUNT GENERATOR")
    print("=" * 60)
    def _print_cb(msg):
        print(f"[*] {msg}")
    res = AccountGenerator.generate_batch(count=4, region="ME", prefix="ffglory", callback=_print_cb)
    print(f"\nCompleted! Generated {len(res)} accounts.")
    for r in res:
        print(f"UID: {r['uid']} | Password: {r['password']} | Name: {r['name']}")