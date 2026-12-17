import os
import requests

with open(os.path.expanduser("~/cf_account.txt")) as f:
    account_id = f.read().strip()

with open(os.path.expanduser("~/cf_token.txt")) as f:
    api_token = f.read().strip()

prompt = (
    "Ringkas paragraf ini dalam 2 kalimat sederhana:\n\n"
    "Rumah masa kecil saya beratap terpal di kaki Gunung Tambora. "
    "Bapak dan Mama guru honorer yang harus gali lubang tutup lubang "
    "supaya dapur tetap berasap dan saya tetap sekolah."
)

url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/meta/llama-3.1-8b-instruct"

headers = {
    "Authorization": f"Bearer {api_token}",
    "Content-Type": "application/json"
}

data = {
    "messages": [{"role": "user", "content": prompt}]
}

res = requests.post(url, headers=headers, json=data, timeout=60)

if res.status_code != 200:
    print("HTTP Error:", res.status_code)
    print(res.text)
else:
    hasil = res.json()
    if not hasil.get("success", True):
        print("API error:", hasil.get("errors"))
    else:
        print("=== HASIL ===\n")
        print(hasil["result"]["response"])
