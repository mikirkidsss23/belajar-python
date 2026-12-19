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

# 2. Input user
print("Ketik/paste teks yang mau dianalisis, lalu tekan Enter:")
teks = input("> ").strip()

if not teks:
    print("Teks kosong. Batal.")
    raise SystemExit(0)

# 3. Prompt minta JSON ketat
prompt = (
    "Analisis teks berikut. Balas HANYA dengan JSON valid tanpa markdown, "
    "tanpa penjelasan tambahan. Gunakan format persis:\n"
    '{"ringkasan": "2 kalimat sederhana", '
    '"kata_kunci": ["kata1", "kata2", "kata3"], '
    '"nada": "satu kata suasana teks"}\n\n'
    "Teks:\n" + teks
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

# 4. Panggil API
try:
    res = requests.post(url, headers=headers, json=data, timeout=60)
    res.raise_for_status()
    hasil = res.json()

    if not hasil.get("success", True):
        print("API error:", hasil.get("errors"))
        raise SystemExit(1)

    result = hasil.get("result", {})

    # BEDAH RESPONS
    print("\n=== STRUKTUR RESPONS API ===")
    print("Kunci level atas:", list(hasil.keys()))
    print("Kunci di result  :", list(result.keys()))
    if "usage" in result:
        print("Usage            :", result["usage"])

    # Ambil teks/jawaban dari berbagai kemungkinan bentuk Cloudflare
    teks_ai = None

    if "response" in result:
        teks_ai = result["response"]
    elif "choices" in result and isinstance(result["choices"], list) and result["choices"]:
        pilihan = result["choices"][0]
        if isinstance(pilihan, dict):
            pesan = pilihan.get("message", {})
            if isinstance(pesan, dict):
                teks_ai = pesan.get("content")
            elif isinstance(pesan, str):
                teks_ai = pesan
            else:
                teks_ai = pilihan.get("text")

    if teks_ai is None:
        print("Bentuk respons tidak dikenal:", result)
        raise SystemExit(1)

except requests.exceptions.Timeout:
    print("Koneksi timeout. Coba lagi nanti.")
    raise SystemExit(1)
except requests.exceptions.RequestException as e:
    print("Gagal memanggil API:", e)
    raise SystemExit(1)

# 5. Bersihkan & parse JSON (tahan jika sudah berupa dict)
def bersihkan_json(teks_mentah):
    if isinstance(teks_mentah, dict):
        return teks_mentah

    if not isinstance(teks_mentah, str):
        teks_mentah = json.dumps(teks_mentah, ensure_ascii=False)

    t = teks_mentah.strip()
    if t.startswith("```"):
        t = t.strip("`")
        if t.lower().startswith("json"):
            t = t[4:].strip()

    mulai = t.find("{")
    akhir = t.rfind("}")
    if mulai != -1 and akhir != -1 and akhir > mulai:
        t = t[mulai:akhir+1]
    return t

try:
    teks_bersih = bersihkan_json(teks_ai)
    if isinstance(teks_bersih, dict):
        data_terstruktur = teks_bersih
    else:
        data_terstruktur = json.loads(teks_bersih)
except (json.JSONDecodeError, TypeError) as e:
    print("Gagal parse JSON dari AI:", e)
    print("Respons mentah AI:\n", teks_ai)
    raise SystemExit(1)

# 6. Tampilkan hasil
print("\n=== HASIL TERSTRUKTUR ===")
print("Ringkasan  :", data_terstruktur.get("ringkasan"))
print("Kata kunci :", ", ".join(data_terstruktur.get("kata_kunci", [])))
print("Nada       :", data_terstruktur.get("nada"))

# 7. Simpan ke hasil/
os.makedirs("hasil", exist_ok=True)
waktu = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
nama_file = f"hasil/analisis_{waktu}.json"

with open(nama_file, "w", encoding="utf-8") as f:
    json.dump({
        "waktu": waktu,
        "input": teks,
        "hasil": data_terstruktur,
        "usage": result.get("usage")
    }, f, ensure_ascii=False, indent=2)

print(f"\nTersimpan di: {nama_file}")
