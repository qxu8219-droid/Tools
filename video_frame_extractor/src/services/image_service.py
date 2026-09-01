"""Image processing service."""

from pathlib import Path
from typing import List, Tuple

from PIL import Image


class ImageService:
    """Service for image resizing and processing."""

    def __init__(self, target_size: Tuple[int, int]):
        """Initialize image service.

        Args:
            target_size: Target size as (width, height) tuple
        """
        self.target_size = target_size

    def resize_image(self, input_path: Path, output_path: Path) -> None:
        """Resize a single image to target size.

        Args:
            input_path: Path to input image file
            output_path: Path where resized image should be saved

        Raises:
            FileNotFoundError: If input file does not exist
            OSError: If image cannot be opened or saved
        """
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")

        # Open the image
        img = Image.open(input_path)

        # Convert to RGB if needed (handles RGBA, grayscale, etc.)
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # Resize using bilinear interpolation (LANCZOS is default but BILINEAR is specified)
        resized_img = img.resize(self.target_size, Image.BILINEAR)

        # Create output directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Save as PNG
        resized_img.save(output_path, 'PNG')

    def batch_resize(
        self,
        input_dir: Path,
        output_paths: List[Path],
        max_frames: int
    ) -> int:
        """Resize multiple images from input directory.

        Args:
            input_dir: Directory containing input images
            output_paths: List of paths where resized images should be saved
            max_frames: Maximum number of frames to process

        Returns:
            Number of images successfully resized

        Raises:
            FileNotFoundError: If input directory does not exist
        """
        if not input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {input_dir}")

        # Get all image files from input directory (sorted)
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff'}
        image_files = sorted([
            f for f in input_dir.iterdir()
            if f.is_file() and f.suffix.lower() in image_extensions
        ])

        # Determine how many images to process
        num_to_process = min(len(image_files), len(output_paths), max_frames)

        # Resize each image
        resized_count = 0
        for i in range(num_to_process):
            try:
                self.resize_image(image_files[i], output_paths[i])
                resized_count += 1
            except Exception as e:
                # Log error but continue with next image
                # In production, proper logging should be used
                continue

        return resized_count
