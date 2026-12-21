import os

MAX_MB = int(os.getenv("MAX_MB", 25))
MAX_ROWS = int(os.getenv("MAX_ROWS", 100000))
MAX_COLUMNS = int(os.getenv("MAX_COLUMNS", 500))
MAX_CELLS = int(os.getenv("MAX_CELLS", 4000000))
SEED = 42
