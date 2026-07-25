import cv2
import os
import pickle
import numpy as np

# ==========================================
# Configuration
# ==========================================

DATASET = "dataset"
TRAINER = "trainer"

os.makedirs(TRAINER, exist_ok=True)

# ==========================================
# Create LBPH Recognizer
# ==========================================

recognizer = cv2.face.LBPHFaceRecognizer_create()

faces = []
labels = []

label_ids = {}
current_id = 0

# ==========================================
# Read Dataset
# ==========================================

for person in os.listdir(DATASET):

    person_path = os.path.join(DATASET, person)

    if not os.path.isdir(person_path):
        continue

    if person not in label_ids:
        label_ids[person] = current_id
        current_id += 1

    label = label_ids[person]

    for image_name in os.listdir(person_path):

        image_path = os.path.join(person_path, image_name)

        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            continue

        image = cv2.resize(image, (200, 200))

        faces.append(image)
        labels.append(label)

# ==========================================
# Check Dataset
# ==========================================

if len(faces) == 0:
    print("No face images found in dataset!")
    exit()

# ==========================================
# Train Model
# ==========================================

recognizer.train(faces, np.array(labels))

# ==========================================
# Save Model
# ==========================================

recognizer.save(os.path.join(TRAINER, "model.yml"))

with open(os.path.join(TRAINER, "labels.pickle"), "wb") as f:
    pickle.dump({v: k for k, v in label_ids.items()}, f)

# ==========================================
# Success Message
# ==========================================

print("=" * 45)
print(" Face Recognition Training Completed ")
print("=" * 45)
print(f"Students Trained : {len(label_ids)}")
print(f"Total Images     : {len(faces)}")
print(f"Model Saved      : {os.path.join(TRAINER, 'model.yml')}")
print(f"Labels Saved     : {os.path.join(TRAINER, 'labels.pickle')}")
print("=" * 45)