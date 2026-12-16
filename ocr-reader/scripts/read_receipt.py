import sys
from rapidocr_onnxruntime import RapidOCR

rows, _ = RapidOCR()(sys.argv[1])
if not rows:
    raise ValueError("No text detected")
for row in rows:
    print(row[1])
