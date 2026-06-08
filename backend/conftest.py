import sys
from pathlib import Path

# Ensure `src` is importable regardless of the working directory pytest is
# invoked from.
sys.path.insert(0, str(Path(__file__).parent))
