import os
import json
import datetime
import requests

# 1. Baca kredensial
try:
    with open(os.path.expanduser("~/cf_account.txt")) as f:
        account_id = f.read().strip()
    with open(os.path.expanduser("~/cf_token.txt")) as f:
        api_token = f.read().strip()
except FileNotFoundError as e:
    print("File kredensial tidak ditemukan:", e)
    raise SystemExit(1)

# 2. Ambil input dari user
print("Ketik/paste teks yang mau diringkas, lalu tekan Enter:")
teks = input("> ").strip()

if not teks:
    print("Teks kosong. Batal.")
    raise SystemExit(0)

prompt = (
    "Ringkas teks berikut dalam 2 kalimat sederhana, "
    "gunakan bahasa Indonesia:\n\n" + teks
)

url = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{account_id}/ai/run/@cf/meta/llama-3.1-8b-instruct"
)

headers = {
    "Authorization": f"Bearer {api_token}",
    "Content-Type": "application/json"
}

data = {
    "messages": [{"role": "user", "content": prompt}]
}

# 3. Panggil API dengan error handling
try:
    res = requests.post(url, headers=headers, json=data, timeout=60)
    res.raise_for_status()
    hasil = res.json()

    if not hasil.get("success", True):
        print("API error:", hasil.get("errors"))
        raise SystemExit(1)

    ringkasan = hasil["result"]["response"]

except requests.exceptions.Timeout:
    print("Koneksi timeout. Coba lagi nanti.")
    raise SystemExit(1)
except requests.exceptions.RequestException as e:
    print("Gagal memanggil API:", e)
    raise SystemExit(1)

# 4. Tampilkan dan simpan hasil ke JSON
print("\n=== HASIL ===\n")
print(ringkasan)

os.makedirs("hasil", exist_ok=True)
waktu = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
nama_file = f"hasil/ringkasan_{waktu}.json"

with open(nama_file, "w", encoding="utf-8") as f:
    json.dump({
        "waktu": waktu,
        "input": teks,
        "ringkasan": ringkasan
    }, f, ensure_ascii=False, indent=2)

print(f"\nTersimpan di: {nama_file}")
