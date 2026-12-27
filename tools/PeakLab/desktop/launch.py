import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from peaklab.desktop import main
    raise SystemExit(main())
