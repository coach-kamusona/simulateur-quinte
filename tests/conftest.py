# © 2026 Coach Kamusona — permet aux tests d'importer les modules du dossier principal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
