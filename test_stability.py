import os, time 
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

for i in range(5):
    try:
        start = time.time()
        r = client.chat.completions.create(
            model="nvidia/nemotron-nano-12b-v2-vl:free",
            messages=[{"role": "user", "content": "Say OK"}],
            timeout=20,
        )
        print(i, "OK", time.time() - start, r.choices[0].message.content)
    except Exception as e:
        print(i, "FAIL", type(e).__name__, e)
