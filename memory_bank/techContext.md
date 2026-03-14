# Tech Context

## 기술 스택
- Python 3.9+
- LLM: OpenAI / Anthropic (llm_config.py, .env)
- YouTube Viewer: PyQt5, yt-dlp, requests, Pillow. 다운로드 시 ffmpeg 사용(고화질 병합).
- Git, GitHub CLI (gh)

## 환경 / 제약
- macOS, Cursor IDE. ffmpeg는 PATH에 등록 필요(brew install ffmpeg).

## 규칙
- API 키는 .env, 코드에는 하드코딩 금지
