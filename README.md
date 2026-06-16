<div align="center">

# 💳 CardVision

### Read a card from a single photo — **YOLO-OBB** detection + **PaddleOCR**, served by **FastAPI**, with a polished **Streamlit** UI.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![PaddleOCR](https://img.shields.io/badge/PaddleOCR-PP--OCRv5-0062B0)
![Ultralytics](https://img.shields.io/badge/YOLO-OBB-111F68)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-3DA639)

<img src="assets/demo_detections.jpg" width="540" alt="CardVision detecting card fields"/>

</div>

---

**CardVision** takes a photo of the front of a credit/debit card and returns the **card number**, **cardholder name**, and **expiry date**. A YOLO **oriented-bounding-box** model locates the card and each field, every field is perspective-corrected, **PaddleOCR (PP-OCRv5)** reads the text, and a cleaning layer normalises the result (16-digit number, `DEC2006 → 12/06` expiry, letters-only names).

> ⚠️ **The demo images below are redacted.** Never commit real card numbers — see [Responsible use](#-responsible-use).

---

## ✨ Features

- 🎯 **YOLO-OBB detection** — oriented boxes hug tilted cards, so angled photos still work.
- 🪪 **Two-stage pipeline** — detect the whole card → crop → detect the fields *inside* the card.
- 📐 **Perspective correction** — each field is warped flat before it reaches the OCR.
- 🔠 **PaddleOCR PP-OCRv5** — high-accuracy server recognition model.
- 🧹 **Smart cleaning** — 16-digit number, expiry normalised to `MM/YY` (even `AUG2008`), names stripped to letters.
- ⚡ **FastAPI backend** — a single stateless `/extract` endpoint with interactive `/docs`.
- 🎨 **Streamlit UI** — drag-and-drop upload, a live card visual, brand detection, and inline validation badges.
- 🔍 **Debuggable** — the straightened field crops are saved to disk so you can see exactly what the OCR saw.

---

## 🖼️ Demo

| Input (redacted) | Field detection (OBB + confidence) |
|:---:|:---:|
| <img src="assets/demo_input.jpg" width="340"/> | <img src="assets/demo_detections.jpg" width="340"/> |

---

## 🧠 How it works

```mermaid
flowchart LR
    A[Upload card image] --> B[FastAPI&nbsp;/extract]
    B --> C[YOLO-OBB:<br/>detect front_side]
    C --> D[Crop the card]
    D --> E[YOLO-OBB:<br/>detect number / holder / expiry]
    E --> F[Perspective transform<br/>each field]
    F --> G[PaddleOCR<br/>PP-OCRv5 recognition]
    G --> H[Clean & normalise<br/>16-digit / MM-YY / letters]
    H --> I[JSON fields]
    I --> J[Streamlit fills the form]
```

1. **Upload** a photo of the card front in the Streamlit app.
2. The image is POSTed to the FastAPI `/extract` endpoint.
3. **YOLO-OBB** finds the highest-confidence `front_side` and the card is cropped.
4. The model runs again on the crop to locate `card_number`, `holder_name`, `exp_date`.
5. Each field's 4 oriented corners are **perspective-warped** into a straight rectangle.
6. **PaddleOCR** reads each straightened crop.
7. The text is **cleaned/normalised**, and the resulting JSON populates the form.

---

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Field detection | [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) (oriented bounding boxes) |
| Text recognition | [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) — PP-OCRv5 `TextRecognition` |
| Image processing | OpenCV · NumPy |
| Backend | FastAPI · Uvicorn |
| Frontend | Streamlit |

---

## 📁 Project structure

```
credit_card/
├── backend/
│   └── main.py          # FastAPI: YOLO detection + PaddleOCR + cleaning
├── frontend/
│   ├── app.py           # Streamlit UI (upload → extract → form)
│   ├── scanner.py       # backend client (check_health, extract_image)
│   └── ui.py            # theme, live card visual, validation, badges
├── models/
│   └── best_card.pt     # your trained YOLO-OBB model  ← you provide this
├── assets/              # redacted demo images for this README
├── run_yolo.py          # quick: run the detector on one image
├── requirements.txt
└── README.md
```

---

## 🚀 Setup

### 1. Prerequisites
- **Python 3.12**
- A trained **YOLO-OBB** model with these classes, saved to `models/best_card.pt`:
  `back_side`, `card_number`, `exp_date`, `front_side`, `holder_name`

### 2. Clone
```bash
git clone https://github.com/<your-username>/cardvision.git
cd cardvision
```

### 3. Create & activate a virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
```

### 4. Install PaddlePaddle (CPU build)
```bash
python -m pip install paddlepaddle==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
```
> Using a GPU? Follow the official [PaddlePaddle install guide](https://www.paddlepaddle.org.cn/en/install/quick) for the CUDA build instead.

### 5. Install PaddleOCR
```bash
python -m pip install "paddleocr[all]"
```

### 6. Install the remaining dependencies
```bash
python -m pip install -r requirements.txt
```

### 7. Models
- **YOLO** — put your trained weights at `models/best_card.pt` (the code resolves this path relative to the repo, so no edits needed).
- **PaddleOCR** — nothing to download by hand. The recognition model is fetched from the official source on first run:
  ```python
  # backend/main.py
  model_recognition = TextRecognition(model_name="PP-OCRv5_server_rec")  # auto-downloads & caches
  ```

---

## ▶️ Running

**Backend** (terminal 1):
```bash
uvicorn backend.main:app --reload --port 8000
```

**Frontend** (terminal 2, same venv):
```bash
streamlit run frontend/app.py
```

Open **http://localhost:8501**, confirm the sidebar shows **🟢 reachable**, drag in a card-front image, and click **🔍 Extract fields**.

**Test the backend on its own** (no UI needed): open **http://localhost:8000/docs** → `POST /extract` → upload an image.

**Sanity-check the detector** on a single image:
```bash
python run_yolo.py            # reads trial_image.* → writes yolo_result.jpg
```

---

## 🔌 API

| Method | Path | Body | Returns |
|---|---|---|---|
| `GET` | `/health` | — | `{"status": "OK"}` |
| `POST` | `/extract` | multipart, file field `image` | `{"fields": { ... }}` |

```jsonc
// POST /extract  →  fields present only when detected
{
  "fields": {
    "card_number": { "value": "4505030107747536", "confidence": 0.99 },
    "card_holder": { "value": "GADE VRUSHALI",    "confidence": 0.95 },
    "expiry":      { "value": "12/25",            "confidence": 0.96 }
  }
}
```

---

## 🧹 Field cleaning

Raw OCR is normalised before it's returned (falling back to the raw text if a rule can't be satisfied, so nothing detected is ever dropped):

- **Card number** — digits only, accepted when it's exactly **16 digits**.
- **Cardholder** — letters and spaces only (digits/symbols removed), upper-cased.
- **Expiry** — normalised to `MM/YY`, including the **alphabetic month** format via a month map:

  | OCR text | Output |
  |---|---|
  | `DEC2006` | `12/06` |
  | `AUG2008` | `08/08` |
  | `08 / 2027` | `08/27` |

---

## 🔒 Responsible use

This is an **educational / demo** project.

- The demo images here are **redacted**; the originals (real cards) are excluded via `.gitignore`. Do the same with any real card images.
- **Never store the full PAN or the CVV** — PCI-DSS forbids storing CVV at all.
- For real payments, send the number straight to a payment processor (Stripe, Adyen, …) to **tokenize** it, and keep only the token + last 4 digits.
- Serve the backend over HTTPS and don't log raw card numbers.

---

## 🗺️ Roadmap

- [ ] Multi-frame / multi-shot majority voting for higher OCR accuracy
- [ ] Glare & shadow removal before OCR
- [ ] Luhn validation surfaced in the API response
- [ ] Back-of-card flow (and explicit "show the front" guidance)
- [ ] Dockerfile + GPU inference
- [ ] Tokenization integration example

---

## 🙌 Acknowledgements

[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) · [Ultralytics](https://github.com/ultralytics/ultralytics) · [FastAPI](https://fastapi.tiangolo.com/) · [Streamlit](https://streamlit.io/) · [OpenCV](https://opencv.org/)

## 📄 License

Released under the **MIT License** — add a `LICENSE` file with your name to make it official.
