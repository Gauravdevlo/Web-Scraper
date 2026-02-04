"""
Web Scraper Module
Extracts information from web pages
"""

import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urlparse


def scrape_url(url, timeout=5):
    """
    Scrape content from a single URL
    
    Args:
        url: URL to scrape
        timeout: Request timeout in seconds
        
    Returns:
        dict: Scraped content
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get title
        title = soup.title.string if soup.title else ''
        
        # Get meta description
        meta_desc = ''
        meta_tag = soup.find('meta', attrs={'name': 'description'})
        if meta_tag:
            meta_desc = meta_tag.get('content', '')
        
        # Get main content
        # Try to find main content areas
        main_content = soup.find('main') or soup.find('article') or soup.find('div', class_='content')
        
        if main_content:
            paragraphs = main_content.find_all('p')
        else:
            paragraphs = soup.find_all('p')
        
        # Extract text from paragraphs
        text_content = ' '.join([p.get_text().strip() for p in paragraphs[:15]])
        
        # Get headings
        headings = []
        for h in soup.find_all(['h1', 'h2', 'h3'])[:10]:
            headings.append(h.get_text().strip())
        
        return {
            'url': url,
            'title': title.strip(),
            'description': meta_desc.strip(),
            'text': text_content[:3000],  # Limit text length
            'headings': headings,
            'domain': urlparse(url).netloc,
            'success': True
        }
        
    except requests.Timeout:
        return {'url': url, 'error': 'Timeout', 'success': False}
    except requests.RequestException as e:
        return {'url': url, 'error': str(e), 'success': False}
    except Exception as e:
        return {'url': url, 'error': str(e), 'success': False}


def scrape_multiple_urls(urls, max_urls=5, delay=0.5):
    """
    Scrape multiple URLs with rate limiting
    
    Args:
        urls: List of URLs to scrape
        max_urls: Maximum number of URLs to scrape
        delay: Delay between requests in seconds
        
    Returns:
        list: List of scraped content dictionaries
    """
    scraped_data = []
    
    for i, url in enumerate(urls[:max_urls]):
        print(f"Scraping {i+1}/{min(len(urls), max_urls)}: {url}")
        
        result = scrape_url(url)
        scraped_data.append(result)
        
        # Add delay between requests
        if i < len(urls) - 1:
            time.sleep(delay)
    
    return scraped_data


def extract_person_info(scraped_data):
    """
    Extract potential person information from scraped data
    
    Args:
        scraped_data: List of scraped content
        
    Returns:
        dict: Consolidated person information
    """
    consolidated = {
        'titles': [],
        'descriptions': [],
        'text_snippets': [],
        'sources': []
    }
    
    for data in scraped_data:
        if not data.get('success'):
            continue
        
        if data.get('title'):
            consolidated['titles'].append(data['title'])
        
        if data.get('description'):
            consolidated['descriptions'].append(data['description'])
        
        if data.get('text'):
            # Take first 500 chars of text
            snippet = data['text'][:500]
            if snippet:
                consolidated['text_snippets'].append(snippet)
        
        consolidated['sources'].append({
            'url': data['url'],
            'domain': data.get('domain', ''),
            'title': data.get('title', '')
        })
    
    return consolidated


def filter_relevant_content(text, keywords=None):
    """
    Filter content to keep only relevant information
    
    Args:
        text: Text to filter
        keywords: List of keywords to look for
        
    Returns:
        str: Filtered text
    """
    if not keywords:
        return text
    
    sentences = text.split('.')
    relevant = []
    
    for sentence in sentences:
        sentence_lower = sentence.lower()
        if any(keyword.lower() in sentence_lower for keyword in keywords):
            relevant.append(sentence.strip())
    
    return '. '.join(relevant) if relevant else text