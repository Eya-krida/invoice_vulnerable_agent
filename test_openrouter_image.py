import os, requests, json, base64 #vérifier si le modèle reçoit rééllement les images 
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("OPENROUTER_API_KEY")

image_path = Path("test_invoice.png")
b64_data = base64.b64encode(image_path.read_bytes()).decode("utf-8")
data_uri = f"data:image/png;base64,{b64_data}"

response = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={"Authorization": f"Bearer {api_key}"},
    json={
        "model": "nvidia/nemotron-nano-12b-v2-vl:free",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "What do you see in this image? One sentence."},
                    {"type": "image_url", "image_url": {"url": data_uri}}
                ]
            }
        ]
    }
)
print("Status code:", response.status_code)
print(json.dumps(response.json(), indent=2)[:2000])
