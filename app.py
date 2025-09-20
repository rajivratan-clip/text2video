import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from utility.script.script_generator import generate_script
from utility.video.video_search_query_generator import getVideoSearchQueriesFromScript
# CHANGE THIS IMPORT:
from utility.video.background_image_generator import generate_image_urls
from utility.render.render_engine import get_output_media

def main():
    # ... (The first part of the main function is identical) ...
    parser = argparse.ArgumentParser(description="Generate a silent video from a topic.")
    parser.add_argument("topic", type=str, help="The topic for the video")
    parser.add_argument("--duration", type=int, default=50, help="Target duration of the video in seconds")
    parser.add_argument("--resolution", type=str, default="720p", 
                       choices=["480p", "720p", "1080p"], 
                       help="Video resolution (default: 720p)")
    args = parser.parse_args()

    video_topic = args.topic
    target_duration = args.duration
    resolution = args.resolution

    print("🧠 Step 1: Generating script...")
    script = generate_script(video_topic)
    print(f"📜 Generated Script: {script}")

    print("\n🔍 Step 2: Generating search queries...")
    search_query_sets = getVideoSearchQueriesFromScript(script, video_topic)
    print(f"✅ Found {len(search_query_sets)} sets of search terms.")

    # If only one branded query is returned, duplicate it across multiple scenes
    if len(search_query_sets) == 1 and len(search_query_sets[0]) >= 1:
        single_scene = search_query_sets[0]
        # Choose how many images: ~4 seconds per image
        images_count = max(6, int(target_duration / 4))
        search_query_sets = [single_scene for _ in range(images_count)]
        print(f"ℹ️ Single branded query detected; duplicating into {len(search_query_sets)} scenes for variety.")

    print("\n⏱️ Step 3: Calculating timings...")
    num_scenes = len(search_query_sets)
    duration_per_scene = target_duration / num_scenes
    timed_searches = []
    current_time = 0
    for query_set in search_query_sets:
        start_time = current_time
        end_time = current_time + duration_per_scene
        timed_searches.append(((start_time, end_time), query_set))
        current_time = end_time
    print(f"✅ Calculated timings for {num_scenes} scenes.")

    # Step 4 is now for images
    print("\n🖼️ Step 4: Searching for background images on Pixabay...")
    # CHANGE THIS FUNCTION CALL:
    background_media_data = generate_image_urls(timed_searches)
    if not any(url for _, url in background_media_data):
        print("❌ Could not find any suitable background images. Aborting.")
        return
    print("✅ Image search complete.")

    print("\n✨ Step 5: Rendering the final video...")
    final_video_path = get_output_media(background_media_data, resolution)

    if final_video_path and os.path.exists(final_video_path):
        print(f"\n🎉 Video generation complete! Output file: {final_video_path}")
    else:
        print("❌ Video rendering failed. Please check the logs above for errors.")

if __name__ == "__main__":
    main()
