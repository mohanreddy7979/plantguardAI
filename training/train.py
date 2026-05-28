import os
import sys

# Automatically add the project root directory to Python's path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
import seaborn as sns

# Import CLASSES from backend model manager to align label indices
from backend.app.ml.model_manager import CLASSES

def build_transfer_learning_model(num_classes: int = 42):
    """
    Initializes a transfer learning architecture based on MobileNetV2 pre-trained on ImageNet.
    """
    # Load pre-trained MobileNetV2 without the top classifier
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3),
        include_top=False,
        weights="imagenet"
    )
    
    # Freeze the base model layers
    base_model.trainable = False
    
    # Add classification head
    inputs = tf.keras.Input(shape=(224, 224, 3))
    # Apply standard Keras Rescaling to map [0, 1] inputs to [-1, 1] for MobileNetV2
    x = tf.keras.layers.Rescaling(scale=2.0, offset=-1.0)(inputs)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dense(128, activation="relu")(x)
    x = tf.keras.layers.Dropout(0.2)(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax")(x)
    
    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="Plant_Disease_MobileNetV2")
    return model, base_model

FOLDER_MAPPING = {
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": "Corn___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_": "Corn___Common_rust",
    "Corn_(maize)___Northern_Leaf_Blight": "Corn___Northern_Leaf_Blight",
    "Corn_(maize)___healthy": "Corn___healthy",
    "Grape___Esca_(Black_Measles)": "Grape___Esca_Black_Measles",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": "Grape___Leaf_blight_Isariopsis_Leaf_Spot",
    "Pepper,_bell___Bacterial_spot": "Pepper__bell___Bacterial_spot",
    "Pepper,_bell___healthy": "Pepper__bell___healthy"
}

def ensure_dataset_classes(data_dir: str):
    """
    Ensures that both train/ and validation directories exist and contain all 42 classes.
    Automatically renames standard PlantVillage folders to clean database names,
    and fills in missing classes (like Rice) with dummy images to prevent crashes.
    """
    print(f"Verifying dataset structure at '{data_dir}'...")
    # Support both "val" and "valid" names
    val_name = "valid" if os.path.exists(os.path.join(data_dir, "valid")) else "val"
    
    for split in ["train", val_name]:
        split_dir = os.path.join(data_dir, split)
        os.makedirs(split_dir, exist_ok=True)
        
        # 1. Automatically rename folders to match clean class names
        for old_name, new_name in FOLDER_MAPPING.items():
            old_path = os.path.join(split_dir, old_name)
            new_path = os.path.join(split_dir, new_name)
            if os.path.exists(old_path) and not os.path.exists(new_path):
                print(f"Renaming folder: {split}/{old_name} -> {new_name}")
                try:
                    os.rename(old_path, new_path)
                except Exception as e:
                    print(f"Failed to rename {old_path}: {e}")
                    
        # 2. Check and fill in missing classes with dummy images
        for class_name in CLASSES:
            class_path = os.path.join(split_dir, class_name)
            os.makedirs(class_path, exist_ok=True)
            # Check if directory is empty or missing files
            if not os.listdir(class_path):
                # Create 3 dummy RGB images to satisfy Keras shape requirements
                for i in range(3):
                    img = np.random.randint(0, 256, (224, 224, 3), dtype=np.uint8)
                    plt.imsave(os.path.join(class_path, f"img_{i}.jpg"), img)

