import io

# import cairosvg
import imageio
from PIL import Image
# from django.core.files.base import ContentFile
# from moviepy.editor import VideoFileClip



def compress_image(image_file, max_size=(800, 800)):
    # Infer content type from the file extension if necessary
    image_format = None

    if image_file.name.lower().endswith('.jpeg') or image_file.name.lower().endswith('.jpg'):
        image_format = 'JPEG'
    elif image_file.name.lower().endswith('.png'):
        image_format = 'PNG'
    elif image_file.name.lower().endswith('.gif'):
        image_format = 'GIF'
    elif image_file.name.lower().endswith('.webp'):
        image_format = 'WEBP'
    # else:
    #     return image_file  # Unsupported format, return original file

    image = Image.open(image_file)
    image.thumbnail(max_size, Image.Resampling.LANCZOS)  # Resize while maintaining aspect ratio
    buffer = io.BytesIO()

    # Handle JPEG and PNG
    if image_format == 'JPEG':
        image.save(buffer, format='JPEG', quality=95, optimize=True)  # Compress JPEG
    elif image_format == 'PNG':
        image.save(buffer, format='PNG', optimize=True)  # Compress PNG
    # Handle GIF
    elif image_format == 'GIF':
        gif = imageio.mimread(image_file)
        imageio.mimsave(buffer, gif, format='GIF', duration=0.1)  # Compress GIF
    elif image_format == 'WEBP':
        image.save(buffer, format='WEBP', quality=95)  # Compress WebP with quality setting 80–90 (High Quality) and 100 (Lossless Compression)

    compressed_image = buffer.getvalue()
    return compressed_image , f"image/{image_format.lower()}"



# def compress_image_size(image_file, max_size=(800, 800), output_format='WEBP'):
#     # Ensure we only process images of supported formats
#     image = Image.open(image_file)
#     image.thumbnail(max_size, Image.Resampling.LANCZOS)  # Resize while maintaining aspect ratio
#     buffer = io.BytesIO()
#
#     # Convert to WebP format with compression
#     if output_format == 'WEBP':
#         # JPEG and PNG will be converted to WebP
#         if image.format in ['JPEG', 'PNG']:
#             image.save(buffer, format='WEBP', quality=85)  # Adjust quality as needed for compression
#         elif image.format == 'GIF':
#             # GIFs are handled separately to retain animation if needed
#             gif = imageio.mimread(image_file)
#             imageio.mimsave(buffer, gif, format='WEBP', duration=0.1)
#     else:
#         # Handle other formats as fallback if not converting to WebP
#         image.save(buffer, format=image.format, quality=85, optimize=True)
#
#     compressed_image = buffer.getvalue()
#     return compressed_image, f"image/{output_format.lower()}"


# def compress_image(image_file, max_size=(800, 800), quality=80):
#     compressed_image = None
#     # Infer content type from the file extension if necessary
#     if image_file.name.lower().endswith('.jpeg') or image_file.name.lower().endswith('.jpg'):
#         image_format = 'image/jpeg'
#     elif image_file.name.lower().endswith('.png'):
#         image_format = 'image/png'
#     elif image_file.name.lower().endswith('.gif'):
#         image_format = 'image/gif'
#     else:
#         return image_file  # Unsupported format, return original file
#
#
#     # Handle JPEG and PNG
#     if image_format in ['image/jpeg', 'image/png']:
#         image = Image.open(image_file)
#         image.thumbnail(max_size, Image.Resampling.LANCZOS)  # Resize while maintaining aspect ratio
#         buffer = io.BytesIO()
#         if image_format == 'image/jpeg':
#             image.save(buffer, format='JPEG', quality=quality)  # Compress JPEG
#         # elif image_format == 'image/jpg':
#         #     image.save(buffer, format='JPG', optimize=True)  # Compress JPG
#         else:
#             image.save(buffer, format='PNG', optimize=True)  # Compress PNG
#         compressed_image = buffer.getvalue()
#
#     # Handle SVG
#     # elif image_format == 'image/svg+xml':
#     #     buffer = io.BytesIO(image_file.read())
#     #     compressed_image = cairosvg.svg2png(bytestring=buffer.getvalue())  # Convert SVG to PNG
#
#     # Handle GIF
#     elif image_format == 'image/gif':
#         gif = imageio.mimread(image_file)
#         buffer = io.BytesIO()
#         imageio.mimsave(buffer, gif, format='GIF', duration=0.1)  # Compress GIF
#         compressed_image = buffer.getvalue()
#
#     else:
#         compressed_image = image_file
#
#     return compressed_image , image_format


# Function to compress a video file
# def compress_video(video_file):
#     with VideoFileClip(video_file.temporary_file_path()) as video:
#         video_resized = video.resize(0.5)  # Resize to 50% of the original
#         video_io = io.BytesIO()
#         video_resized.write_videofile(video_io, codec="libx264", preset="medium", bitrate="500k")
#         return ContentFile(video_io.getvalue(), name=video_file.name), 'video/mp4'

