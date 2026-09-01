"""Tests for image_service module."""

from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os

import pytest
from PIL import Image

from src.services.image_service import ImageService


@pytest.fixture
def image_service():
    """Create an ImageService instance with default target size."""
    return ImageService(target_size=(224, 224))


@pytest.fixture
def custom_image_service():
    """Create an ImageService instance with custom target size."""
    return ImageService(target_size=(100, 100))


class TestImageServiceInit:
    """Tests for ImageService initialization."""

    def test_init_with_default_size(self):
        """Test initialization with default target size."""
        service = ImageService(target_size=(224, 224))
        assert service.target_size == (224, 224)

    def test_init_with_custom_size(self):
        """Test initialization with custom target size."""
        service = ImageService(target_size=(512, 512))
        assert service.target_size == (512, 512)


class TestResizeImage:
    """Tests for resize_image method."""

    def test_resize_image_success(self, image_service, tmp_path):
        """Test resizing a single image successfully."""
        # Create a test image
        input_path = tmp_path / "input.jpg"
        output_path = tmp_path / "output.png"

        test_img = Image.new('RGB', (640, 480), color='red')
        test_img.save(input_path)

        # Resize the image
        image_service.resize_image(input_path, output_path)

        # Verify output exists and has correct properties
        assert output_path.exists()

        output_img = Image.open(output_path)
        assert output_img.size == (224, 224)
        assert output_img.mode == 'RGB'
        assert output_img.format == 'PNG'

    def test_resize_image_with_different_aspect_ratio(self, image_service, tmp_path):
        """Test resizing an image with different aspect ratio (direct stretch)."""
        input_path = tmp_path / "input.jpg"
        output_path = tmp_path / "output.png"

        # Create a wide image
        test_img = Image.new('RGB', (1920, 1080), color='blue')
        test_img.save(input_path)

        image_service.resize_image(input_path, output_path)

        output_img = Image.open(output_path)
        # Should be stretched to exactly 224x224
        assert output_img.size == (224, 224)

    def test_resize_image_converts_rgba_to_rgb(self, image_service, tmp_path):
        """Test that RGBA images are converted to RGB."""
        input_path = tmp_path / "input.png"
        output_path = tmp_path / "output.png"

        # Create an RGBA image
        test_img = Image.new('RGBA', (640, 480), color=(255, 0, 0, 128))
        test_img.save(input_path)

        image_service.resize_image(input_path, output_path)

        output_img = Image.open(output_path)
        assert output_img.mode == 'RGB'
        assert output_img.size == (224, 224)

    def test_resize_image_converts_grayscale_to_rgb(self, image_service, tmp_path):
        """Test that grayscale images are converted to RGB."""
        input_path = tmp_path / "input.jpg"
        output_path = tmp_path / "output.png"

        # Create a grayscale image
        test_img = Image.new('L', (640, 480), color=128)
        test_img.save(input_path)

        image_service.resize_image(input_path, output_path)

        output_img = Image.open(output_path)
        assert output_img.mode == 'RGB'
        assert output_img.size == (224, 224)

    def test_resize_image_with_custom_size(self, custom_image_service, tmp_path):
        """Test resizing with custom target size."""
        input_path = tmp_path / "input.jpg"
        output_path = tmp_path / "output.png"

        test_img = Image.new('RGB', (640, 480), color='green')
        test_img.save(input_path)

        custom_image_service.resize_image(input_path, output_path)

        output_img = Image.open(output_path)
        assert output_img.size == (100, 100)

    def test_resize_image_nonexistent_input(self, image_service, tmp_path):
        """Test error handling when input file does not exist."""
        input_path = tmp_path / "nonexistent.jpg"
        output_path = tmp_path / "output.png"

        with pytest.raises(FileNotFoundError):
            image_service.resize_image(input_path, output_path)

    def test_resize_image_creates_output_directory(self, image_service, tmp_path):
        """Test that output directory is created if it doesn't exist."""
        input_path = tmp_path / "input.jpg"
        output_dir = tmp_path / "nested" / "output"
        output_path = output_dir / "output.png"

        test_img = Image.new('RGB', (640, 480), color='yellow')
        test_img.save(input_path)

        image_service.resize_image(input_path, output_path)

        assert output_path.exists()
        output_img = Image.open(output_path)
        assert output_img.size == (224, 224)


