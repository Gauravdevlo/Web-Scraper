"""
Face Detection Module
Detects and extracts faces from uploaded images
"""

import cv2
import face_recognition
import numpy as np
from PIL import Image
import io
import base64


def detect_faces(image_path):
    """
    Detect all faces in an image
    
    Args:
        image_path: Path to the image file
        
    Returns:
        tuple: (face_locations, face_count, success)
    """
    try:
        # Load image using face_recognition library
        image = face_recognition.load_image_file(image_path)
        
        # Find all face locations
        face_locations = face_recognition.face_locations(image, model="hog")
        
        return face_locations, len(face_locations), True
    except Exception as e:
        print(f"Error detecting faces: {str(e)}")
        return [], 0, False


def extract_face(image_path, face_location=None):
    """
    Extract a face from the image
    
    Args:
        image_path: Path to the image file
        face_location: Specific face location (top, right, bottom, left) or None for first face
        
    Returns:
        tuple: (face_image_bytes, face_base64, success)
    """
    try:
        # Load original image
        image = face_recognition.load_image_file(image_path)
        
        # If no specific face location, detect first face
        if face_location is None:
            face_locations = face_recognition.face_locations(image)
            if len(face_locations) == 0:
                return None, None, False
            face_location = face_locations[0]
        
        # Extract face region with some padding
        top, right, bottom, left = face_location
        
        # Add padding (20% of face size)
        height = bottom - top
        width = right - left
        padding_h = int(height * 0.2)
        padding_w = int(width * 0.2)
        
        # Ensure we don't go out of bounds
        top = max(0, top - padding_h)
        bottom = min(image.shape[0], bottom + padding_h)
        left = max(0, left - padding_w)
        right = min(image.shape[1], right + padding_w)
        
        # Extract face
        face_image = image[top:bottom, left:right]
        
        # Convert to PIL Image
        face_pil = Image.fromarray(face_image)
        
        # Convert to bytes
        img_byte_arr = io.BytesIO()
        face_pil.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)
        face_bytes = img_byte_arr.getvalue()
        
        # Convert to base64 for frontend display
        face_base64 = base64.b64encode(face_bytes).decode('utf-8')
        
        return face_bytes, face_base64, True
        
    except Exception as e:
        print(f"Error extracting face: {str(e)}")
        return None, None, False


def get_face_encoding(image_path):
    """
    Get face encoding for similarity comparison
    
    Args:
        image_path: Path to the image file
        
    Returns:
        numpy array: Face encoding or None
    """
    try:
        image = face_recognition.load_image_file(image_path)
        encodings = face_recognition.face_encodings(image)
        
        if len(encodings) > 0:
            return encodings[0]
        return None
    except Exception as e:
        print(f"Error getting face encoding: {str(e)}")
        return None


def draw_face_boxes(image_path, face_locations):
    """
    Draw bounding boxes around detected faces
    
    Args:
        image_path: Path to the image file
        face_locations: List of face locations
        
    Returns:
        base64 string: Image with face boxes drawn
    """
    try:
        # Read image with OpenCV
        image = cv2.imread(image_path)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Draw rectangles around faces
        for (top, right, bottom, left) in face_locations:
            cv2.rectangle(image_rgb, (left, top), (right, bottom), (0, 255, 0), 2)
        
        # Convert to PIL Image
        pil_image = Image.fromarray(image_rgb)
        
        # Convert to base64
        img_byte_arr = io.BytesIO()
        pil_image.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)
        
        return base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')
        
    except Exception as e:
        print(f"Error drawing face boxes: {str(e)}")
        return None