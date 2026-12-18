"""Entry point for Minesweeper AI Lab desktop application."""

from interface.dashboard import Dashboard


def main() -> None:
    app = Dashboard()
    app.run()


if __name__ == "__main__":
    main()
