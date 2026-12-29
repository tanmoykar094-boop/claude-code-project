"""Cut the presenter out of a photo and save it as assets/person.png.

Usage: python cut_person.py PHOTO
The bottom edge of PHOTO becomes the bottom edge of the cut-out, so crop away
any desk or laptop first. rembg downloads its model on first use.
"""
import sys
import numpy as np, cv2
from PIL import Image
from rembg import remove, new_session

c = np.array(remove(Image.open(sys.argv[1]).convert("RGB"), session=new_session("u2net_human_seg")))
n, l, s, _ = cv2.connectedComponentsWithStats((c[:, :, 3] > 128).astype(np.uint8))
keep = cv2.dilate((l == 1 + np.argmax(s[1:, 4])).astype(np.uint8), np.ones((5, 5), np.uint8))
c[:, :, 3] *= keep
o = Image.fromarray(c)
o = o.crop(o.getbbox())
o.save("assets/person.png")
print(o.size)
