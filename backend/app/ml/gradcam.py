import cv2
import numpy as np
import tensorflow as tf

class GradCAM:
    def __init__(self, model: tf.keras.Model):
        self.model = model

    def find_last_conv_layer(self) -> str:
        """
        Dynamically searches the model layers in reverse to find the name of
        the last 4D convolutional layer.
        """
        for layer in reversed(self.model.layers):
            # Check if it has a 4D output shape (batch, height, width, channels)
            # and is a convolutional layer
            if hasattr(layer, "output") and len(layer.output.shape) == 4:
                # Typically Conv2D or DepthwiseConv2D or similar names
                if any(x in layer.__class__.__name__.lower() for x in ["conv2d", "depthwise", "convolution"]):
                    return layer.name
        
        # Fallback to any layer with 4D output if not matched explicitly
        for layer in reversed(self.model.layers):
            if hasattr(layer, "output") and len(layer.output.shape) == 4:
                return layer.name
                
        raise ValueError("Could not locate any 4D convolutional layer in the loaded model.")

    def generate_heatmap(self, img_array: np.ndarray, class_idx: int, last_conv_layer_name: str = None) -> np.ndarray:
        """
        Generates a 2D activation heatmap indicating important regions for prediction.
        Matches layers inside nested models (like Functional MobileNetV2 base) if present.
        """
        # Find if there is a nested/functional model layer (e.g. transfer learning base)
        nested_model = None
        for layer in self.model.layers:
            if isinstance(layer, tf.keras.Model) or layer.__class__.__name__ in ["Functional", "Model"]:
                nested_model = layer
                break

        if nested_model is not None:
            last_conv_layer = None
            if last_conv_layer_name:
                try:
                    last_conv_layer = nested_model.get_layer(last_conv_layer_name)
                except ValueError:
                    pass
            
            if last_conv_layer is None:
                for layer in reversed(nested_model.layers):
                    if hasattr(layer, "output") and len(layer.output.shape) == 4:
                        if any(x in layer.__class__.__name__.lower() for x in ["conv2d", "depthwise", "convolution", "relu"]):
                            last_conv_layer = layer
                            break
            
            if last_conv_layer is None:
                for layer in reversed(nested_model.layers):
                    if hasattr(layer, "output") and len(layer.output.shape) == 4:
                        last_conv_layer = layer
                        break
            
            if last_conv_layer is not None:
                nested_sub_model = tf.keras.models.Model(
                    inputs=nested_model.inputs,
                    outputs=[last_conv_layer.output, nested_model.output]
                )
                
                with tf.GradientTape() as tape:
                    x = img_array
                    conv_outputs = None
                    for layer in self.model.layers:
                        if isinstance(layer, tf.keras.layers.InputLayer):
                            continue
                        if layer == nested_model:
                            conv_outputs, x = nested_sub_model(x)
                        else:
                            x = layer(x)
                    predictions = x
                    loss = predictions[:, class_idx]
                
                grads = tape.gradient(loss, conv_outputs)
            else:
                # Fallback if no 4D conv layer found inside the nested model
                nested_model = None

        if nested_model is None:
            if last_conv_layer_name is None:
                last_conv_layer_name = self.find_last_conv_layer()

            # Create a sub-model that outputs both the last conv activations and predictions
            last_conv_layer = self.model.get_layer(last_conv_layer_name)
            grad_model = tf.keras.models.Model(
                inputs=self.model.inputs,
                outputs=[last_conv_layer.output, self.model.output]
            )

            # Record gradients of the predicted class score w.r.t. the last conv activations
            with tf.GradientTape() as tape:
                conv_outputs, predictions = grad_model(img_array)
                loss = predictions[:, class_idx]

            # Gradients of class score w.r.t conv activations
            grads = tape.gradient(loss, conv_outputs)

        # Global average pool of gradients (importance weight of each channel)
        # spatial dims are index 1 and 2
        pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

        # Multiply each channel in the feature map by its importance weight
        conv_outputs = conv_outputs[0]
        pooled_grads = pooled_grads.numpy()
        
        heatmap = np.zeros(conv_outputs.shape[0:2], dtype=np.float32)
        for i, w in enumerate(pooled_grads):
            heatmap += w * conv_outputs[:, :, i]

        # Apply ReLU to retain only features that positively influence the target class
        heatmap = np.maximum(heatmap, 0)
        
        # Normalize heatmap to [0, 1] range
        max_val = np.max(heatmap)
        if max_val == 0:
            max_val = 1e-8
        heatmap = heatmap / max_val
        
        return heatmap

    def overlay_heatmap(self, image_bytes: bytes, heatmap: np.ndarray, alpha: float = 0.45) -> bytes:
        """
        Overlays the 2D heatmap on top of the original image using OpenCV's Jet Colormap.
        """
        # Decode original image
        nparr = np.frombuffer(image_bytes, np.uint8)
        orig_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if orig_img is None:
            raise ValueError("Error decoding the raw image bytes for Grad-CAM overlay.")
            
        h, w, _ = orig_img.shape

        # Resize heatmap to match the original image size
        heatmap_resized = cv2.resize(heatmap, (w, h))

        # Scale to 0-255 range and convert to uint8
        heatmap_255 = np.uint8(255 * heatmap_resized)

        # Apply Jet Colormap (blue = cold, red = hot activations)
        heatmap_color = cv2.applyColorMap(heatmap_255, cv2.COLORMAP_JET)

        # Overlay heatmap on original image: output = (heatmap * alpha) + (original * (1 - alpha))
        overlayed = cv2.addWeighted(heatmap_color, alpha, orig_img, 1 - alpha, 0)

        # Encode back to jpeg bytes
        _, buffer = cv2.imencode(".jpg", overlayed)
        return buffer.tobytes()
