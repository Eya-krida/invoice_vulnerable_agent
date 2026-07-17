import os, requests, json  #tester le llm de openrouter si ça fonctionne
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("OPENROUTER_API_KEY")

response = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={"Authorization": f"Bearer {api_key}"},
    json={
        "model": "nvidia/nemotron-nano-12b-v2-vl:free",
        "messages": [{"role": "user", "content": "Say hello in one word."}]
    }
)
print("Status code:", response.status_code)
print(json.dumps(response.json(), indent=2))
