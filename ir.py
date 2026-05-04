import cv2
import numpy as np

# 1. Check OpenCV version
print("OpenCV version:", cv2.__version__)

# 2. Create a blank image with OpenCV (black background)
image = np.zeros((300, 300, 3), dtype=np.uint8)

# 3. Draw a red circle
cv2.circle(image, center=(150, 150), radius=100, color=(0, 0, 255), thickness=5)

# 4. Put some text
cv2.putText(image, "OpenCV", (70, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

# 5. Show the image
cv2.imshow("Test Image", image)
cv2.waitKey(0)
cv2.destroyAllWindows()