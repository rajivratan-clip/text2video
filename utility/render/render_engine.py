# File: utility/render/render_engine.py
import os
import requests
import tempfile
import gc
from moviepy.editor import ImageClip, CompositeVideoClip

def download_file(url, filename):
    try:
        response = requests.get(url, stream=True, timeout=20)
        response.raise_for_status()
        with open(filename, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return True
    except requests.exceptions.RequestException as e:
        print(f"Failed to download {url}: {e}")
        return False

def get_output_media(background_image_data, resolution="720p"):
    """
    Generate video from background images with configurable resolution.
    
    Args:
        background_image_data: List of tuples containing (start_time, end_time, image_url)
        resolution: Video resolution - "720p", "480p", "1080p", or "custom"
    """
    OUTPUT_FILE_NAME = "rendered_video.mp4"
    visual_clips = []
    temp_files = []

    # Define resolution settings
    resolution_settings = {
        "480p": (854, 480),
        "720p": (1280, 720), 
        "1080p": (1920, 1080),
        "custom": (1280, 720)  # Default fallback
    }
    
    canvas_width, canvas_height = resolution_settings.get(resolution, resolution_settings["720p"])
    print(f"🎬 Rendering video at {canvas_width}x{canvas_height} ({resolution})")

    for (t1, t2), image_url in background_image_data:
        if not image_url:
            print(f"Skipping segment {t1:.2f}-{t2:.2f}s as no image URL was found.")
            continue
            
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_f:
            image_filename = temp_f.name
        
        temp_files.append(image_filename)
        print(f"Downloading image for segment {t1:.2f}-{t2:.2f}s...")
        
        if download_file(image_url, image_filename):
            try:
                # Create an ImageClip from the downloaded file
                duration = t2 - t1
                clip = ImageClip(image_filename, duration=duration)
                
                # Add Ken Burns effect for the specified canvas
                # Scale to cover the canvas (fit width), then apply a subtle zoom-in.
                zoom_factor = 1.15

                # First, scale clip to ensure width covers canvas; this avoids pillarboxing.
                clip = clip.resize(width=canvas_width * zoom_factor)

                def resize_func(t):
                    # Progressively reduce scale from zoom_factor to 1 over duration to create zoom-in effect
                    return (zoom_factor - (zoom_factor - 1) * (t / duration))

                clip = clip.resize(resize_func).set_position(("center", "center"))
                
                # Set start time and add fade transitions
                final_clip = clip.set_start(t1).fadein(0.5).fadeout(0.5)
                visual_clips.append(final_clip)
                
            except Exception as e:
                print(f"MoviePy failed to process {image_filename}: {e}")

    if not visual_clips:
        print("No image clips were processed. Aborting render.")
        return None

    # Composite all the ImageClips together onto the specified canvas
    final_video = CompositeVideoClip(visual_clips, size=(canvas_width, canvas_height))
    total_duration = max(clip.end for clip in visual_clips) if visual_clips else 0
    final_video.duration = total_duration

    print("Rendering final video from images...")
    try:
        # Force garbage collection before rendering
        gc.collect()
        
        # Use more memory-efficient settings
        final_video.write_videofile(
            OUTPUT_FILE_NAME, 
            codec='libx264',
            fps=24, 
            preset='fast',  # Changed from 'medium' to 'fast' for better memory usage
            threads=min(os.cpu_count() or 2, 4),  # Limit threads to prevent memory issues
            bitrate="1000k",  # Add bitrate control for memory efficiency
            verbose=False,  # Reduce output verbosity
            logger=None  # Disable logging to save memory
        )
    except MemoryError as e:
        print(f"❌ Memory error during rendering: {e}")
        print("🔄 Retrying with lower resolution...")
        
        # Clean up current video
        final_video.close()
        del final_video
        gc.collect()
        
        # Retry with 480p resolution
        return get_output_media(background_image_data, resolution="480p")
        
    except Exception as e:
        print(f"❌ Error during video rendering: {e}")
        return None
    finally:
        # Clean up resources
        try:
            for clip in visual_clips: 
                clip.close()
            for f in temp_files:
                if os.path.exists(f): 
                    os.remove(f)
        except:
            pass  # Ignore cleanup errors
        
        # Force garbage collection
        gc.collect()

    return OUTPUT_FILE_NAME