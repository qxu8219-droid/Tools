import unittest
import tempfile
from datetime import datetime
from pathlib import Path

from src.core.models import (
    OutputMode,
    VideoInfo,
    CameraSet,
    EpisodeMetadata,
    ValidationResult,
    ProcessingResult,
)
from src.core.exceptions import (
    VideoFrameExtractorException,
    FFmpegNotFoundError,
    VideoCorruptedError,
    InsufficientDiskSpaceError,
    InvalidConfigurationError,
)


class TestOutputMode(unittest.TestCase):
    def test_output_mode_values(self):
        """Test OutputMode enum has correct values"""
        self.assertEqual(OutputMode.SEPARATE.value, "A")
        self.assertEqual(OutputMode.SHARED.value, "B")


class TestVideoInfo(unittest.TestCase):
    def test_video_info_creation(self):
        """Test VideoInfo dataclass creation"""
        video_path = Path("/path/to/video.mp4")
        video_info = VideoInfo(
            path=video_path,
            width=1920,
            height=1080,
            fps=30.0,
            frame_count=900,
            duration=30.0,
        )
        self.assertEqual(video_info.path, video_path)
        self.assertEqual(video_info.width, 1920)
        self.assertEqual(video_info.height, 1080)
        self.assertEqual(video_info.fps, 30.0)
        self.assertEqual(video_info.frame_count, 900)
        self.assertEqual(video_info.duration, 30.0)

    def test_video_info_optional_duration(self):
        """Test VideoInfo with optional duration"""
        video_path = Path("/path/to/video.mp4")
        video_info = VideoInfo(
            path=video_path,
            width=1920,
            height=1080,
            fps=30.0,
            frame_count=900,
            duration=None,
        )
        self.assertIsNone(video_info.duration)


class TestCameraSet(unittest.TestCase):
    def setUp(self):
        """Create temporary files for testing"""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)

        # Create temporary video files
        self.cam_high = self.temp_path / "high.mp4"
        self.cam_high_right = self.temp_path / "high_right.mp4"
        self.cam_left_wrist = self.temp_path / "left_wrist.mp4"
        self.cam_right_wrist = self.temp_path / "right_wrist.mp4"

        self.cam_high.touch()
        self.cam_high_right.touch()
        self.cam_left_wrist.touch()
        self.cam_right_wrist.touch()

    def tearDown(self):
        """Clean up temporary files"""
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_camera_set_creation(self):
        """Test CameraSet dataclass creation"""
        camera_set = CameraSet(
            cam_high=self.cam_high,
            cam_high_right=self.cam_high_right,
            cam_left_wrist=self.cam_left_wrist,
            cam_right_wrist=self.cam_right_wrist,
        )
        self.assertEqual(camera_set.cam_high, self.cam_high)
        self.assertEqual(camera_set.cam_high_right, self.cam_high_right)
        self.assertEqual(camera_set.cam_left_wrist, self.cam_left_wrist)
        self.assertEqual(camera_set.cam_right_wrist, self.cam_right_wrist)

    def test_camera_set_to_dict(self):
        """Test CameraSet to_dict method"""
        camera_set = CameraSet(
            cam_high=self.cam_high,
            cam_high_right=self.cam_high_right,
            cam_left_wrist=self.cam_left_wrist,
            cam_right_wrist=self.cam_right_wrist,
        )
        result = camera_set.to_dict()
        self.assertEqual(result["cam_high"], self.cam_high)
        self.assertEqual(result["cam_high_right"], self.cam_high_right)
        self.assertEqual(result["cam_left_wrist"], self.cam_left_wrist)
        self.assertEqual(result["cam_right_wrist"], self.cam_right_wrist)

    def test_camera_set_is_complete_all_cameras(self):
        """Test is_complete returns True when all camera files exist"""
        camera_set = CameraSet(
            cam_high=self.cam_high,
            cam_high_right=self.cam_high_right,
            cam_left_wrist=self.cam_left_wrist,
            cam_right_wrist=self.cam_right_wrist,
        )
        self.assertTrue(camera_set.is_complete())

    def test_camera_set_is_complete_missing_camera(self):
        """Test is_complete returns False when a camera file doesn't exist"""
        missing_file = self.temp_path / "missing.mp4"
        camera_set = CameraSet(
            cam_high=self.cam_high,
            cam_high_right=missing_file,
            cam_left_wrist=self.cam_left_wrist,
            cam_right_wrist=self.cam_right_wrist,
        )
        self.assertFalse(camera_set.is_complete())

    def test_camera_set_is_complete_all_missing(self):
        """Test is_complete returns False when all camera files don't exist"""
        camera_set = CameraSet(
            cam_high=Path("nonexistent1.mp4"),
            cam_high_right=Path("nonexistent2.mp4"),
            cam_left_wrist=Path("nonexistent3.mp4"),
            cam_right_wrist=Path("nonexistent4.mp4"),
        )
        self.assertFalse(camera_set.is_complete())


