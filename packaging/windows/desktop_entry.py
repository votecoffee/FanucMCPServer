"""Frozen desktop entry; package validation never connects to a controller."""
import sys

if len(sys.argv) == 3 and sys.argv[1] == "--verify-package":
    from project_media import verify_package

    raise SystemExit(verify_package(sys.argv[2]))

from fanuc_workbench.app import main

raise SystemExit(main())
