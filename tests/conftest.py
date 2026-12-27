"""Set an isolated index before route modules create the Chroma client."""
import os
import tempfile

_data = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["RAG_DATA_DIR"] = _data.name
os.environ["ANONYMIZED_TELEMETRY"] = "False"
