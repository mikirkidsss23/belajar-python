import datetime

print("Tulis catatan singkat hari ini:")
catatan = input("> ").strip()

if not catatan:
    print("Catatan kosong. Batal.")
    raise SystemExit(0)

waktu = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
baris = f"[{waktu}] {catatan}\n"

try:
    with open("hasil/log_harian.txt", "a", encoding="utf-8") as f:
        f.write(baris)
    print("Tersimpan di: hasil/log_harian.txt")
except OSError as e:
    print("Gagal menyimpan:", e)
