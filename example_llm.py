"""LLM 자동 설정 사용 예시."""
from llm_config import chat

if __name__ == "__main__":
    reply = chat("안녕, 한 줄로 자기소개해줘.")
    print(reply)
