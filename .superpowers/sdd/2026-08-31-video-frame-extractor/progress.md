Task 1: fix round 1/5 - reviewer found Critical type mismatches and is_complete() logic error

Issues to fix:
- VideoInfo.path should be Path, not str
- VideoInfo.duration should be Optional[float]
- CameraSet fields should be Path (non-optional)
- CameraSet.is_complete() should check file.exists(), not for None
- EpisodeMetadata.episode_id should be int, not str
- EpisodeMetadata.original_path should be Path, not str
- EpisodeMetadata.video_infos should be Optional[Dict[str, VideoInfo]]
- ProcessingResult.episode_id should be int, not str
- Add default_factory for list fields
- Add default value for processing_time
- OutputMode should inherit from (str, Enum)
- Add VideoFrameExtractorException base class