class TestEpisodeMetadata(unittest.TestCase):
    def test_episode_metadata_creation(self):
        """Test EpisodeMetadata dataclass creation"""
        temp_dir = tempfile.mkdtemp()
        temp_path = Path(temp_dir)

        cam_high = temp_path / "high.mp4"
        cam_high_right = temp_path / "high_right.mp4"
        cam_left_wrist = temp_path / "left_wrist.mp4"
        cam_right_wrist = temp_path / "right_wrist.mp4"

        cam_high.touch()
        cam_high_right.touch()
        cam_left_wrist.touch()
        cam_right_wrist.touch()

        cameras = CameraSet(
            cam_high=cam_high,
            cam_high_right=cam_high_right,
            cam_left_wrist=cam_left_wrist,
            cam_right_wrist=cam_right_wrist,
        )
        video_infos = {
            "cam_high": VideoInfo(
                path=cam_high,
                width=1920,
                height=1080,
                fps=30.0,
                frame_count=900,
                duration=30.0,
            )
        }
        timestamp = datetime(2026, 8, 31, 12, 0, 0)
        original_path = Path("/path/to/episode")

        metadata = EpisodeMetadata(
            episode_id=1,
            original_path=original_path,
            session_timestamp=timestamp,
            cameras=cameras,
            video_infos=video_infos,
        )

        self.assertEqual(metadata.episode_id, 1)
        self.assertEqual(metadata.original_path, original_path)
        self.assertEqual(metadata.session_timestamp, timestamp)
        self.assertEqual(metadata.cameras, cameras)
        self.assertEqual(metadata.video_infos, video_infos)

        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)

    def test_episode_metadata_optional_video_infos(self):
        """Test EpisodeMetadata with optional video_infos"""
        temp_dir = tempfile.mkdtemp()
        temp_path = Path(temp_dir)

        cam_high = temp_path / "high.mp4"
        cam_high_right = temp_path / "high_right.mp4"
        cam_left_wrist = temp_path / "left_wrist.mp4"
        cam_right_wrist = temp_path / "right_wrist.mp4"

        cam_high.touch()
        cam_high_right.touch()
        cam_left_wrist.touch()
        cam_right_wrist.touch()

        cameras = CameraSet(
            cam_high=cam_high,
            cam_high_right=cam_high_right,
            cam_left_wrist=cam_left_wrist,
            cam_right_wrist=cam_right_wrist,
        )
        timestamp = datetime(2026, 8, 31, 12, 0, 0)
        original_path = Path("/path/to/episode")

        metadata = EpisodeMetadata(
            episode_id=1,
            original_path=original_path,
            session_timestamp=timestamp,
            cameras=cameras,
            video_infos=None,
        )

        self.assertIsNone(metadata.video_infos)

        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)


