"""Konfigurasi pusat untuk proyek deteksi trafik kapal."""

RANDOM_SEED = 42
PIXEL_SIZE_M = 10        # ukuran piksel GeoTIFF hasil unduhan (scene_table.csv)
PIXEL_AREA_M2 = PIXEL_SIZE_M ** 2

# Prapemrosesan (notebook 02)
EPS_DB = 1e-10           # batas bawah sebelum log10 agar piksel bernilai 0 tidak menjadi -inf
EDGE_MASK_PX = 40        # piksel tepi yang dibuang: > setengah jendela latar CFAR usulan (85 px)
CALM_SEA_MEDIAN_DB = -20 # median laut VV di bawah ini = tanggal laut sangat tenang (dianalisis terpisah)
SPECKLE_FILTER = "lee"   # filter speckle terpilih dari perbandingan Lee vs median
SPECKLE_SIZE = 7         # ukuran jendela filter terpilih (piksel)

# Segmentasi (notebook 03)
CFAR_GUARD_SIZE_PX = 10  # radius guard -> kotak 21 x 21 px
CFAR_WINDOW_SIZE_PX = 42 # radius training -> kotak 85 x 85 px
CFAR_PFA = 1e-6          # target false alarm awal
CFAR_ENL = 3.7           # ENL clutter laut hasil estimasi tahap 2
OTSU_BINS = 256          # jumlah bin histogram Otsu
MIN_OBJECT_PX = 5        # ukuran minimum komponen setelah morfologi
CFAR_ZERO_AS_NAN = True  # piksel 0 (di bawah noise floor) dikeluarkan dari estimasi latar CFAR
CLOSING_RADIUS_PX = 1    # closing disk(1): menyatukan fragmen kapal tanpa menggabungkan kapal berbeda

DATA_DIR = "TODO_DRIVE_DATA_FOLDER"  # dipakai saat dijalankan di Google Colab
RAW_DATA_DIR = "data/raw"
PROCESSED_DATA_DIR = "data/processed"
AOI_PATH = "aoi/aoi.geojson"
SCENE_TABLE_PATH = "data/scene_table.csv"
GROUND_TRUTH_PATH = "ground_truth/ground_truth.csv"
RESULTS_DIR = "results"
