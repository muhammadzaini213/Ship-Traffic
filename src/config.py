"""Central configuration for the ship traffic detection project."""

RANDOM_SEED = 42
PIXEL_SIZE_M = 10        # pixel size of the downloaded GeoTIFFs (scene_table.csv)
PIXEL_AREA_M2 = PIXEL_SIZE_M ** 2

# Preprocessing (notebook 02)
EPS_DB = 1e-10           # lower bound before log10 so pixels equal to 0 do not become -inf
EDGE_MASK_PX = 40        # edge pixels removed: close to half the proposed CFAR background window (85 px)
CALM_SEA_MEDIAN_DB = -20 # VV sea median below this = very calm sea date (analysed separately)
SPECKLE_FILTER = "lee"   # speckle filter chosen from the Lee vs median comparison
SPECKLE_SIZE = 7         # window size of the chosen filter (pixels)

# Segmentation (notebook 03)
CFAR_GUARD_SIZE_PX = 10  # guard radius -> 21 x 21 px box
CFAR_WINDOW_SIZE_PX = 42 # training radius -> 85 x 85 px box
CFAR_PFA = 1e-6          # initial false alarm target
CFAR_ENL = 3.7           # sea clutter ENL estimated in stage 2
OTSU_BINS = 256          # number of Otsu histogram bins
MIN_OBJECT_PX = 5        # minimum component size after morphology
CFAR_ZERO_AS_NAN = True  # 0 pixels (below the noise floor) are excluded from the CFAR background estimate
CLOSING_RADIUS_PX = 1    # closing disk(1): joins ship fragments without merging different ships

# Features (notebook 04)
GLCM_LEVELS = 32         # GLCM grey levels (quantisation -30..+5 dB)
GLCM_CHIP_RADIUS_PX = 10 # 21 x 21 px chip around the object centroid
VH_CONFIRM_PFA = CFAR_PFA  # VH confirmation: the VH peak must pass the same Gamma CFAR threshold (Pfa, ENL)

# Evaluation (notebook 05)
MATCH_TOL_PX = 10        # matching tolerance between GT point and detection centroid (100 m)
# first 6 labelled dates = development set (used while designing the pipeline, including VH confirmation);
# the other 6 dates were labelled later = separate test set, not used for any design decision
TGL_PENGEMBANGAN = ["2026-07-12", "2026-07-24", "2026-08-29", "2026-09-10", "2026-10-04", "2026-12-03"]
DENSITY_CELL_PX = 200    # 2 x 2 km density map cell
DENSITY_SIGMA_PX = 100   # Gaussian kernel sigma of the smooth density map (1 km)

DATA_DIR = "TODO_DRIVE_DATA_FOLDER"  # used when running on Google Colab
RAW_DATA_DIR = "data/raw"
PROCESSED_DATA_DIR = "data/processed"
AOI_PATH = "aoi/aoi.geojson"
SCENE_TABLE_PATH = "data/scene_table.csv"
GROUND_TRUTH_PATH = "ground_truth/ground_truth.csv"
RESULTS_DIR = "results"
