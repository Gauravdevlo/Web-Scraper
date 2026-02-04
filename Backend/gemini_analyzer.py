"""
Gemini API Integration Module (NEW SDK VERSION)
Uses google-genai client instead of deprecated google.generativeai
"""

import os
from google import genai

# -------------------------------------------------
# Internal helper
# -------------------------------------------------

_client = None


def configure_gemini(api_key: str):
    """
    Initialize global Gemini client once (industry best practice)

    Args:
        api_key: Gemini API key
    """
    global _client
    _client = genai.Client(api_key=api_key)


def _get_client():
    """Lazy client creation if not configured manually"""
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return _client


# -------------------------------------------------
# MAIN ANALYSIS
# -------------------------------------------------

def analyze_person_info(search_metadata, scraped_data, face_detected=True):
    """
    Use Gemini to analyze and summarize person information
    """

    try:
        client = _get_client()

        context_parts = []

        # ---------- Metadata ----------
        if search_metadata.get('name'):
            context_parts.append(f"Name from search: {search_metadata['name']}")

        if search_metadata.get('title'):
            context_parts.append(f"Title from search: {search_metadata['title']}")

        if search_metadata.get('description'):
            context_parts.append(f"Description: {search_metadata['description']}")

        # ---------- Scraped content ----------
        for i, data in enumerate(scraped_data[:5]):
            if data.get('success'):
                source_info = (
                    f"\n--- Source {i+1}: {data.get('domain','Unknown')} ---\n"
                    f"Title: {data.get('title','N/A')}\n"
                    f"Content: {data.get('text','')[:800]}"
                )
                context_parts.append(source_info)

        context = "\n".join(context_parts)

        prompt = f"""
Based on the following information found on the web, provide a comprehensive analysis.

{context}

Provide:
1. Identity
2. Background
3. Public profile
4. Recent activity
5. Online presence
6. Reliability assessment

Be objective and concise.
"""

        response = client.models.generate_content(
            model="gemini-2.0-flash",   # ✅ current stable model
            contents=prompt
        )

        return {
            "success": True,
            "analysis": response.text,
            "raw_context": context[:2000],
            "sources_analyzed": len([d for d in scraped_data if d.get('success')])
        }

    except Exception as e:
        print("Gemini analysis error:", e)
        return {
            "success": False,
            "error": str(e),
            "analysis": "Unable to generate analysis."
        }


# -------------------------------------------------
# SUMMARY
# -------------------------------------------------

def generate_summary(text, max_words=150):
    """
    Generate concise summary using Gemini
    """

    try:
        client = _get_client()

        prompt = f"Summarize in {max_words} words:\n\n{text}"

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        return response.text.strip()

    except Exception:
        return text[:500] + "..."


# -------------------------------------------------
# KEY FACT EXTRACTION
# -------------------------------------------------

def extract_key_facts(scraped_data):
    """
    Extract bullet-point facts using Gemini
    """

    try:
        client = _get_client()

        combined_text = "\n\n".join(
            data.get("text", "")[:1000]
            for data in scraped_data
            if data.get("success")
        )[:5000]

        prompt = f"Extract 5-7 key facts as bullet points:\n\n{combined_text}"

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        facts = [
            line.strip("- ").strip()
            for line in response.text.split("\n")
            if line.strip()
        ]

        return facts[:7]

    except Exception:
        return []


# -------------------------------------------------
# CONFIDENCE SCORE (unchanged logic)
# -------------------------------------------------

def calculate_confidence_score(search_metadata, scraped_data):

    score = 0
    factors = []

    if search_metadata.get('name'):
        score += 30
        factors.append("Name identified")

    if search_metadata.get('type'):
        score += 20
        factors.append("Knowledge graph entry found")

    successful_sources = len([d for d in scraped_data if d.get('success')])

    if successful_sources >= 3:
        score += 20
    elif successful_sources >= 1:
        score += 10

    titles = [d.get('title','') for d in scraped_data if d.get('success')]

    if len(set(titles)) < len(titles):
        score += 15

    level = "High" if score >= 70 else "Medium" if score >= 40 else "Low"

    return {
        "score": min(score, 100),
        "level": level,
        "factors": factors
    }
