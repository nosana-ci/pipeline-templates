"""YOLO26 HTTP API that accepts the same /predict requests as an Ultralytics Platform endpoint."""
import base64, binascii, hmac, io, json, os, platform, re, tempfile, threading, time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2, numpy as np, requests, torch, torchvision, ultralytics
from PIL import Image, ImageOps
from ultralytics import YOLO
from ultralytics.data.utils import VID_FORMATS

MODEL, API_KEY = os.environ["MODEL"], os.environ["API_KEY"]
DEVICE = os.environ.get("DEVICE", "0")  # GPU 0; a host without a working GPU fails at startup
MAX_BODY = 32 << 20
NAME = re.compile(r"yolo26[nsmlx](-(seg|sem|depth|cls|pose|obb|ocr))?")
LOCK, STARTED = threading.Lock(), time.time()  # one prediction at a time
VERSION = {"ultralytics": ultralytics.__version__, "torch": torch.__version__,
           "torchvision": torchvision.__version__, "python": platform.python_version()}


class BadRequest(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.code = code


@lru_cache(maxsize=8)
def load(weights):
    return YOLO(weights)


def number(form, key, default, low, high, kind=float):
    try:
        value = kind(form.get(key) or default)
    except ValueError:
        raise BadRequest(f"{key} must be a number") from None
    if not low <= value <= high:
        raise BadRequest(f"{key} must be between {low} and {high}")
    return value


def parse_form(body, content_type):
    """Return the text fields and the uploaded file, as (filename, bytes), of a multipart body."""
    boundary = re.search(r'boundary="?([^";]+)', content_type)
    if not content_type.startswith("multipart/form-data") or not boundary:
        raise BadRequest("Send the request as multipart/form-data")
    form, upload = {}, None
    for part in (b"\r\n" + body).split(b"\r\n--" + boundary[1].encode())[1:-1]:
        head, _, data = part.partition(b"\r\n\r\n")
        head = head.decode("utf-8", "replace")
        name, filename = re.search(r'[ ;]name="([^"]*)"', head), re.search(r'filename="([^"]*)"', head)
        if name and name[1] == "file":
            upload = (filename[1] if filename else "", data)
        elif name:
            form[name[1]] = data.decode("utf-8", "replace").strip()
    return form, upload


def read_source(source):
    """Return an http(s) URL or a base64 image as (filename, bytes)."""
    if source.startswith(("http://", "https://")):
        try:
            with requests.get(source, stream=True, timeout=20) as r:
                r.raise_for_status()
                data = b""
                for chunk in r.iter_content(1 << 20):
                    data += chunk
                    if len(data) > MAX_BODY:
                        raise BadRequest("Input too large", 413)
        except requests.RequestException as e:
            raise BadRequest(f"Could not download source: {type(e).__name__}") from None
        return source.split("?")[0], data
    try:
        return "", base64.b64decode(re.sub(r"^data:[^,]*,|\s", "", source), validate=True)
    except binascii.Error:
        raise BadRequest("source must be an http(s) URL or a base64 image") from None


def png(array):
    return base64.b64encode(cv2.imencode(".png", array)[1]).decode()


def describe(result, normalize, decimals, bits):
    out = {"shape": list(result.orig_shape), "results": result.summary(normalize=normalize, decimals=decimals),
           "speed": {k: round(v, 3) for k, v in result.speed.items() if v is not None}}
    if result.semantic_mask is not None:
        mask = result.semantic_mask.cpu().numpy().data.squeeze().astype(np.uint8)
        out["semantic_mask"] = {"shape": list(mask.shape), "encoding": "png", "data": png(mask)}
    if result.depth is not None:
        depth = result.depth.cpu().numpy().data.squeeze().astype(np.float32)
        top, scale = float(depth.max()), 255 if bits == 8 else 65535
        pixels = np.rint(depth / (top or 1) * scale).astype(np.uint8 if bits == 8 else np.uint16)
        out["depth"] = {"shape": list(depth.shape), "encoding": "png", "data": png(pixels),
                        "min": float(depth.min()), "max": top, "bits": bits}
    return out


def predict(form, upload):
    started = time.time()
    name = (form.get("model") or MODEL).removesuffix(".pt")
    if name != MODEL.removesuffix(".pt") and not NAME.fullmatch(name):
        raise BadRequest("model must be a YOLO26 model such as yolo26x, yolo26n-seg or yolo26m-ocr")
    if not upload and not form.get("source"):
        raise BadRequest("Send an image or video as file, or an image URL or base64 image as source")
    filename, data = upload or read_source(form["source"])
    suffix = filename.rpartition(".")[2].lower()
    ocr, bits = name.endswith("-ocr"), number(form, "bits", 8, 8, 16, int)
    args = {"conf": number(form, "conf", 0.25, 0.01, 1), "iou": number(form, "iou", 0.5, 0, 0.95),
            "device": DEVICE, "verbose": False}
    if form.get("imgsz"):
        args["imgsz"] = number(form, "imgsz", 640, 32, 1920 if ocr else 1280, int)
    shown = (form.get("normalize", "").lower() in ("true", "1"), number(form, "decimals", 5, 0, 10, int), bits)
    if bits not in (8, 16):
        raise BadRequest("bits must be 8 or 16")

    with tempfile.NamedTemporaryFile(suffix=f".{suffix}") if suffix in VID_FORMATS else io.BytesIO() as f, LOCK:
        model = load(MODEL if name == MODEL.removesuffix(".pt") else f"{name}.pt")
        if suffix in VID_FORMATS:
            if model.task == "depth":
                raise BadRequest("Depth models do not accept video files")
            f.write(data)
            f.flush()
            args["vid_stride"], source = number(form, "vid_stride", 1, 1, 3600, int), f.name
        else:
            try:
                source = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
            except (OSError, Image.DecompressionBombError):
                raise BadRequest("Invalid image") from None
        images = [describe(r, *shown) for r in model.predict(source, stream=True, **args)]
    now = time.time()
    return {"images": images, "metadata": {
        "imageCount": len(images), "functionTimeAlive": round(now - STARTED, 3),
        "functionTimeCall": round(now - started, 3), "model": name, "task": model.task, "version": VERSION}}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 120  # drop stalled clients

    def reply(self, code, content):
        body = json.dumps(content).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()

    def do_GET(self):
        if self.path in ("/", "/health"):
            self.reply(200, {"status": "healthy", "model": MODEL, "version": VERSION})
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length") or -1)
            token = self.headers.get("Authorization", "").removeprefix("Bearer ").encode()
            self.close_connection = True  # the body may stay unread; set back below
            if not hmac.compare_digest(token, API_KEY.encode()):
                raise BadRequest("Unauthorized", 401)
            if self.path != "/predict":
                raise BadRequest("Not found", 404)
            if size < 0:
                raise BadRequest("Content-Length is required", 411)
            if size > MAX_BODY:
                raise BadRequest("Input too large", 413)
            body = self.rfile.read(size)
            self.close_connection = False
            self.reply(200, predict(*parse_form(body, self.headers.get("Content-Type", ""))))
        except BadRequest as e:
            self.reply(e.code, {"error": str(e)})
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as e:
            self.log_error("prediction failed: %r", e)
            self.reply(500, {"error": "Prediction failed, see the job log"})


load(MODEL).predict(np.zeros((640, 640, 3), np.uint8), device=DEVICE, verbose=False)  # download and warm up
print(f"YOLO26 API ready on port 8000 with {MODEL}", flush=True)
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
