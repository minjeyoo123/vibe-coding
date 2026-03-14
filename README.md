# 바이브코딩 – LLM 설정 (auto)

환경 변수만 맞추면 LLM 클라이언트와 `chat()` 이 자동으로 동작합니다.

## 설정

1. 의존성 설치  
   `pip install -r requirements.txt`

2. `.env` 만들기  
   `.env.example` 을 복사해 `.env` 로 저장한 뒤 API 키 입력.

   ```bash
   cp .env.example .env
   ```

   `.env` 예시:
   ```env
   OPENAI_API_KEY=sk-...
   LLM_PROVIDER=openai
   LLM_MODEL=gpt-4o-mini
   ```

3. 사용  
   `python example_llm.py`  
   또는 코드에서:
   ```python
   from llm_config import chat
   print(chat("안녕?"))
   ```

- **auto**: `LLM_PROVIDER`, API 키에 따라 OpenAI / Anthropic 클라이언트를 자동 선택합니다.
