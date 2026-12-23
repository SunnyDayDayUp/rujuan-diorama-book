"""Create an independent, unapproved story with no inherited art or assets."""
import argparse
from server import create


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('slug')
    parser.add_argument('title')
    args = parser.parse_args()
    try:
        print(create(args.slug, args.title))
    except (FileExistsError, ValueError) as err:
        parser.error(str(err))
