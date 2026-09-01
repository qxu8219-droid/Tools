import unittest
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
        video_info = VideoInfo(
            path="/path/to/video.mp4",
            width=1920,
            height=1080,
            fps=30.0,
            frame_count=900,
            duration=30.0,
        )
        self.assertEqual(video_info.path, "/path/to/video.mp4")
        self.assertEqual(video_info.width, 1920)
        self.assertEqual(video_info.height, 1080)
        self.assertEqual(video_info.fps, 30.0)
        self.assertEqual(video_info.frame_count, 900)
        self.assertEqual(video_info.duration, 30.0)


class TestCameraSet(unittest.TestCase):
    def test_camera_set_creation(self):
        """Test CameraSet dataclass creation"""
        camera_set = CameraSet(
            cam_high="high.mp4",
            cam_high_right="high_right.mp4",
            cam_left_wrist="left_wrist.mp4",
            cam_right_wrist="right_wrist.mp4",
        )
        self.assertEqual(camera_set.cam_high, "high.mp4")
        self.assertEqual(camera_set.cam_high_right, "high_right.mp4")
        self.assertEqual(camera_set.cam_left_wrist, "left_wrist.mp4")
        self.assertEqual(camera_set.cam_right_wrist, "right_wrist.mp4")

    def test_camera_set_to_dict(self):
        """Test CameraSet to_dict method"""
        camera_set = CameraSet(
            cam_high="high.mp4",
            cam_high_right="high_right.mp4",
            cam_left_wrist="left_wrist.mp4",
            cam_right_wrist="right_wrist.mp4",
        )
        expected = {
            "cam_high": "high.mp4",
            "cam_high_right": "high_right.mp4",
            "cam_left_wrist": "left_wrist.mp4",
            "cam_right_wrist": "right_wrist.mp4",
        }
        self.assertEqual(camera_set.to_dict(), expected)

    def test_camera_set_is_complete_all_cameras(self):
        """Test is_complete returns True when all cameras present"""
        camera_set = CameraSet(
            cam_high="high.mp4",
            cam_high_right="high_right.mp4",
            cam_left_wrist="left_wrist.mp4",
            cam_right_wrist="right_wrist.mp4",
        )
        self.assertTrue(camera_set.is_complete())

    def test_camera_set_is_complete_missing_camera(self):
        """Test is_complete returns False when camera is None"""
        camera_set = CameraSet(
            cam_high="high.mp4",
            cam_high_right=None,
            cam_left_wrist="left_wrist.mp4",
            cam_right_wrist="right_wrist.mp4",
        )
        self.assertFalse(camera_set.is_complete())

    def test_camera_set_is_complete_all_none(self):
        """Test is_complete returns False when all cameras are None"""
        camera_set = CameraSet(
            cam_high=None,
            cam_high_right=None,
            cam_left_wrist=None,
            cam_right_wrist=None,
        )
        self.assertFalse(camera_set.is_complete())


class TestEpisodeMetadata(unittest.TestCase):
    def test_episode_metadata_creation(self):
        """Test EpisodeMetadata dataclass creation"""
        cameras = CameraSet(
            cam_high="high.mp4",
            cam_high_right="high_right.mp4",
            cam_left_wrist="left_wrist.mp4",
            cam_right_wrist="right_wrist.mp4",
        )
        video_infos = {
            "cam_high": VideoInfo(
                path="/path/high.mp4",
                width=1920,
                height=1080,
                fps=30.0,
                frame_count=900,
                duration=30.0,
            )
        }
        timestamp = datetime(2026, 8, 31, 12, 0, 0)

        metadata = EpisodeMetadata(
            episode_id="episode_001",
            original_path="/path/to/episode",
            session_timestamp=timestamp,
            cameras=cameras,
            video_infos=video_infos,
        )

        self.assertEqual(metadata.episode_id, "episode_001")
        self.assertEqual(metadata.original_path, "/path/to/episode")
        self.assertEqual(metadata.session_timestamp, timestamp)
        self.assertEqual(metadata.cameras, cameras)
        self.assertEqual(metadata.video_infos, video_infos)


class TestValidationResult(unittest.TestCase):
    def test_validation_result_valid(self):
        """Test ValidationResult dataclass for valid case"""
        result = ValidationResult(
            is_valid=True,
            min_frame_count=900,
            warnings=[],
            errors=[],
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
            episode_id="episode_001",
            success=True,
            frames_extracted=900,
            warnings=[],
            errors=[],
            processing_time=45.5,
        )
        self.assertEqual(result.episode_id, "episode_001")
        self.assertTrue(result.success)
        self.assertEqual(result.frames_extracted, 900)
        self.assertEqual(result.warnings, [])
        self.assertEqual(result.errors, [])
        self.assertEqual(result.processing_time, 45.5)

    def test_processing_result_failure(self):
        """Test ProcessingResult dataclass for failed processing"""
        result = ProcessingResult(
            episode_id="episode_002",
            success=False,
            frames_extracted=0,
            warnings=["Low disk space"],
            errors=["FFmpeg error"],
            processing_time=5.0,
        )
        self.assertEqual(result.episode_id, "episode_002")
        self.assertFalse(result.success)
        self.assertEqual(result.frames_extracted, 0)
        self.assertEqual(result.warnings, ["Low disk space"])
        self.assertEqual(result.errors, ["FFmpeg error"])
        self.assertEqual(result.processing_time, 5.0)


class TestExceptions(unittest.TestCase):
    def test_ffmpeg_not_found_error(self):
        """Test FFmpegNotFoundError exception"""
        with self.assertRaises(FFmpegNotFoundError) as context:
            raise FFmpegNotFoundError("FFmpeg not found")
        self.assertEqual(str(context.exception), "FFmpeg not found")

    def test_video_corrupted_error(self):
        """Test VideoCorruptedError exception"""
        with self.assertRaises(VideoCorruptedError) as context:
            raise VideoCorruptedError("Video is corrupted")
        self.assertEqual(str(context.exception), "Video is corrupted")

    def test_insufficient_disk_space_error(self):
        """Test InsufficientDiskSpaceError exception"""
        with self.assertRaises(InsufficientDiskSpaceError) as context:
            raise InsufficientDiskSpaceError("Not enough disk space")
        self.assertEqual(str(context.exception), "Not enough disk space")

    def test_invalid_configuration_error(self):
        """Test InvalidConfigurationError exception"""
        with self.assertRaises(InvalidConfigurationError) as context:
            raise InvalidConfigurationError("Invalid configuration")
        self.assertEqual(str(context.exception), "Invalid configuration")


if __name__ == "__main__":
    unittest.main()
