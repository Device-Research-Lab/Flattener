"""Run Flattener from the repository checkout."""

from flattener.cli import main
from flattener.pipeline import flatten  # Preserve the original Python import.


if __name__ == "__main__":
    main()
