"""
Reverse Image Search Module
Performs reverse image search using SerpAPI and Google Custom Search
"""

import os
import requests
from serpapi import GoogleSearch
print("✓ Import successful!")
import base64
from PIL import Image
import io


def search_with_serpapi(image_path, api_key):
    """
    Perform reverse image search using SerpAPI
    
    Args:
        image_path: Path to the image file
        api_key: SerpAPI key
        
    Returns:
        dict: Search results
    """
    try:
        # Resize image to reduce size
        img = Image.open(image_path)
        max_size = (1024, 1024)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Convert to bytes
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='JPEG', quality=85)
        img_byte_arr.seek(0)
        
        # Encode to base64
        image_data = base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')
        
        print(f"Image size after encoding: {len(image_data)} characters")
        
        # Create search params
        params = {
            "engine": "google_lens",
            "image": image_data,
            "api_key": api_key
        }
        
        print("Sending request to SerpAPI...")
        search = GoogleSearch(params)
        results = search.get_dict()
        
        print(f"SerpAPI response keys: {results.keys()}")
        
        # Check for errors
        if 'error' in results:
            print(f"SerpAPI returned error: {results['error']}")
            return {
                'success': False,
                'error': results['error'],
                'source': 'serpapi'
            }
        
        return {
            'success': True,
            'results': results,
            'source': 'serpapi'
        }
        
    except Exception as e:
        print(f"SerpAPI search error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e),
            'source': 'serpapi'
        }


def search_with_google_custom(image_path, api_key, cse_id):
    """
    Perform reverse image search using Google Custom Search API
    (Alternative method)
    """
    try:
        url = f"https://www.googleapis.com/customsearch/v1"
        
        params = {
            'key': api_key,
            'cx': cse_id,
            'searchType': 'image',
            'num': 10
        }
        
        response = requests.get(url, params=params)
        results = response.json()
        
        return {
            'success': True,
            'results': results,
            'source': 'google_custom'
        }
        
    except Exception as e:
        print(f"Google Custom Search error: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'source': 'google_custom'
        }


def extract_urls_from_results(search_results):
    """
    Extract relevant URLs from search results
    """
    urls = []
    
    try:
        if search_results.get('source') == 'serpapi':
            results = search_results.get('results', {})
            
            # Extract from visual matches
            visual_matches = results.get('visual_matches', [])
            for match in visual_matches[:10]:
                if 'link' in match:
                    urls.append(match['link'])
                elif 'source' in match:
                    urls.append(match['source'])
            
            # Extract from knowledge graph if available
            if 'knowledge_graph' in results:
                kg = results['knowledge_graph']
                if 'website' in kg:
                    urls.insert(0, kg['website'])
                if 'profiles' in kg:
                    for profile in kg['profiles']:
                        if 'link' in profile:
                            urls.append(profile['link'])
        
        # Remove duplicates
        seen = set()
        unique_urls = []
        for url in urls:
            if url not in seen and url:
                seen.add(url)
                unique_urls.append(url)
        
        return unique_urls[:10]
        
    except Exception as e:
        print(f"Error extracting URLs: {str(e)}")
        return []


def get_search_metadata(search_results):
    """
    Extract metadata from search results
    """
    metadata = {
        'title': None,
        'description': None,
        'name': None,
        'type': None,
        'related_searches': []
    }
    
    try:
        if search_results.get('source') == 'serpapi':
            results = search_results.get('results', {})
            
            # Check knowledge graph first
            if 'knowledge_graph' in results:
                kg = results['knowledge_graph']
                metadata['title'] = kg.get('title')
                metadata['description'] = kg.get('description')
                metadata['type'] = kg.get('type')
                metadata['name'] = kg.get('title')
            
            # Get text results
            if 'text_results' in results:
                text_results = results['text_results'][:3]
                metadata['related_searches'] = [
                    {
                        'title': tr.get('title'),
                        'snippet': tr.get('snippet')
                    } for tr in text_results
                ]
        
        return metadata
        
    except Exception as e:
        print(f"Error extracting metadata: {str(e)}")
        return metadata