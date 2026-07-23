"""SPJ: compare outputs ignoring line order."""
import sys


def main():
    if len(sys.argv) < 4:
        sys.exit(1)
    with open(sys.argv[2]) as f:
        user = sorted(int(line.strip()) for line in f if line.strip())
    with open(sys.argv[3]) as f:
        expected = sorted(int(line.strip()) for line in f if line.strip())
    sys.exit(0 if user == expected else 1)


if __name__ == "__main__":
    main()