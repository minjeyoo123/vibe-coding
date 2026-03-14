"""
LLM 설정 - 환경 변수에서 자동 로드
"""
import os
from pathlib import Path

# .env 자동 로드 (python-dotenv 설치 시)
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(env_path)
except ImportError:
    pass

# 자동 설정
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


def get_client(auto=True):
    """설정된 provider에 맞는 클라이언트 자동 반환."""
    if auto and LLM_PROVIDER == "anthropic" and ANTHROPIC_API_KEY:
        try:
            import anthropic
            return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY), "anthropic"
        except ImportError:
            pass
    if auto and OPENAI_API_KEY:
        try:
            from openai import OpenAI
            return OpenAI(api_key=OPENAI_API_KEY), "openai"
        except ImportError:
            pass
    raise RuntimeError(
        "LLM 클라이언트를 만들 수 없습니다. "
        ".env에 OPENAI_API_KEY 또는 ANTHROPIC_API_KEY를 설정하고, openai / anthropic 패키지를 설치하세요."
    )


def chat(message: str, *, model: str | None = None) -> str:
    """한 번의 사용자 메시지로 LLM 응답 자동 생성."""
    client, provider = get_client()
    model = model or LLM_MODEL

    if provider == "openai":
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": message}],
        )
        return resp.choices[0].message.content

    if provider == "anthropic":
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            messages=[{"role": "user", "content": message}],
        )
        return resp.content[0].text

    raise RuntimeError(f"지원하지 않는 provider: {provider}")
