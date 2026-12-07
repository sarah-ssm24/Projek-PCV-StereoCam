# Proyek 2 - Pengukuran Subjek dan Objek dengan Stereo Camera

Mata kuliah Pengolahan Citra dan Video
Nama: [Sarah Shafira Maulida] | NRP: [5024241035]

## 1. Deskripsi

Program ini mengukur ukuran sebenarnya (dalam cm) dari seseorang dan objek yang dipegangnya menggunakan video dari stereo camera yang dikalibrasi sendiri. Program hanya memakai OpenCV dan NumPy.

Tahapan: kalibrasi (chessboard) -> rectification -> disparity -> jarak -> pengukuran -> evaluasi terhadap ukuran asli.

## 2. Perangkat dan Setup

- Kamera: [jenis kamera stereo lab, mis. 2 webcam USB], resolusi per kamera [640 x 480]
- Chessboard: [9 x 6] sudut dalam, ukuran kotak [25] mm
- Objek yang dipegang: [Kotak Teh], ukuran asli [13 x 7] cm
- Python, OpenCV, NumPy

## 3. Struktur Repository

```
stereo.py      program utama (semua tahap)
rekam.avi      video rekaman (atau link, lihat bagian Video)
README.md      laporan ini
```

## 4. Cara Menjalankan

Atur `MODE` di bagian bawah `stereo.py` (atau beri argumen), lalu jalankan secara berurutan:

| Mode | Fungsi |
|---|---|
| `list` | cek indeks kamera |
| `capture` | ambil pasangan gambar chessboard (SPASI simpan, F kunci fokus) |
| `calib` | kalibrasi tiap kamera dan stereo, simpan `stereo.npz` |
| `record` | rekam video stereo `rekam.avi` |
| `rectify` | tampilkan hasil rectification dengan garis epipolar |
| `measure` | disparity, jarak, pengukuran (klik 2 titik), evaluasi |

## 5. Metode dan Hasil

### 5.1 Kalibrasi
- Jumlah pasangan gambar chessboard dipakai: 10
- Posisi dan sudut papan divariasikan (dekat/jauh, miring kiri/kanan/atas/bawah)
- Kalibrasi tiap kamera (`calibrateCamera`) lalu stereo (`stereoCalibrate`, intrinsik dikunci)
- Hasil: RMS kamera kiri [0.21] px, kanan [0.20] px, stereo [0.80] px; baseline [124.1] mm

<img width="640" height="480" alt="R04" src="https://github.com/user-attachments/assets/3c73ea5e-f647-4e48-b92b-4fde438a6295" />

### 5.2 Rectification
Gambar kiri dan kanan disejajarkan dengan `stereoRectify` dan `remap`. Garis hijau horizontal membuktikan titik yang sama berada pada baris yang sama di kedua gambar.

<img width="2537" height="1298" alt="Screenshot 2026-12-07 084659" src="https://github.com/user-attachments/assets/db7b808a-ad9a-4102-a15b-7e8b1d624d22" />

### 5.3 Disparity dan Jarak
- Disparity dihitung dengan `StereoSGBM` pada gambar yang sudah di-rectify
- Jarak: `Z = f * B / d` (f fokus dalam piksel, B baseline, d disparity), dihitung lewat matriks `Q` dari `stereoRectify`
- Nilai disparity diambil sebagai median di sekitar titik yang diklik untuk mengurangi noise

<img width="640" height="480" alt="disparity" src="https://github.com/user-attachments/assets/f9727638-c61e-47db-8eeb-bf5327d648bb" />

### 5.4 Pengukuran
- Dua titik diklik pada frame yang dipause (mis. kepala dan kaki untuk tinggi)
- Titik diubah menjadi koordinat 3D, ukuran = jarak Euclid kedua titik (cm)
- Diukur: tinggi orang, serta panjang, lebar, dan tinggi objek (sejauh terlihat kamera)

<img width="640" height="480" alt="ukur" src="https://github.com/user-attachments/assets/4bcdd781-b5be-4bb9-908b-fb0bfac4a795" />

## 6. Evaluasi

