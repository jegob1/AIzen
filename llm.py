import requests
from search import naver_search
from rag import search_docs

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"

SEARCH_KEYWORDS = [
    "누구", "뭐", "어디", "언제", "날씨",
    "가격", "주가", "뉴스", "오늘", "현재"
]

def call_llm_stream(prompt: str):
    r = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": 0.2,
                "num_predict": 120
            }
        },
        stream=True,
        timeout=60
    )

    for line in r.iter_lines():
        if not line:
            continue
        data = line.decode("utf-8", errors="ignore")
        if '"response"' in data:
            yield data.split('"response":"')[1].split('"')[0]

def need_search(text: str) -> bool:
    return any(k in text for k in SEARCH_KEYWORDS)

def ask_llm(user_message: str):
    # 1. RAG first
    docs = search_docs(user_message)

    if docs:
        context = "\n".join(docs)
        prompt = (
            "Answer the question using ONLY the following document context.\n"
            "Do NOT guess.\n"
            "Summarize in Korean, max 3 lines.\n\n"
            f"Context:\n{context}\n\n"
            f"Question:\n{user_message}"
        )
        return call_llm_stream(prompt)

    # 2. Web search
    if need_search(user_message):
        info = naver_search(user_message)
        prompt = (
            "Summarize the following information in Korean.\n"
            "Max 3 lines.\n\n"
            f"{info}"
        )
        return call_llm_stream(prompt)

    # 3. Normal LLM
    prompt = (
        "Answer the following question in Korean.\n"
        "Max 3 lines.\n\n"
        f"{user_message}"
    )
    return call_llm_stream(prompt)
