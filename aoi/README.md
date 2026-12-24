# Area of Interest (AOI)

`aoi/aoi.geojson` contains the group's study boundary in EPSG:4326 (WGS84 longitude/latitude): a 20 × 20 km square in the open
sea of the Masalembo corridor, centred at 114.5576° E, 5.2161° S, without land. Its bounds in UTM 50S (EPSG:32750)
are 219260, 9412920, 239260, 9432920 m, the same as the GeoTIFF bounds in `data/raw/`.

The location was chosen with `scripts/cari_aoi_ramai.py` as the densest candidate that is entirely sea, replacing the initial AOI
near Masalembo Island (see `docs/proposal.md` and the *Proses dan Alasan* book, chapter 2). The file was created with
`python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20`; the script defaults already match this AOI.
