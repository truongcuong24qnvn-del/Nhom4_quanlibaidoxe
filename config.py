from pathlib import Path
APP_NAME = "Parkly - Quản lý bãi đỗ xe"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "parking_data.json"
USER_FILE = DATA_DIR / "users.json"
BACKUP_DIR = DATA_DIR / "backups"
BIKE_RATE = 5000
CAR_RATE = 20000
RATE_API = "https://open.er-api.com/v6/latest/VND"
CURRENCIES = ("USD", "EUR", "JPY", "SGD")
