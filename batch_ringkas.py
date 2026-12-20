import os
import re
import json
import time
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

URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{account_id}/ai/run/@cf/meta/llama-3.1-8b-instruct"
)

HEADERS = {
    "Authorization": f"Bearer {api_token}",
    "Content-Type": "application/json"
}

# 2. Fungsi ambil teks AI yang tahan berbagai bentuk respons (hasil belajar Hari 4)
def ambil_teks_ai(hasil_json):
    result = hasil_json.get("result", {})
    if "response" in result:
        return result["response"]
    if "choices" in result and isinstance(result["choices"], list) and result["choices"]:
        pilihan = result["choices"][0]
        if isinstance(pilihan, dict):
            pesan = pilihan.get("message", {})
            if isinstance(pesan, dict):
                return pesan.get("content")
            if isinstance(pesan, str):
                return pesan
            return pilihan.get("text")
    return None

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

def ringkas_potongan(potongan, nomor, total):
    prompt = (
        "Ringkas potongan teks berikut dalam 1-2 kalimat sederhana "
        "berbahasa Indonesia. Balas HANYA JSON valid dengan format persis:\n"
        '{"ringkasan": "..."}\n\n'
        "Potongan teks:\n" + potongan
    )
    data = {"messages": [{"role": "user", "content": prompt}]}

    res = requests.post(URL, headers=HEADERS, json=data, timeout=60)
    res.raise_for_status()
    hasil = res.json()

    if not hasil.get("success", True):
        raise RuntimeError(str(hasil.get("errors")))

    teks_ai = ambil_teks_ai(hasil)
    if teks_ai is None:
        raise RuntimeError("Bentuk respons tidak dikenal")

    bersih = bersihkan_json(teks_ai)
    if isinstance(bersih, dict):
        obj = bersih
    else:
        obj = json.loads(bersih)

    return obj.get("ringkasan", "").strip()

# 3. Baca file input
nama_file_input = input("Nama file teks (default: contoh_bab.txt): ").strip()
if not nama_file_input:
    nama_file_input = "contoh_bab.txt"

try:
    with open(nama_file_input, "r", encoding="utf-8") as f:
        teks_penuh = f.read().strip()
except FileNotFoundError:
    print("File tidak ditemukan:", nama_file_input)
    raise SystemExit(1)

if not teks_penuh:
    print("File kosong. Batal.")
    raise SystemExit(0)

# 4. Pecah per paragraf (pisah baris kosong)
paragraf = [p.strip() for p in re.split(r"\n\s*\n", teks_penuh) if p.strip()]
print(f"\nTotal paragraf ditemukan: {len(paragraf)}")

# 5. Proses batch (satu per satu, tahan kalau 1 gagal)
detail_hasil = []
gagal = 0

for i, potongan in enumerate(paragraf, start=1):
    print(f"\n[{i}/{len(paragraf)}] Memproses ({len(potongan)} karakter)...")
    try:
        ringkasan = ringkas_potongan(potongan, i, len(paragraf))
        detail_hasil.append({
            "bagian": i,
            "panjang_karakter": len(potongan),
            "status": "ok",
            "ringkasan": ringkasan
        })
        print("  OK:", ringkasan)
    except Exception as e:
        gagal += 1
        detail_hasil.append({
            "bagian": i,
            "panjang_karakter": len(potongan),
            "status": "gagal",
            "error": str(e)
        })
        print("  GAGAL:", e)

    if i < len(paragraf):
        time.sleep(2)  # jeda biar aman dari rate limit

# 6. Gabungkan hasil
ringkasan_gabungan = "\n".join(
    f"- Bagian {d['bagian']}: {d['ringkasan']}"
    for d in detail_hasil if d["status"] == "ok"
)

print("\n=== RINGKASAN GABUNGAN ===")
print(ringkasan_gabungan)

# 7. Simpan hasil ke JSON
os.makedirs("hasil", exist_ok=True)
waktu = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
nama_output = f"hasil/batch_{os.path.splitext(os.path.basename(nama_file_input))[0]}_{waktu}.json"

with open(nama_output, "w", encoding="utf-8") as f:
    json.dump({
        "waktu": waktu,
        "file_input": nama_file_input,
        "total_bagian": len(paragraf),
        "berhasil": len(paragraf) - gagal,
        "gagal": gagal,
        "detail": detail_hasil,
        "ringkasan_gabungan": ringkasan_gabungan
    }, f, ensure_ascii=False, indent=2)

print(f"\nTersimpan di: {nama_output}")
