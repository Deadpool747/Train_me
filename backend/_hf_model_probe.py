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
base = env.get('HF_BASE_URL','https://router.huggingface.co/v1').rstrip('/')

candidates = [
    'Qwen/Qwen2.5-7B-Instruct',
    'meta-llama/Meta-Llama-3.1-8B-Instruct',
    'mistralai/Mistral-7B-Instruct-v0.3',
    'google/gemma-2-9b-it',
    'deepseek-ai/DeepSeek-R1-Distill-Qwen-7B',
]

headers = {'Authorization': f'Bearer {token}', 'Content-Type':'application/json'}
url = f"{base}/chat/completions"
for model in candidates:
    body = {
        'model': model,
        'messages': [
            {'role':'system','content':'You are helpful.'},
            {'role':'user','content':'Say test-ok'}
        ],
        'temperature': 0.1,
        'max_tokens': 20,
    }
    try:
        r = httpx.post(url, headers=headers, json=body, timeout=45)
        print(model, r.status_code)
        if r.status_code == 200:
            print('WORKING_MODEL', model)
            break
        else:
            print((r.text or '')[:220])
    except Exception as e:
        print(model, 'ERR', type(e).__name__, str(e))
