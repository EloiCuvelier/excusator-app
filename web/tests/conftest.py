import os
import sys

# Rend les modules de web/ importables depuis les tests.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Force le dépôt en mémoire pendant les tests.
os.environ.pop("STORAGE_ACCOUNT_NAME", None)
os.environ.pop("APPLICATIONINSIGHTS_CONNECTION_STRING", None)
