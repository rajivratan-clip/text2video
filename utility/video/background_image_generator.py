# File: utility/video/background_image_generator.py
import os
import requests

def _orientation_order_from_query(query: str):
    q = (query or "").lower()
    # If query suggests vertical, try vertical first, else prefer horizontal
    vertical_hints = ["vertical", "portrait", "9:16", "story", "tiktok", "reel"]
    horizontal_hints = ["horizontal", "landscape", "16:9", "youtube", "widescreen"]
    if any(h in q for h in vertical_hints):
        return ["vertical", "horizontal"]
    if any(h in q for h in horizontal_hints):
        return ["horizontal", "vertical"]
    return ["horizontal", "vertical"]


def get_deterministic_image(query, format='all', selection_index=0, used_urls=[]):
    """
    Fetches an image from Pixabay based on a specific index in the search results.
    selection_index=0 is the Top 1 result, 1 is Top 2, etc.
    """
    PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY")
    if not PIXABAY_API_KEY:
        raise ValueError("PIXABAY_API_KEY environment variable not set.")
    
    url = "https://pixabay.com/api/"
    
    # Decide orientation order: try 16:9 (horizontal) first unless query hints vertical, else fallback to the other.
    orientations_to_try = (
        [format] if format in ("horizontal", "vertical") else _orientation_order_from_query(query)
    )
    
    try:
        for orientation in orientations_to_try:
            params = {
                'key': PIXABAY_API_KEY,
                'q': query,
                'image_type': 'photo',
                'orientation': orientation,
                'safesearch': 'true',
                'per_page': 50
            }
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            hits = data.get('hits', [])

            if len(hits) > selection_index:
                image_url = hits[selection_index].get('largeImageURL')
                if image_url and image_url not in used_urls:
                    print(f"Found {orientation} image for '{query}' at position {selection_index + 1}")
                    return image_url
                else:
                    if len(hits) > selection_index + 1:
                        fallback_url = hits[selection_index + 1].get('largeImageURL')
                        if fallback_url and fallback_url not in used_urls:
                            print(f"{orientation} image at {selection_index + 1} was used, taking next one.")
                            return fallback_url
            # If not found, fallback to next orientation and retry
        
    except requests.exceptions.RequestException as e:
        print(f"Pixabay API request failed for query '{query}': {e}")
    
    print(f"Could not find a suitable image for '{query}' at position {selection_index + 1}")
    return None


def generate_image_urls(timed_searches, format='all'):
    """
    Orchestrates the image search, cycling through the top 3 results.
    """
    timed_image_urls = []
    used_links = []
    scene_number = 0 # Start our scene counter at 0

    for (t1, t2), search_terms in timed_searches:
        url = None
        
        # Cycle deeper into results for variety when a single query is repeated
        # e.g., scene 0-> index 0, 1->1, ..., wrap every 10 results
        selection_index = scene_number % 10
        
        for query in search_terms:
            url = get_deterministic_image(query, format, selection_index=selection_index, used_urls=used_links)
            if url:
                used_links.append(url)
                break # Found a good image, move to the next scene
        
        timed_image_urls.append(((t1, t2), url))
        scene_number += 1 # Increment for the next scene

    return timed_image_urls