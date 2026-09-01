"""Tests for logger configuration."""

import pytest
import logging
import tempfile
from pathlib import Path
from unittest.mock import Mock
from src.infrastructure.logger import setup_logger
from src.config.settings import Settings


@pytest.fixture
def temp_log_dir(tmp_path):
    """Create a temporary log directory."""
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    return log_dir


@pytest.fixture
def test_settings(temp_log_dir):
    """Create test settings with temporary log directory."""
    settings = Settings()
    settings.LOG_DIR = temp_log_dir
    settings.LOG_LEVEL = "INFO"
    settings.LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    settings.LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    return settings


class TestSetupLogger:
    """Tests for setup_logger function."""

    def test_setup_logger_returns_logger(self, test_settings):
        """Test that setup_logger returns a logging.Logger instance."""
        logger = setup_logger(test_settings)
        assert isinstance(logger, logging.Logger)

    def test_logger_has_correct_level(self, test_settings):
        """Test that logger is configured with correct log level."""
        logger = setup_logger(test_settings)
        assert logger.level == logging.INFO

    def test_logger_has_console_handler(self, test_settings):
        """Test that logger has a console (StreamHandler)."""
        logger = setup_logger(test_settings)
        console_handlers = [
            h for h in logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
        ]
        assert len(console_handlers) > 0

    def test_logger_has_file_handler(self, test_settings):
        """Test that logger has a file handler."""
        logger = setup_logger(test_settings)
        file_handlers = [h for h in logger.handlers if isinstance(h, logging.FileHandler)]
        assert len(file_handlers) > 0

    def test_log_directory_is_created(self, tmp_path):
        """Test that log directory is created if it doesn't exist."""
        log_dir = tmp_path / "new_logs"
        settings = Settings()
        settings.LOG_DIR = log_dir

        assert not log_dir.exists()
        setup_logger(settings)
        assert log_dir.exists()

    def test_log_file_is_created(self, test_settings):
        """Test that log file is created in the correct directory."""
        logger = setup_logger(test_settings)
        logger.info("Test log message")

        log_files = list(test_settings.LOG_DIR.glob("*.log"))
        assert len(log_files) > 0

    def test_console_handler_format(self, test_settings):
        """Test that console handler has correct format."""
        logger = setup_logger(test_settings)
        console_handlers = [
            h for h in logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
        ]

        assert len(console_handlers) > 0
        handler = console_handlers[0]
        assert handler.formatter is not None
        assert test_settings.LOG_FORMAT in handler.formatter._fmt

    def test_file_handler_format(self, test_settings):
        """Test that file handler has correct format."""
        logger = setup_logger(test_settings)
        file_handlers = [h for h in logger.handlers if isinstance(h, logging.FileHandler)]

        assert len(file_handlers) > 0
        handler = file_handlers[0]
        assert handler.formatter is not None
        assert test_settings.LOG_FORMAT in handler.formatter._fmt

    def test_different_log_levels(self, temp_log_dir):
        """Test that logger respects different log levels."""
        settings = Settings()
        settings.LOG_DIR = temp_log_dir

        # Test DEBUG level
        settings.LOG_LEVEL = "DEBUG"
        logger = setup_logger(settings)
        assert logger.level == logging.DEBUG

        # Clean up handlers before next test
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)

        # Test WARNING level
        settings.LOG_LEVEL = "WARNING"
        logger = setup_logger(settings)
        assert logger.level == logging.WARNING

    def test_logger_can_log_messages(self, test_settings):
        """Test that logger can actually log messages to file."""
        logger = setup_logger(test_settings)

        # Log some messages
        logger.info("Test info message")
        logger.warning("Test warning message")

        # Find the log file
        log_files = list(test_settings.LOG_DIR.glob("*.log"))
        assert len(log_files) > 0

        # Read log file and verify messages were written
        log_content = log_files[0].read_text(encoding="utf-8")
        assert "Test info message" in log_content
        assert "Test warning message" in log_content

    def test_multiple_setup_calls_dont_duplicate_handlers(self, test_settings):
        """Test that calling setup_logger multiple times doesn't duplicate handlers."""
        logger1 = setup_logger(test_settings)
        initial_handler_count = len(logger1.handlers)

        logger2 = setup_logger(test_settings)
        final_handler_count = len(logger2.handlers)

        # Should not have more handlers after second call
        assert final_handler_count == initial_handler_count
