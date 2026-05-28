import os
import tensorflow as tf
from backend.app.ml.model_manager import CLASSES

def generate_mock_model(model_path: str = "saved_models/plant_disease_model.h5"):
    """
    Creates and saves a dummy CNN model to act as a placeholder.
    Includes convolutional layers so that the Grad-CAM activation generator works properly.
    """
    num_classes = len(CLASSES)
    print(f"Creating a mock CNN model with {num_classes} outputs at '{model_path}'...")
    
    # Base inputs
    inputs = tf.keras.Input(shape=(224, 224, 3), name="input_image")
    
    # Conv blocks
    x = tf.keras.layers.Conv2D(8, (3, 3), padding="same", activation="relu", name="conv2d_block1")(inputs)
    x = tf.keras.layers.MaxPooling2D((2, 2))(x)
    
    x = tf.keras.layers.Conv2D(16, (3, 3), padding="same", activation="relu", name="conv2d_block2")(x)
    x = tf.keras.layers.MaxPooling2D((2, 2))(x)
    
    # Final convolutional layer for Grad-CAM activations
    x = tf.keras.layers.Conv2D(32, (3, 3), padding="same", activation="relu", name="conv2d_last")(x)
    
    # Pool and Classifier head
    x = tf.keras.layers.GlobalAveragePooling2D(name="global_pooling")(x)
    x = tf.keras.layers.Dense(64, activation="relu", name="dense_features")(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="output_probabilities")(x)
    
    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="Mock_Plant_Classifier")
    
    # Compile
    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )
    
    # Ensure directory exists and save
    os.makedirs(os.path.dirname(model_path) or "saved_models", exist_ok=True)
    model.save(model_path)
    print("Mock model generated and saved successfully!")

if __name__ == "__main__":
    generate_mock_model()
