# File: utility/video/video_search_query_generator.py
import os
import json
from openai import OpenAI

def get_client():
    if os.environ.get("DEEPSEEK_API_KEY"):
        print("Using DeepSeek API for search queries.")
        return OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com/v1"), "deepseek-chat"
    elif os.environ.get("OPENAI_API_KEY"):
        print("Using OpenAI API for search queries.")
        return OpenAI(api_key=os.environ["OPENAI_API_KEY"]), "gpt-4o"
    elif os.environ.get("GROQ_API_KEY"):
        print("Using Groq API for search queries.")
        from groq import Groq
        return Groq(api_key=os.environ["GROQ_API_KEY"]), "llama3-70b-8192"
    else:
        raise ValueError("No API key found for LLM.")

# File: utility/video/video_search_query_generator.py

# ... (keep the get_client function as is) ...

def getVideoSearchQueriesFromScript(script, topic): # We will now pass the original topic in
    client, model = get_client()
    
    # IMPROVED PROMPT
    prompt = f"""
    # Instructions
    You are an AI assistant that generates specific search queries for a stock photo service based on a video script.

    # Original Topic
    The user's original topic is: "{topic}"

    # Video Script
    "{script}"

    # Task
    Break the script down into distinct visual scenes. For generic topics, provide three visually concrete keywords per scene. For branded/product topics, provide only ONE concise, high-recall query total.

    # CRITICAL RULES
    1) If the Original Topic is a specific brand or product (like "Armani Exchange Watches"), generate ONE simple but highly effective query ONLY, and it MUST include that exact brand/product name. Keep it short and generic (e.g., "Armani Exchange watch").
    2) Do NOT invent hyper-specific model numbers, SKUs, or years that are unlikely to be findable in stock images. Prefer category-level descriptors.

    # Output Format
    The output MUST be a valid JSON object with a single key "queries" which is an array of arrays.
    - For branded topics: return ONE inner array containing ONE concise query. Example: {{"queries": [["Armani Exchange watch"]]}}
    - For generic topics: return multiple scenes, each with 3 keywords. Example: {{"queries": [["beautiful sunset", "ocean waves", "beach landscape"]]}}

    Your response should be ONLY the JSON object.
    """
    
    try:
        response = client.chat.completions.create(
            model=model,
            temperature=0.4, # Lower temperature for more predictable, on-topic results
            messages=[
                {"role": "system", "content": prompt}
                # No user role needed as the full context is in the system prompt
            ],
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        data = json.loads(content)

        queries = data.get("queries", [])

        # Enforce brand-in-query rule with a post-check. If topic looks branded, inject the brand if missing, and condense to a single simple query.
        topic_lower = topic.lower()
        brand_tokens = []
        # Heuristic: brand is first 1-3 words before category keywords like watch, phone, shoe, etc.
        # Keep simple to avoid overfitting.
        tokens = topic_lower.split()
        if len(tokens) >= 1:
            brand_tokens = tokens[:2] if len(tokens) >= 2 else tokens[:1]
        brand = " ".join(brand_tokens).strip()

        def looks_branded(text: str) -> bool:
            return any(k in text for k in ["watch", "watches", "phone", "laptop", "camera", "shoes", "sneakers", "bag", "perfume", "fragrance", "headphones"]) or len(tokens) >= 2

        if brand and looks_branded(topic_lower):
            # Flatten queries and inject brand
            flat = []
            for scene in queries:
                for q in scene:
                    ql = q.lower()
                    flat.append(q if brand in ql else f"{brand} {q}".strip())
            # Choose the shortest candidate containing category hint if available
            category_hints = ["watch", "watches", "phone", "laptop", "camera", "shoes", "sneakers", "bag", "perfume", "fragrance", "headphones"]
            with_hint = [q for q in flat if any(h in q.lower() for h in category_hints)] or flat
            best = min(with_hint, key=lambda s: len(s)) if with_hint else f"{brand}"
            queries = [[best]]

        return queries
    except Exception as e:
        print(f"An error occurred while generating search queries: {e}")
        return None