# Ultralytics YOLO26

Run [YOLO26](https://platform.ultralytics.com/ultralytics/yolo26), Ultralytics' family of real-time vision models, on a
Nosana GPU. It covers object detection, instance and semantic segmentation, pose, oriented boxes (OBB), depth,
classification and OCR.

| Variant | What you get | Port |
| --- | --- | --- |
| **YOLO26 API** | `POST /predict` that returns JSON, protected by a key | 8000 |
| **YOLO26 Web UI** | Ultralytics' own page for trying models on images and videos. No login | 8501 |

Both use the [`djmbritt/yolo26`](https://hub.docker.com/r/djmbritt/yolo26) image and need a host with CUDA 13 drivers.
It is the official `ultralytics/ultralytics:8.4.264` image plus the two scripts in this folder. Weights are not in the
image: they are downloaded from Ultralytics the first time a model is used.

## API

The API takes the same request as a dedicated endpoint on
[Ultralytics Platform](https://docs.ultralytics.com/platform/deploy/inference/), so client code written for one works
here once you change the URL and key.

| Variable | Default | Meaning |
| --- | --- | --- |
| `API_KEY` | `change-me-yolo26` | Key clients must send. **Change it before you deploy** |
| `MODEL` | `yolo26x.pt` | Model loaded at startup. Also accepts a URL to your own trained `.pt` file |

```bash
curl https://<your-deployment-url>/predict \
  -H "Authorization: Bearer <your API_KEY>" \
  -F "file=@image.jpg"
```

```json
{
  "images": [{
    "shape": [1080, 810],
    "results": [
      {"name": "bus", "class": 5, "confidence": 0.8806, "box": {"x1": 0.0, "y1": 230.48, "x2": 803.19, "y2": 750.7}}
    ],
    "speed": {"preprocess": 1.6, "inference": 33.7, "postprocess": 0.9}
  }],
  "metadata": {"imageCount": 1, "model": "yolo26n", "task": "detect"}
}
```

One deployment serves all 40 models. Add a `model` field to use another one for a single request:

```bash
curl https://<your-deployment-url>/predict \
  -H "Authorization: Bearer <your API_KEY>" \
  -F "model=yolo26m-ocr" -F "source=https://example.com/receipt.jpg"
```

Model names are `yolo26` + a size (`n`, `s`, `m`, `l`, `x`, from fastest to most accurate) + a task:

| Task | Suffix | Returned for each image |
| --- | --- | --- |
| Detection | none | Boxes |
| Instance segmentation | `-seg` | Boxes and outlines (`segments`) |
| Semantic segmentation | `-sem` | Share of the image per class, and a class map (`semantic_mask`, PNG) |
| Depth | `-depth` | Depth map (`depth`, PNG). Meters = pixel x `max` / 255, or / 65535 with `bits=16` |
| Classification | `-cls` | Top 5 classes |
| Pose | `-pose` | Boxes and `keypoints` |
| Oriented boxes | `-obb` | Rotated boxes. Trained on aerial images |
| OCR | `-ocr` | `text`, `confidence` and `polygon` |

### Request fields

| Field | Default | Meaning |
| --- | --- | --- |
| `file` | | Image or video, up to 32 MB |
| `source` | | An image or video URL, or a base64 image, instead of `file` |
| `model` | `MODEL` | YOLO26 model for this request |
| `conf` | 0.25 | Minimum confidence, 0.01 to 1 |
| `iou` | 0.5 | Overlap allowed between boxes, 0 to 0.95 |
| `imgsz` | the model's own | Inference size, 32 to 1280, or up to 1920 for OCR |
| `normalize` | false | Return coordinates from 0 to 1 |
| `decimals` | 5 | Decimal places in coordinates |
| `vid_stride` | 1 | Use every Nth video frame |
| `bits` | 8 | Depth map precision, 8 or 16 |

`GET /health` needs no key and answers once the model is loaded.

Differences from Ultralytics Platform: the `model` field is extra, OCR results use the Ultralytics Python package's
field names, and live camera streams, HEIC images, PDFs and 12-bit depth maps are not supported. Predictions run one at
a time, and a video holds the queue until it is finished.

On an RTX 3080, `yolo26x` took about 13 ms per 640-pixel image, or about 22 ms including decoding and the reply
(median of 15 requests, network time not included).

## Web UI

Open the deployment URL, set the source to **image** or **video**, choose a model and upload a file. The page shows the
original beside the result.

- Only the first few classes are selected at first. Tick the box for all classes to detect everything.
- The **webcam** source means a camera on the server, so it does not work here.
- OCR models are not in the list. Use the API for those.
- Anyone with the URL can use the page, so use the API variant for anything private.

## Changing the scripts

`server.py` (API) and `web_ui.py` (Web UI) are copied into the image by
[`dockerfiles/Dockerfile.yolo26`](../../dockerfiles/Dockerfile.yolo26). After editing one, build and push a new tag from
the repository root, then set it as `image` in both job definitions:

```bash
docker build -f dockerfiles/Dockerfile.yolo26 -t <repo>/yolo26:8.4.264-2 templates/YOLO26
docker push <repo>/yolo26:8.4.264-2
```

`web_ui.py` starts Ultralytics' own page with one change: it reads the whole upload before replying, because the Nosana
proxy otherwise cuts larger uploads short.

## License

YOLO26 and the Ultralytics package are [AGPL-3.0](https://github.com/ultralytics/ultralytics/blob/main/LICENSE). For use
in a closed-source product, see [Ultralytics licensing](https://www.ultralytics.com/license).
