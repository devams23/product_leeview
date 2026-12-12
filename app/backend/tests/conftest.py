import os
import tempfile

# Settings are read at import time; these stand in so the tests never need a real .env.
# A throwaway data dir, so nothing a test does can write a database or secret into /data.
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp(prefix="leeview-tests-"))
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
# TestClient sends Host: testserver unless a test sets its own base_url.
os.environ.setdefault("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")
for name in (
    "DEEPGRAM_API_KEY",
    "NVIDIA_NIM_API_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
    "SUPABASE_ANON_KEY",
    "SUPABASE_JWT_SECRET",
):
    os.environ.setdefault(name, "test-value")
