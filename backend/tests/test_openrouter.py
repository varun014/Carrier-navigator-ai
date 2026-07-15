import requests

API_KEY="YOUR_API_KEY"

response=requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type":"application/json"
    },
    json={
        "model":"google/gemini-2.5-flash",
        "messages":[
            {
                "role":"user",
                "content":"Explain backend engineering in one sentence"
            }
        ]
    }
)

print(response.status_code)
print(response.text)