class TestBatchResize:
    """Tests for batch_resize method."""

    def test_batch_resize_success(self, image_service, tmp_path):
        """Test batch resizing multiple images."""
        # Create input directory with test images
        input_dir = tmp_path / "input"
        input_dir.mkdir()

        for i in range(3):
            img = Image.new('RGB', (640, 480), color='red')
            img.save(input_dir / f"frame_{i+1:06d}.jpg")

        # Define output paths
        output_paths = [
            tmp_path / "output" / f"resized_{i+1:06d}.png"
            for i in range(3)
        ]

        # Batch resize
        result_count = image_service.batch_resize(input_dir, output_paths, max_frames=3)

        # Verify all output images exist
        assert result_count == 3
        for output_path in output_paths:
            assert output_path.exists()
            output_img = Image.open(output_path)
            assert output_img.size == (224, 224)
            assert output_img.mode == 'RGB'

    def test_batch_resize_respects_max_frames(self, image_service, tmp_path):
        """Test that batch resize respects max_frames limit."""
        input_dir = tmp_path / "input"
        input_dir.mkdir()

        # Create 5 images
        for i in range(5):
            img = Image.new('RGB', (640, 480), color='blue')
            img.save(input_dir / f"frame_{i+1:06d}.jpg")

        # Only provide 3 output paths
        output_paths = [
            tmp_path / "output" / f"resized_{i+1:06d}.png"
            for i in range(3)
        ]

        result_count = image_service.batch_resize(input_dir, output_paths, max_frames=3)

        # Only 3 images should be resized
        assert result_count == 3
        for output_path in output_paths:
            assert output_path.exists()

    def test_batch_resize_with_mixed_formats(self, image_service, tmp_path):
        """Test batch resizing with different input formats."""
        input_dir = tmp_path / "input"
        input_dir.mkdir()

        # Create images with different formats
        Image.new('RGB', (640, 480), color='red').save(input_dir / "frame_000001.jpg")
        Image.new('RGB', (640, 480), color='green').save(input_dir / "frame_000002.png")
        Image.new('RGB', (640, 480), color='blue').save(input_dir / "frame_000003.bmp")

        output_paths = [
            tmp_path / "output" / f"resized_{i+1:06d}.png"
            for i in range(3)
        ]

        result_count = image_service.batch_resize(input_dir, output_paths, max_frames=3)

        assert result_count == 3
        for output_path in output_paths:
            assert output_path.exists()

    def test_batch_resize_empty_input_directory(self, image_service, tmp_path):
        """Test batch resize with empty input directory."""
        input_dir = tmp_path / "input"
        input_dir.mkdir()

        output_paths = [
            tmp_path / "output" / f"resized_{i+1:06d}.png"
            for i in range(3)
        ]

        result_count = image_service.batch_resize(input_dir, output_paths, max_frames=3)

        assert result_count == 0

    def test_batch_resize_fewer_images_than_max_frames(self, image_service, tmp_path):
        """Test batch resize when input has fewer images than max_frames."""
        input_dir = tmp_path / "input"
        input_dir.mkdir()

        # Create only 2 images
        for i in range(2):
            img = Image.new('RGB', (640, 480), color='yellow')
            img.save(input_dir / f"frame_{i+1:06d}.jpg")

        output_paths = [
            tmp_path / "output" / f"resized_{i+1:06d}.png"
            for i in range(2)
        ]

        result_count = image_service.batch_resize(input_dir, output_paths, max_frames=5)

        # Should resize only 2 images
        assert result_count == 2

    def test_batch_resize_nonexistent_input_directory(self, image_service, tmp_path):
        """Test error handling when input directory does not exist."""
        input_dir = tmp_path / "nonexistent"
        output_paths = [tmp_path / "output" / "resized_000001.png"]

        with pytest.raises(FileNotFoundError):
            image_service.batch_resize(input_dir, output_paths, max_frames=1)
