import cv2
import numpy as np
import cvzone
from collections import defaultdict

from coin_classifier import CoinClassifier
from utils import contour_to_diameter, contour_to_area_mm2

from cvzone.SerialModule import SerialObject

# ---------------- CONFIG ----------------
A4_WIDTH_MM = 210
A4_HEIGHT_MM = 297
PIXEL_PER_MM_SCALE = 3



WARPED_WIDTH = A4_WIDTH_MM * PIXEL_PER_MM_SCALE
WARPED_HEIGHT = A4_HEIGHT_MM * PIXEL_PER_MM_SCALE

MIN_AREA = 1000
# ----------------------------------------

cap = cv2.VideoCapture(1)
cap.set(3, 1280)
cap.set(4, 720)
# cap.set(10, 160)  # brightness


cv2.namedWindow("Coin Counter", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Coin Counter", 900, 600)

classifier = CoinClassifier("coins.json")

detection_mode = True
paper_corners = None


esp32 = SerialObject(portNo="COM9", baudRate=9600, digits=5)

# ---------- PAPER DETECTION ----------
def reorder_points(points):
    points = points.reshape((4, 2))
    new_points = np.zeros((4, 1, 2), dtype=np.int32)

    add = points.sum(1)
    new_points[0] = points[np.argmin(add)]
    new_points[3] = points[np.argmax(add)]

    diff = np.diff(points, axis=1)
    new_points[1] = points[np.argmin(diff)]
    new_points[2] = points[np.argmax(diff)]

    return new_points


def find_paper_corners(img):
    img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    img_blur = cv2.GaussianBlur(img_gray, (5, 5), 1)
    img_canny = cv2.Canny(img_blur, 50, 150)

    img_contours, con_found = cvzone.findContours(
        img, img_canny, minArea=50000, filter=[4]
    )

    if con_found:
        largest = con_found[0]['cnt']
        peri = cv2.arcLength(largest, True)
        approx = cv2.approxPolyDP(largest, 0.02 * peri, True)
        return reorder_points(approx)

    return None


# ---------- PREPROCESS ----------
def preprocess(img):
    imgPre = cv2.GaussianBlur(img, (5, 5), 1)
    imgPre = cv2.Canny(imgPre, 10, 150)

    kernel = np.ones((3, 3))
    imgPre = cv2.dilate(imgPre, kernel, iterations=3)
    # imgPre = cv2.morphologyEx(imgPre, cv2.MORPH_CLOSE, kernel)
    imgPre = cv2.erode(imgPre, kernel, iterations=2)

    return imgPre


# ---------- MAIN LOOP ----------
while True:
    success, img = cap.read()
    if not success:
        break

    img_display = img.copy()
    imgOverlay = np.zeros_like(img, dtype=np.uint8)

    # ---------------- DETECTION MODE ----------------
    if detection_mode:
        corners = find_paper_corners(img)

        if corners is not None:
            paper_corners = corners

            # Draw contours
            cv2.drawContours(img_display, [paper_corners], -1, (0, 255, 0), 5)
            cv2.drawContours(imgOverlay, [paper_corners], -1, (255, 255, 0), 10)

            cvzone.putTextRect(
                img_display,
                "Paper Detected! Press 'c'",
                (50, 50),
                scale=2,
                thickness=2,
                colorR=(0, 255, 0),
            )
        else:
            cvzone.putTextRect(
                img_display,
                "A4 Paper Not Detected",
                (50, 50),
                scale=2,
                thickness=2,
                colorR=(0, 0, 255),
            )

    # ---------------- MEASUREMENT MODE ----------------
    else:
        # Warp perspective
        pts1 = np.float32(paper_corners)
        pts2 = np.float32([
            [0, 0],
            [WARPED_WIDTH, 0],
            [0, WARPED_HEIGHT],
            [WARPED_WIDTH, WARPED_HEIGHT],
        ])

        matrix = cv2.getPerspectiveTransform(pts1, pts2)
        img_warped = cv2.warpPerspective(img, matrix, (WARPED_WIDTH, WARPED_HEIGHT))

        img_display = img_warped.copy()
        imgOverlay = np.zeros_like(img_warped, dtype=np.uint8)

        # Preprocess for contours
        imgPre = preprocess(img_warped)

        imgContours, conFound = cvzone.findContours(
            img_warped, imgPre, minArea=MIN_AREA
        )

        totals = defaultdict(float)

        if conFound:
            for contour in conFound:
                peri = cv2.arcLength(contour['cnt'], True)
                approx = cv2.approxPolyDP(contour['cnt'], 0.02 * peri, True)

                # Filter circular objects
                if len(approx) > 5:
                    # diameter_mm = contour_to_diameter(
                    #     contour, PIXEL_PER_MM_SCALE
                    # )

                    # area_mm2 = contour_to_area_mm2(contour, PIXEL_PER_MM_SCALE)
                    # coin = classifier.classify(area_mm2)

                    pixel_area = contour['area']

                    coin = classifier.classify(pixel_area)

                    if coin:
                        totals[coin["currency"]] += coin["value"]

                        x, y, w, h = contour['bbox']

                        # Draw bounding box
                        cv2.rectangle(
                            img_display, (x, y), (x + w, y + h), (0, 255, 0), 2
                        )

                        # Fill contour on overlay
                        cv2.fillPoly(
                            imgOverlay,
                            [np.array(contour['cnt'])],
                            (255, 255, 0)
                        )

                        # Label
                        cv2.putText(
                            img_display,
                            f"{coin['name']} ({coin['currency']})",
                            (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 255, 0),
                            2,
                        )

        # Display totals
        y_offset = 30
        for currency, value in totals.items():
            cv2.putText(
                img_display,
                f"{currency}: {value}",
                (20, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 0, 0),
                2,
            )
            y_offset += 30

        # total_sum = sum(totals.values())
        # esp32.sendData([total_sum])

        cfa_total = int(totals.get("CFA", 0))
        sar_total = int(totals.get("SAR", 0))

        esp32.sendData([cfa_total, sar_total])
        # debug view
        # cv2.imshow("Warped Preprocess", imgPre)

    # ---------------- STACKED DISPLAY ----------------
    imgStacked = cvzone.stackImages([img_display, imgOverlay], 2, 1)
    cv2.imshow("Coin Counter", imgStacked)

    # ---------------- KEY CONTROLS ----------------
    key = cv2.waitKey(1) & 0xFF

    if key == ord('c') and paper_corners is not None:
        detection_mode = False
        print("Switched to Measurement Mode")

    if key == ord('r'):
        detection_mode = True
        paper_corners = None
        print("Reset to Detection Mode")

    if key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()