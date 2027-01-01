import argparse

from app import App

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GazeGuard: study in front of your webcam.")
    parser.add_argument("--camera", type=int, default=0, help="camera number (default 0)")
    App(parser.parse_args().camera).run()
