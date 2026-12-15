import os
import sys
import yt_dlp

def main():
    print("="*50)
    print("  OTOMATIK INDIRME BOTU (YOUTUBE, SPOTIFY vs.)  ")
    print("="*50)

    # Indirilenler klasörünü oluştur
    download_dir = "Indirilenler"
    if not os.path.exists(download_dir):
        os.makedirs(download_dir)

    # Linkleri oku
    links_file = "linkler.txt"
    if not os.path.exists(links_file):
        print(f"[HATA] {links_file} dosyasi bulunamadi. Lutfen olusturun ve icine linkleri ekleyin.")
        input("Cikmak icin ENTER'a basin...")
        return

    with open(links_file, "r", encoding="utf-8") as f:
        links = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    if not links:
        print("[UYARI] linkler.txt dosyasinda hic link bulunamadi!")
        input("Cikmak icin ENTER'a basin...")
        return

    print(f"Toplam {len(links)} adet link bulundu.\n")
    print("Lutfen bir indirme formati secin:")
    print("1 - Muzik Olarak Indir (MP3)")
    print("2 - Video Olarak Indir (MP4)")
    
    secim = input("Seciminiz (1 veya 2): ").strip()

    if secim == "1":
        print("\nMuzik formati secildi. Sesler ayiklanip MP3'e donusturulecek...")
        ydl_opts = {
            'ignoreerrors': True,
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
            'quiet': False,
            'remote_components': 'ejs:github',
        }
    elif secim == "2":
        print("\nVideo formati secildi. MP4 olarak indirilecek...")
        ydl_opts = {
            'ignoreerrors': True,
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
            'quiet': False,
            'remote_components': 'ejs:github',
        }
    else:
        print("Gecersiz secim! Cikis yapiliyor.")
        return

    print("\nIndirme basliyor... Lutfen bekleyin.\n")
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download(links)
        print("\n[BASARILI] Tum islemler tamamlandi! Dosyalariniz 'Indirilenler' klasorune kaydedildi.")
    except Exception as e:
        print(f"\n[HATA] Indirme sirasinda bir sorun olustu: {e}")

    print("="*50)
    input("Kapatmak icin ENTER'a basin...")

if __name__ == "__main__":
    main()
