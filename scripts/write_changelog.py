import datetime
import sys

__version__ = sys.argv[1]

header = f"## {__version__}  -  {datetime.datetime.now().date().isoformat()}"
with open("CHANGELOG.md.new", "w") as changelog:
    changelog.write(header)
    changelog.write("\n")
    changelog.write("\n")
    changelog.write("* please write here \n\n")
