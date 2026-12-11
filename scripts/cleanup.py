import argparse
import shutil


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("Requiere --confirm")
    shutil.rmtree("qdrant_storage", ignore_errors=True)
    print("qdrant_storage eliminado")


if __name__ == "__" + "main__":
    main()
