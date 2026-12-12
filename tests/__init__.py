import os

os.environ.pop("FAMILY_PRIVATE_DIR", None)          # a test never reads the real environment's private folder; one that needs it sets it itself