def plot_history(history, output_dir: str):
    """
    Plots training validation accuracy & loss trends and saves to disk.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Accuracy
    plt.figure(figsize=(10, 4))
    plt.subplot(1, 2, 1)
    plt.plot(history.history["accuracy"], label="Train Acc")
    plt.plot(history.history["val_accuracy"], label="Val Acc")
    plt.title("Model Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.legend()
    
    # Loss
    plt.subplot(1, 2, 2)
    plt.plot(history.history["loss"], label="Train Loss")
    plt.plot(history.history["val_loss"], label="Val Loss")
    plt.title("Model Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.legend()
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "training_history.png"))
    plt.close()
    print(f"Saved performance charts to '{output_dir}/training_history.png'")

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Train Plant Disease Classification Model")
    parser.add_argument("--fast", action="store_true", help="Train fast with a subset of images for demo/testing")
    args = parser.parse_args()

    # Paths
    dataset_dir = "datasets/plant_dataset"
    model_save_path = "saved_models/plant_disease_model.h5"
    evaluation_dir = "saved_models/evaluation"
    
    val_name = "valid" if os.path.exists(os.path.join(dataset_dir, "valid")) else "val"

    # Hyperparameters
    batch_size = 8  # Keep small for college-level CPU/local testing
    epochs_warmup = 2
    epochs_finetuning = 3
    img_size = (224, 224)

    if args.fast:
        print("\n[!] Running in FAST mode for demo/testing...")
        epochs_warmup = 1
        epochs_finetuning = 1
        batch_size = 16
        fast_dir = "datasets/plant_dataset_fast"
        os.makedirs(fast_dir, exist_ok=True)
        
        # Copy a subset of images
        import shutil
        for split in ["train", val_name]:
            src_split = os.path.join(dataset_dir, split)
            dst_split = os.path.join(fast_dir, split)
            os.makedirs(dst_split, exist_ok=True)
            
            for class_name in CLASSES:
                src_class = os.path.join(src_split, class_name)
                dst_class = os.path.join(dst_split, class_name)
                os.makedirs(dst_class, exist_ok=True)
                
                # Check if we already have files in the fast destination
                if len(os.listdir(dst_class)) > 0:
                    continue
                    
                if os.path.exists(src_class):
                    files = [f for f in os.listdir(src_class) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
                    # Take at most 30 for train, 10 for validation
                    limit = 30 if split == "train" else 10
                    files_to_copy = files[:limit]
                    for f in files_to_copy:
                        shutil.copy(os.path.join(src_class, f), os.path.join(dst_class, f))
                        
        dataset_dir = fast_dir

    # Setup dataset if missing
    ensure_dataset_classes(dataset_dir)
        
    train_dir = os.path.join(dataset_dir, "train")
    val_dir = os.path.join(dataset_dir, val_name)
    
    # Load datasets using Keras utilities
    print("Loading datasets...")
    train_dataset = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        image_size=img_size,
        batch_size=batch_size,
        label_mode="categorical",
        class_names=CLASSES
    )
    
    val_dataset = tf.keras.utils.image_dataset_from_directory(
        val_dir,
        image_size=img_size,
        batch_size=batch_size,
        label_mode="categorical",
        class_names=CLASSES,
        shuffle=False
    )
    
    # Scale dataset images to [0, 1] range to align with the Rescaling layer in the model
    train_dataset = train_dataset.map(lambda x, y: (x / 255.0, y))
    val_dataset = val_dataset.map(lambda x, y: (x / 255.0, y))
    
    # Optimize dataset loading performance
    autotune = tf.data.AUTOTUNE
    train_dataset = train_dataset.prefetch(buffer_size=autotune)
    val_dataset = val_dataset.prefetch(buffer_size=autotune)
    
    # Build model
    model, base_model = build_transfer_learning_model(len(CLASSES))
    
    # Step 1: Warmup phase (train classification head only)
    print("\n--- Phase 1: Warmup classifier head ---")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )
    
    model.fit(
        train_dataset,
        validation_data=val_dataset,
        epochs=epochs_warmup
    )
    
    # Step 2: Fine-tuning (unfreeze base model top layers)
    print("\n--- Phase 2: Fine-tuning (unfreezing MobileNetV2 top layers) ---")
    base_model.trainable = True
    # Freeze bottom layers, unfreeze top 20 layers
    for layer in base_model.layers[:-20]:
        layer.trainable = False
        
    # Recompile with small learning rate to avoid destructive weights updates
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )
    
    # Callbacks
    os.makedirs(os.path.dirname(model_save_path) or "saved_models", exist_ok=True)
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=model_save_path,
            monitor="val_accuracy",
            save_best_only=True,
            mode="max"
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.2,
            patience=2,
            min_lr=1e-7
        )
    ]
    
    history = model.fit(
        train_dataset,
        validation_data=val_dataset,
        epochs=epochs_finetuning,
        callbacks=callbacks
    )
    
    # Generate Accuracy & Loss Charts
    plot_history(history, evaluation_dir)
    
    # Evaluate model and generate classification matrix
    print("\nEvaluating model performance...")
    y_true = []
    y_pred = []
    
    # Iterate validation dataset to fetch labels and run predictions
    for images, labels in val_dataset:
        preds = model.predict(images, verbose=0)
        y_true.extend(np.argmax(labels.numpy(), axis=1))
        y_pred.extend(np.argmax(preds, axis=1))
        
    # Print metrics
    report = classification_report(y_true, y_pred, target_names=CLASSES, zero_division=0)
    print("\nClassification Report:\n", report)
    
    # Save reports to files
    os.makedirs(evaluation_dir, exist_ok=True)
    with open(os.path.join(evaluation_dir, "classification_report.txt"), "w") as f:
        f.write(report)
        
    # Generate Confusion Matrix
    cm = confusion_matrix(y_true, y_pred)
    plt.figure(figsize=(12, 10))
    sns.heatmap(cm, annot=True, fmt="d", xticklabels=CLASSES, yticklabels=CLASSES, cmap="Blues")
    plt.title("Confusion Matrix")
    plt.ylabel("True Class")
    plt.xlabel("Predicted Class")
    plt.xticks(rotation=90)
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(os.path.join(evaluation_dir, "confusion_matrix.png"))
    plt.close()
    print(f"Saved evaluation metrics to '{evaluation_dir}'")

if __name__ == "__main__":
    main()
