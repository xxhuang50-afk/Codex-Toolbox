"""Start the exact Toolbox sources from the relocatable, offline app."""
import os
import sys
from pathlib import Path
from multiprocessing import freeze_support

if __name__ == "__main__":
    freeze_support()
    here = Path(__file__).resolve().parent
    libraries = here/"python"/"lib"
    os.environ["TCL_LIBRARY"] = str(libraries/"tcl9.0")
    os.environ["TK_LIBRARY"] = str(libraries/"tk9.0")
    os.environ["MPLCONFIGDIR"] = str(Path.home()/"Library"/"Caches"/"PeakLab"/"Matplotlib")
    sys.path.insert(0, str(here/"tools"/"PeakLab"))
    from peaklab.desktop import main
    raise SystemExit(main())
