"""
Face-Based Reverse Image Search Engine
Main Flask Application (UPDATED for google-genai SDK)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
from dotenv import load_dotenv
import time
from datetime import datetime

# Import custom modules
from face_detection import detect_faces, extract_face, draw_face_boxes
from reverse_search import (
    search_with_serpapi,
    extract_urls_from_results,
    get_search_metadata
)
from web_scraper import scrape_multiple_urls, extract_person_info
from gemini_analyzer import (
    configure_gemini,
    analyze_person_info,
    extract_key_facts,
    calculate_confidence_score
)

# -------------------------------------------------
# Load environment variables
# -------------------------------------------------

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")

# Initialize Gemini client once
if GEMINI_API_KEY:
    configure_gemini(GEMINI_API_KEY)


# -------------------------------------------------
# Flask App Setup
# -------------------------------------------------

app = Flask(__name__)

CORS(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:8000", "http://127.0.0.1:8000"],
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"]
    }
})

UPLOAD_FOLDER = "../uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# -------------------------------------------------
# Helpers
# -------------------------------------------------

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# -------------------------------------------------
# Health Check
# -------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "gemini": bool(GEMINI_API_KEY),
            "serpapi": bool(SERPAPI_KEY)
        }
    })


# -------------------------------------------------
# MAIN SEARCH ENDPOINT
# -------------------------------------------------

@app.route("/api/search", methods=["POST"])
def search_person():

    start_time = time.time()

    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type"}), 400

    try:
        # -----------------------------------------
        # Save image
        # -----------------------------------------

        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_filename = f"{timestamp}_{filename}"

        filepath = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)
        file.save(filepath)

        # -----------------------------------------
        # Step 1: Face detection
        # -----------------------------------------

        print("Step 1: Detecting faces...")

        face_locations, face_count, detection_success = detect_faces(filepath)

        if not detection_success or face_count == 0:
            return jsonify({
                "error": "No face detected",
                "face_count": 0
            }), 400

        face_bytes, face_base64, extract_success = extract_face(filepath)

        if not extract_success:
            return jsonify({"error": "Failed to extract face"}), 500

        image_with_boxes = draw_face_boxes(filepath, face_locations)

        # -----------------------------------------
        # Step 2: Reverse Image Search (SerpAPI)
        # -----------------------------------------

        print("Step 2: Performing reverse image search...")

        if not SERPAPI_KEY:
            return jsonify({"error": "SerpAPI key not configured"}), 500

        search_results = search_with_serpapi(filepath, SERPAPI_KEY)

        if not search_results.get("success"):
            return jsonify({
                "error": "Reverse image search failed",
                "details": search_results.get("error")
            }), 500

        urls = extract_urls_from_results(search_results)
        metadata = get_search_metadata(search_results)

        print(f"Found {len(urls)} URLs to scrape")

        # -----------------------------------------
        # Step 3: Scraping
        # -----------------------------------------

        print("Step 3: Scraping web pages...")

        scraped_data = scrape_multiple_urls(urls, max_urls=5)
        person_info = extract_person_info(scraped_data)

        # -----------------------------------------
        # Step 4: Gemini Analysis
        # -----------------------------------------

        print("Step 4: Analyzing with Gemini AI...")

        if GEMINI_API_KEY:
            analysis_result = analyze_person_info(metadata, scraped_data, True)
            key_facts = extract_key_facts(scraped_data)
        else:
            analysis_result = {
                "success": False,
                "analysis": "Gemini API key not configured"
            }
            key_facts = []

        confidence = calculate_confidence_score(metadata, scraped_data)

        processing_time = round(time.time() - start_time, 2)

        # -----------------------------------------
        # Response
        # -----------------------------------------

        return jsonify({
            "success": True,
            "processing_time": processing_time,
            "face_detection": {
                "faces_found": face_count,
                "face_image": f"data:image/png;base64,{face_base64}",
                "image_with_boxes": f"data:image/png;base64,{image_with_boxes}" if image_with_boxes else None
            },
            "search_metadata": metadata,
            "analysis": analysis_result.get("analysis", ""),
            "key_facts": key_facts,
            "confidence": confidence,
            "urls_found": len(urls)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": "Internal server error",
            "details": str(e)
        }), 500


# -------------------------------------------------
# API TEST ENDPOINT (UPDATED FOR NEW SDK)
# -------------------------------------------------

@app.route("/api/test-apis", methods=["GET"])
def test_apis():

    results = {
        "gemini": False,
        "serpapi": False
    }

    # -------- Gemini Test --------
    if GEMINI_API_KEY:
        try:
            from google import genai

            client = genai.Client(api_key=GEMINI_API_KEY)

            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents="Say working"
            )

            results["gemini"] = "working" in response.text.lower()

        except Exception as e:
            results["gemini_error"] = str(e)

    # -------- SerpAPI Test --------
    if SERPAPI_KEY:
        try:
            from serpapi import GoogleSearch

            params = {
                "engine": "google",
                "q": "test",
                "api_key": SERPAPI_KEY
            }

            search = GoogleSearch(params)
            search_results = search.get_dict()

            results["serpapi"] = "error" not in search_results

        except Exception as e:
            results["serpapi_error"] = str(e)

    return jsonify(results)


# -------------------------------------------------
# Error Handling
# -------------------------------------------------

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({"error": "File too large. Max 10MB"}), 413


# -------------------------------------------------
# Run App
# -------------------------------------------------

if __name__ == "__main__":

    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"

    print("\n" + "="*60)
    print("Face-Based Reverse Image Search Engine")
    print("="*60)
    print(f"Server: http://localhost:{port}")
    print(f"Gemini: {'✓' if GEMINI_API_KEY else '✗'}")
    print(f"SerpAPI: {'✓' if SERPAPI_KEY else '✗'}")
    print("="*60 + "\n")

    app.run(host="0.0.0.0", port=port, debug=debug)
