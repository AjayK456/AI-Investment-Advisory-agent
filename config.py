# config.py
import os

# --- SINGLE POINT OF ENTRY ---
# Change this model once, and it updates the entire project.
ACTIVE_MODEL = "nvidia/nemotron-3-super-120b-a12b:free"    #inclusionai/ling-2.6-flash:free
                                                    #tencent/hy3-preview:free
                                                    #google/gemma-4-26b-a4b-it:free
                                                    #nvidia/nemotron-3-super-120b-a12b:free

# App Metadata (Required by OpenRouter for free tier rankings)
APP_URL = "http://localhost:3000"
APP_TITLE = "WealthManagementAI"