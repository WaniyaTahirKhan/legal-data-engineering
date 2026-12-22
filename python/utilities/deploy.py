"""Create the database and run every script in order on an empty server.

python -m python.utilities.deploy
"""
from python.utilities.sqlserver import ROOT, SCRIPTS, batches, connect


def main():
    for number, path in enumerate(SCRIPTS):
        connection = connect("master" if number == 0 else None)
        cursor = connection.cursor()
        for batch in batches((ROOT / path).read_text()):
            cursor.execute(batch)
            while cursor.nextset():  # surface errors from later statements
                pass
        connection.close()
        print("ran", path, flush=True)


if __name__ == "__main__":
    main()
