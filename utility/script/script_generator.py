# File: utility/script/script_generator.py
import os
import json
from openai import OpenAI

def get_client():
    # Reads API keys from environment variables
    if os.environ.get("DEEPSEEK_API_KEY"):
        print("Using DeepSeek API for script generation.")
        return OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com/v1"), "deepseek-chat"
    elif os.environ.get("OPENAI_API_KEY"):
        print("Using OpenAI API for script generation.")
        return OpenAI(api_key=os.environ["OPENAI_API_KEY"]), "gpt-4o"
    elif os.environ.get("GROQ_API_KEY"):
        print("Using Groq API for script generation.")
        from groq import Groq
        return Groq(api_key=os.environ["GROQ_API_KEY"]), "llama3-70b-8192"
    else:
        raise ValueError("No API key found. Please set DEEPSEEK_API_KEY, OPENAI_API_KEY, or GROQ_API_KEY.")

def generate_script(topic):
    client, model = get_client()
    prompt = (
        f"""
        MASTER ROLE:
        You are an expert short-form scriptwriter. First analyze the topic, then choose the correct persona:
        - Marketer: persuasive, benefits-led, catchy hooks, strong calls-to-action.
        - Documentarian: neutral, factual, explanatory, avoids hype.

        DECISION RULE:
        - If the topic is a product/brand or purchase intent, use Marketer.
        - If the topic is history, science, or educational, use Documentarian.

        HARD CONSTRAINTS:
        - Do NOT invent hyper-specific model numbers or SKUs (e.g., "AX2700").
        - Prefer category-level descriptors (e.g., "stainless steel case", "chronograph design").
        - Length under 50 seconds (~140 words). Be concise and engaging.

        OUTPUT:
        Return ONLY valid JSON as: {{"script": "...final script..."}}

        TOPIC: "{topic}"
        """
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Write the best possible script now."}
        ],
        response_format={"type": "json_object"}
    )
    content = response.choices[0].message.content
    try:
        return json.loads(content)["script"]
    except (json.JSONDecodeError, KeyError):
        return "Failed to generate a valid script."