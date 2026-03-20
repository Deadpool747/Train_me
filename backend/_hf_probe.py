from pathlib import Path
import httpx

env = {}
for line in Path('.env').read_text(encoding='utf-8').splitlines():
    line=line.strip()
    if not line or line.startswith('#') or '=' not in line:
        continue
    k,v = line.split('=',1)
    env[k.strip()] = v.strip()

token = env.get('HF_API_KEY','')
model = env.get('HF_MODEL','HuggingFaceH4/zephyr-7b-beta')
base = env.get('HF_BASE_URL','https://router.huggingface.co/v1').rstrip('/')

url = f"{base}/chat/completions"
headers = {'Authorization': f'Bearer {token}', 'Content-Type':'application/json'}
body = {
    'model': model,
    'messages': [
        {'role':'system','content':'You are helpful.'},
        {'role':'user','content':'Return exactly: test-ok'}
    ],
    'temperature': 0.1,
    'max_tokens': 30,
}

r = httpx.post(url, headers=headers, json=body, timeout=45)
print('status', r.status_code)
print(r.text[:500])
