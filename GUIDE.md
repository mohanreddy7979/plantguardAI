# Step-by-Step Project Guide: AI Plant Disease Detection Backend

Welcome to your final-year college project handbook! This guide provides a step-by-step walkthrough to set up, run, test, and explain the system during your academic evaluations.

---

## 📋 Table of Contents
1. [Prerequisites & Environment Setup](#1-prerequisites--environment-setup)
2. [Configuration (.env)](#2-configuration-env)
3. [Generating the Diagnostic Model](#3-generating-the-diagnostic-model)
4. [Running the FastAPI Server & Dashboard](#4-running-the-fastapi-server--dashboard)
5. [Visual Web Dashboard Walkthrough](#5-visual-web-dashboard-walkthrough)
6. [Step-by-Step API Testing Guide (Interactive Docs)](#6-step-by-step-api-testing-guide-interactive-docs)
7. [Training on a Real Dataset](#7-training-on-a-real-dataset)
8. [🎓 College Viva Questions & Answers](#-college-viva-questions--answers)


---

## 1. Prerequisites & Environment Setup

### Install Python
* Make sure you have **Python 3.9, 3.10, 3.11, or 3.12** installed.
* Ensure you checked **"Add Python to PATH"** during installation.

### Open Terminal / command line
Navigate to the project directory:
```bash
cd "c:\Users\MOHAN\OneDrive\Desktop\ML project"
```

### Install Project Dependencies
Run this command to download and configure TensorFlow, FastAPI, OpenCV, and other libraries:
```bash
pip install -r requirements.txt
```

---

## 2. Configuration (.env)

Duplicate the `.env.example` file and rename it to `.env`. It contains:
```env
MONGODB_URL=mongodb://localhost:27017/plant_disease_db
JWT_SECRET_KEY=9a15bdfc5d8fe88cbdfb75fcf958f2eb89bc298516da8dfbe8e03e5c94fa221b
MODEL_PATH=saved_models/plant_disease_model.h5
```

> [!TIP]
> **No cloud keys needed for testing!**
> * If `MONGODB_URL` is empty or MongoDB is offline, the server automatically boots using an **In-Memory Mock Database**.
> * If Cloudinary keys are empty, images and Grad-CAM outputs save locally to the `static/uploads/` folder.
> * This ensures your project runs anywhere immediately.

---

## 3. Generating the Diagnostic Model

Deep learning models take time to train. To let you run and test the FastAPI server immediately, we have provided a script that compiles a lightweight CNN with the correct classes and saves it instantly:

```bash
python training/generate_mock_model.py
```
* This creates `saved_models/plant_disease_model.h5`.
* Now the server can start up and execute inference.

---

## 4. Running the FastAPI Server & Dashboard

Start the backend server locally using Uvicorn:
```bash
uvicorn backend.app.main:app --reload
```
You should see:
```text
INFO:     Will watch for changes in these directories...
INFO:     Uvicorn server running on http://127.0.0.1:8000 (Press CTRL+C to quit)
Successfully loaded model from saved_models/plant_disease_model.h5
Disease seeding complete. Seeded/Updated 42 records.
```
* **Interactive Dashboard**: Open your browser and go to **`http://127.0.0.1:8000`** to interact with the frontend!
* **Swagger API Documentation**: Still available at **`http://127.0.0.1:8000/docs`** for direct endpoint queries.

---

## 5. Visual Web Dashboard Walkthrough

Open your web browser and go to 👉 **`http://127.0.0.1:8000`**. You can demonstrate these key user flows to your project examiners:

### Step 5.1: Secure Authentication
1. Click **Create Account** to switch to the signup form.
2. Fill in your name, email, and password, then click **Sign Up**.
3. A successful response registers your account, saves your session JWT in `localStorage`, and instantly transitions you to the main dashboard.
4. Note that you can click the **Logout** (power button) icon at the bottom left anytime to return to the lock screen.

### Step 5.2: Fungal & Bacterial Diagnosis
1. Under the **Diagnosis** tab, drag and drop a plant leaf image (or click to browse your system).
2. Click **Run AI Diagnosis**.
3. The dashboard displays the results panel:
   - **Diagnosis**: Predicted crop/disease name.
   - **Severity**: Colored badge (High/Medium/Low) based on environmental risk.
   - **Confidence**: Dynamic emerald progress bar displaying matching likelihood.
   - **Overlay Viewer**: Toggle between **Original** and **Grad-CAM Heatmap** to visually show the neural network's focus points.
   - **Detailed Accordions**: Expand to read symptoms, precautions, and organic/chemical treatments pulled from MongoDB.
   - **Alternative Diagnoses**: Lists alternative model classifications and match percentages.
   - *If the uploaded image is blurry, a warning box will automatically appear with Laplacian variance measurements.*

### Step 5.3: Agro-Weather Risks
1. Click the **Weather Risk** tab.
2. Search for any city (e.g. `Hyderabad` or `Chicago`) and click **Check Risk**.
3. The weather engine calculates disease threat level (High/Medium/Low) based on temperature and relative humidity.
4. Read the dynamic agricultural advisory message, and browse the list of favored fungal/bacterial pathogens. You can click on any pathogen card to immediately look it up in the database.

### Step 5.4: Conversational Chatbot
1. Click the **AI Care Assistant** tab.
2. Ask questions about organic remedies, watering schedules, or specific pests.
3. You can click the quick-suggestion chips (e.g., **Tomato Blight Cure**) to instantly submit popular queries.
4. Message history scrolls automatically in a modern chat box.

### Step 5.5: Browse the Disease Library
1. Click the **Disease Library** tab.
2. You can search the entire crop database via the search bar (e.g. typing "blight" or "rust").
3. Use the filter chips at the top (**Tomato**, **Corn**, **Rice**, etc.) to filter diseases by specific crop.

### Step 5.6: Track Personal History logs
1. Click the **My History** tab.
2. It displays a tabular history log of all diagnoses you have performed under this account.
3. Click the **Load Report** button on any historic record. The app will automatically redirect you to the **Diagnosis** tab and restore that record's data (images, heatmap, confidence, symptoms) so you can review past results.

---

## 6. Step-by-Step API Testing Guide (Interactive Docs)

If you need to query raw JSON endpoints, navigate to:
👉 **`http://127.0.0.1:8000/docs`** (FastAPI Swagger UI)

Follow these steps to demonstrate raw API functionality:

1. **Sign Up**: Expand `POST /api/v1/auth/signup`, click **Try it out**, edit details, and click **Execute**. Copy the returned `access_token`.
2. **Authorize**: Click **Authorize** at the top right, enter `Bearer <YOUR_TOKEN>`, and authorize the client.
3. **Analyze**: Go to `POST /api/v1/predict/image`, click **Try it out**, upload a photo under `file`, and execute. Review the resulting diagnosis metrics and the Cloudinary/Local static URLs.
4. **History**: Go to `GET /api/v1/predict/history` and execute. Verify your prediction is logged.

---

## 7. Training on a Real Dataset

To train the model on a real dataset like **PlantVillage**:

1. Download the dataset and organize it under a `datasets` folder:
   ```
   datasets/plant_dataset/
   ├── train/
   │   ├── Tomato___Early_blight/
   │   └── ... (other class folders)
   └── val/
       ├── Tomato___Early_blight/
       └── ... (other class folders)
   ```
2. Run the training script:
   ```bash
   python -m training.train
   ```
This script will automatically:
* Initialize a pre-trained **MobileNetV2** base.
* Perform classification head training (warmup) followed by fine-tuning (unfreezing top layers).
* Implement callbacks (Early Stopping, Checkpoints).
* Generate accuracy/loss plots and confusion matrices under `saved_models/evaluation/`.

---

## 🎓 College Viva Questions & Answers

Be prepared for these common questions during your final-year project evaluation:

### Q1: What is the main objective of this project?
> **Answer**: To build an automated agricultural diagnostics dashboard and API. It allows users to upload photos of diseased crops, receive deep-learning-based disease classifications, and get immediate treatment recommendations, combined with explainable visual heatmaps (Grad-CAM).

### Q2: What model did you use for Image Classification and why?
> **Answer**: We chose **MobileNetV2** as the base model using **Transfer Learning**. MobileNetV2 is optimized for mobile applications because of its lightweight architecture (depthwise separable convolutions), making it fast to run on CPU backends (like standard local servers or cheap hosting) while retaining high diagnostic accuracy (90%+).

### Q3: What is Grad-CAM and why is it included?
> **Answer**: **Grad-CAM** stands for *Gradient-weighted Class Activation Mapping*. Deep learning models are often criticised as "black boxes". Grad-CAM uses the gradients flowing into the final convolutional layer to highlight the exact regions in the leaf photo (e.g., spots, lesions) that influenced the model's prediction. This builds trust with farmers and examiners by explaining the network's reasoning.

### Q4: How is the image validation/blur check implemented?
> **Answer**: We use **OpenCV's Laplacian Variance** method. A sharp image has high variance in pixel intensities (many edges), whereas a blurry or low-quality image has low variance. If the calculated Laplacian variance falls below a threshold (e.g. 100), the API warns the user that the image is too blurry for reliable diagnostics.

### Q5: Why did you use FastAPI over Django or Flask?
> **Answer**: FastAPI is a modern, high-performance web framework based on ASGI. It supports asynchronous concurrency out of the box, meaning it can handle many concurrent image upload connections efficiently. It also provides automatic Pydantic data validation and generates interactive Swagger documentation instantly.

### Q6: How is the frontend dashboard served?
> **Answer**: The frontend is built as a Single Page Application (SPA) using vanilla HTML5, CSS3, and JavaScript (with no complex node compilation step). It is mounted at the FastAPI root `/` using `StaticFiles(directory="frontend", html=True)`. This allows the API and visual dashboard to run on the exact same port and origin, eliminating CORS issues and keeping the deployment footprint minimal.

