"""Pinned MySQL QA process for the V7.3.3 branch."""
from deployment.v732.staging_mysql import main

if __name__ == "__main__":
    main(version="V7.3.3", branch="fix/kmg-v7.3.3-final-production", port=19833)
