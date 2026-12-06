# Area of Interest (AOI)

`aoi/aoi.geojson` berisi batas kajian kelompok dalam EPSG:4326 (longitude/latitude WGS84): persegi 20 × 20 km di laut
terbuka koridor Masalembo, berpusat di 114,5576° BT, 5,2161° LS, tanpa daratan. Batasnya dalam UTM 50S (EPSG:32750)
adalah 219260, 9412920, 239260, 9432920 m, sama dengan batas GeoTIFF di `data/raw/`.

Lokasi dipilih dengan `scripts/cari_aoi_ramai.py` sebagai kandidat terpadat yang seluruhnya laut, menggantikan AOI awal
dekat Pulau Masalembo (lihat `docs/proposal.md` dan buku *Proses dan Alasan*, bab 2). Berkas dibuat dengan
`python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20`; nilai bawaan skrip sudah sama dengan AOI ini.
