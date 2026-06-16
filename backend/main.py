from fastapi import FastAPI
import numpy as np
import cv2
import re
from pathlib import Path
from fastapi import File,UploadFile
from ultralytics import YOLO
from paddleocr import TextRecognition
app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent.parent          # repo root (credit_card/)

model = YOLO(str(BASE_DIR / "models" / "best_card.pt"))
# PP-OCRv5 server recognition model — auto-downloads from the official source on first run
model_recognition = TextRecognition(model_name="PP-OCRv5_server_rec")
FRONT_CLASS = "front_side"


NAME_TO_FIELD = {
     "card_number":"card_number",
     "holder_name":"card_holder",
     "exp_date":"expiry"
}

@app.get("/health")
def health():
    return {"status":"OK"}

@app.post("/extract")
async def extract(image : UploadFile = File(...)):
      raw = await image.read()                                    
      frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
      if frame is None:
          return {"fields": {}}                                  
      result = model(frame,verbose = False)[0]

      best_card = None

      for cls_t,conf_t,corner_t in zip(result.obb.cls,result.obb.conf,result.obb.xyxyxyxy):
           if model.names[int(cls_t)] != FRONT_CLASS:
                continue
           conf = float(conf_t) 
           if best_card is None or conf > best_card[1]:
                best_card = (corner_t.cpu().numpy(),conf)

      if best_card is None:
           return {"fields" : {}}
      corners = best_card[0]
      x1,y1 = corners[:,0].min(),corners[:,1].min()
      x2, y2 = corners[:, 0].max(), corners[:, 1].max()
      card_crop = frame[int(y1):int(y2), int(x1):int(x2)]
      
      fields_found = detect_fields(card_crop)
      print("fields found:", list(fields_found))

      fields = {}
      for field, (corners, conf) in fields_found.items():
          warped = warp_field(card_crop, corners)
          cv2.imwrite(f"debug_{field}.jpg", warped)       # optional: see the straightened crop
          text, score = recognize_text(warped)
          value = clean(field, text) or text      # fall back to raw OCR so nothing detected is dropped
          if value:
              fields[field] = {"value": value, "confidence": score}

      print("recognized:", fields)
      return {"fields": fields}



def detect_fields(card_crop):
     best = {}
     result = model(card_crop,verbose=False)[0]
     for cls_t,conf_t,corners_t in zip(result.obb.cls,result.obb.conf,result.obb.xyxyxyxy):
          field = NAME_TO_FIELD.get(model.names[int(cls_t)])
          if field is None:
               continue
          conf = float(conf_t)
          if field not in best or conf > best[field][1]:
               best[field] = (corners_t.cpu().numpy(),conf)
     return best


def order_points(pts):
     rect = np.zeros((4,2),dtype = "float32")
     s = pts.sum(axis = 1)
     rect[0] = pts[np.argmin(s)]
     rect[2] = pts[np.argmax(s)]
     d = np.diff(pts,axis = 1)
     rect[1] = pts[np.argmin(d)]
     rect[3] = pts[np.argmax(d)]
     return rect

def warp_field(card_crop,corners):
     rect = order_points(corners.astype("float32"))
     (tl,tr,br,bl) = rect

     width = int(max(np.linalg.norm(br-bl),np.linalg.norm(tr-tl)))
     height = int(max(np.linalg.norm(tr-br),np.linalg.norm(tl-bl)))

     dst = np.array([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
                     dtype="float32")
     M = cv2.getPerspectiveTransform(rect, dst)          # the mapping matrix
     return cv2.warpPerspective(card_crop, M, (width, height))


def recognize_text(warped):
     """Run PaddleOCR recognition on a straightened field crop. Returns (text, score)."""
     text, score = "", 0.0
     for res in model_recognition.predict(input=warped, batch_size=1):
          text = res["rec_text"]
          score = float(res["rec_score"])
     return text, score


MONTHS = {"JAN": "01", "FEB": "02", "MAR": "03", "APR": "04", "MAY": "05", "JUN": "06",
          "JUL": "07", "AUG": "08", "SEP": "09", "OCT": "10", "NOV": "11", "DEC": "12"}


def clean_number(text):
    """Keep digits only; accept only if exactly 16 digits, else None."""
    digits = re.sub(r"\D", "", text)
    return digits if len(digits) == 16 else None


def clean_holder(text):
    """Letters and spaces only (any digits/symbols are dropped); uppercase."""
    name = re.sub(r"[^A-Za-z ]", "", text)      # remove digits, punctuation, etc.
    name = " ".join(name.split()).upper()       # collapse extra spaces, uppercase
    return name or None


def clean_expiry(text):
    """Normalize expiry to MM/YY. Handles 'DEC2006' -> '12/06' and '08/27' -> '08/27'."""
    t = text.upper().strip()
    for name, num in MONTHS.items():                       # case 1: alphabetic month
        if name in t:
            yr = re.search(r"\d+", t)
            if yr:
                return f"{num}/{yr.group()[-2:]}"
    m = re.search(r"(\d{1,2})\s*[/\-]\s*(\d{2,4})", t)      # case 2: numeric MM/YY
    if m:
        return f"{m.group(1).zfill(2)}/{m.group(2)[-2:]}"
    return None


def clean(field, text):
    if field == "card_number":
        return clean_number(text)
    if field == "card_holder":
        return clean_holder(text)
    if field == "expiry":
        return clean_expiry(text)
    return None

                                     