| Ukuran | Program (cm) | Asli (cm) | Selisih (cm) | Error (%) | Jarak dari kamera (cm) |
|---|---:|---:|---:|---:|---:|
| Tinggi orang | 154.6 | 165.0 | 10.4 | 6.3 | 325.2 |
| Objek: panjang | 14.4 | 13.0 | 1.4 | 11.1 | 271.8 |
| Objek: lebar | 11.2 | 7.0 | 4.2 | 59.6 | 269.3 |
| Objek: tinggi | - | - | - | - | - |

Ukuran asli diperoleh dengan [penggaris].

### Analisis
1. **Akurasi Pengukuran**

   Berdasarkan hasil pengujian, pengukuran tinggi orang memiliki akurasi paling baik dengan error sebesar 6,3%. Selanjutnya, pengukuran panjang objek memiliki error sebesar 11,1%, sedangkan pengukuran lebar objek memiliki error terbesar, yaitu 59,6%. Hal ini menunjukkan bahwa program lebih akurat dalam mengukur tinggi orang dibandingkan ukuran objek, khususnya lebar objek.

2. **Sumber Error**

   Beberapa faktor yang dapat menyebabkan perbedaan hasil pengukuran antara program dan ukuran sebenarnya antara lain:
   - Jarak objek dari kamera yang cukup jauh sehingga nilai disparity menjadi kecil dan pengukuran kurang akurat.
   - Sinkronisasi antara dua kamera yang kurang sempurna sehingga menghasilkan perbedaan posisi objek pada kedua gambar.
   - Area objek yang polos atau minim tekstur sehingga menyulitkan proses pencocokan titik (*feature matching*).
   - Pemilihan titik pengukuran secara manual yang dapat menimbulkan ketidaktepatan posisi.
   - Kesalahan kalibrasi kamera yang dapat memengaruhi hasil perhitungan kedalaman.
   - Fokus kamera dan pencahayaan yang kurang optimal sehingga mengurangi kualitas gambar.

3. **Pengaruh Jarak terhadap Akurasi**

   Jarak objek dari kamera berpengaruh terhadap akurasi pengukuran menggunakan metode stereo vision. Semakin jauh objek dari kamera, semakin kecil nilai disparity yang dihasilkan sehingga perubahan kecil pada posisi piksel dapat menyebabkan kesalahan perhitungan jarak yang lebih besar. Pada pengujian ini, jarak pengukuran berada pada rentang 269,3–325,2 cm. Namun, diperlukan pengujian tambahan untuk mengetahui pengaruh jarak secara lebih pasti terhadap besar error.

4. **Usulan Perbaikan**

   Beberapa upaya yang dapat dilakukan untuk meningkatkan akurasi pengukuran adalah:
   - Memperlebar jarak antar kamera (*baseline*) agar perbedaan disparity lebih mudah dideteksi.
   - Menggunakan dua kamera yang tersinkronisasi dengan baik.
   - Memastikan pencahayaan cukup dan merata agar gambar lebih jelas.
   - Menggunakan objek dengan tekstur yang lebih bervariasi agar proses pencocokan gambar lebih akurat.
   - Melakukan kalibrasi kamera dengan lebih teliti untuk mengurangi kesalahan pengukuran.
   - Memastikan fokus kamera optimal dan memilih titik pengukuran secara tepat.
     
## 7. Video

[[Link video rekaman atau video yang ditaruh di repo]](https://drive.google.com/file/d/1XrlvipMkdcQa1MbaAilZVgQ_pYgFIf5g/view?usp=sharing)

### 8. Kesimpulan

Stereo camera dapat digunakan untuk mengukur ukuran sebenarnya suatu objek dengan memanfaatkan metode stereo vision, meskipun hasil pengukurannya masih memiliki tingkat error yang berbeda-beda. Berdasarkan pengujian, error terkecil terdapat pada pengukuran tinggi orang sebesar 6,3%, sedangkan error terbesar terdapat pada pengukuran lebar objek sebesar 59,6%. Faktor yang paling berpengaruh terhadap hasil pengukuran adalah jarak objek dari kamera, nilai disparity, serta ketepatan pemilihan titik pengukuran.