class TestValidationResult(unittest.TestCase):
    def test_validation_result_valid(self):
        """Test ValidationResult dataclass for valid case"""
        result = ValidationResult(
            is_valid=True,
            min_frame_count=900,
        )
        self.assertTrue(result.is_valid)
        self.assertEqual(result.min_frame_count, 900)
        self.assertEqual(result.warnings, [])
        self.assertEqual(result.errors, [])

    def test_validation_result_invalid(self):
        """Test ValidationResult dataclass for invalid case"""
        result = ValidationResult(
            is_valid=False,
            min_frame_count=0,
            warnings=["Warning message"],
            errors=["Error message"],
        )
        self.assertFalse(result.is_valid)
        self.assertEqual(result.min_frame_count, 0)
        self.assertEqual(result.warnings, ["Warning message"])
        self.assertEqual(result.errors, ["Error message"])


class TestProcessingResult(unittest.TestCase):
    def test_processing_result_success(self):
        """Test ProcessingResult dataclass for successful processing"""
        result = ProcessingResult(
            episode_id=1,
            success=True,
            frames_extracted=900,
            processing_time=45.5,
        )
        self.assertEqual(result.episode_id, 1)
        self.assertTrue(result.success)
        self.assertEqual(result.frames_extracted, 900)
        self.assertEqual(result.warnings, [])
        self.assertEqual(result.errors, [])
        self.assertEqual(result.processing_time, 45.5)

    def test_processing_result_failure(self):
        """Test ProcessingResult dataclass for failed processing"""
        result = ProcessingResult(
            episode_id=2,
            success=False,
            frames_extracted=0,
            warnings=["Low disk space"],
            errors=["FFmpeg error"],
            processing_time=5.0,
        )
        self.assertEqual(result.episode_id, 2)
        self.assertFalse(result.success)
        self.assertEqual(result.frames_extracted, 0)
        self.assertEqual(result.warnings, ["Low disk space"])
        self.assertEqual(result.errors, ["FFmpeg error"])
        self.assertEqual(result.processing_time, 5.0)

    def test_processing_result_default_processing_time(self):
        """Test ProcessingResult with default processing_time"""
        result = ProcessingResult(
            episode_id=3,
            success=True,
            frames_extracted=100,
        )
        self.assertEqual(result.processing_time, 0.0)


class TestExceptions(unittest.TestCase):
    def test_base_exception(self):
        """Test VideoFrameExtractorException base class"""
        with self.assertRaises(VideoFrameExtractorException) as context:
            raise VideoFrameExtractorException("Base error")
        self.assertEqual(str(context.exception), "Base error")

    def test_ffmpeg_not_found_error(self):
        """Test FFmpegNotFoundError exception"""
        with self.assertRaises(FFmpegNotFoundError) as context:
            raise FFmpegNotFoundError("FFmpeg not found")
        self.assertEqual(str(context.exception), "FFmpeg not found")
        self.assertIsInstance(context.exception, VideoFrameExtractorException)

    def test_video_corrupted_error(self):
        """Test VideoCorruptedError exception"""
        with self.assertRaises(VideoCorruptedError) as context:
            raise VideoCorruptedError("Video is corrupted")
        self.assertEqual(str(context.exception), "Video is corrupted")
        self.assertIsInstance(context.exception, VideoFrameExtractorException)

    def test_insufficient_disk_space_error(self):
        """Test InsufficientDiskSpaceError exception"""
        with self.assertRaises(InsufficientDiskSpaceError) as context:
            raise InsufficientDiskSpaceError("Not enough disk space")
        self.assertEqual(str(context.exception), "Not enough disk space")
        self.assertIsInstance(context.exception, VideoFrameExtractorException)

    def test_invalid_configuration_error(self):
        """Test InvalidConfigurationError exception"""
        with self.assertRaises(InvalidConfigurationError) as context:
            raise InvalidConfigurationError("Invalid configuration")
        self.assertEqual(str(context.exception), "Invalid configuration")
        self.assertIsInstance(context.exception, VideoFrameExtractorException)


if __name__ == "__main__":
    unittest.main()
