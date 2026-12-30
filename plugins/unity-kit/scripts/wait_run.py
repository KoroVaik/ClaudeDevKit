"""Wait for a command a helper started in the background, in one blocking call short enough for the host.

    unity-kit-wait <output file> [--seconds N]

The command was started with the Bash tool's run_in_background as `<command>; echo "unity-kit-exit $?"`; <output file>
is the file the tool named for it. The call returns once that mark is there, with the output and the exit status,
or after N seconds (default 110) with a RUNNING line: then the same call is made again. 110 s is under the Bash tool's
default timeout of 120 s and the 180 s after which the host moves a helper's foreground command to the background. A
helper that ends its turn instead wakes the session that waits for it with a notice that holds no result.
Exit code: 0 ended or still running (the first line says which), 2 no such file.
"""
import argparse
import os
import re
import sys
import time

# At a line's end, not only on a line of its own (output with no final newline), and not only last: a program the
# command left running, such as an editor it opened, may print on.
MARK = re.compile(r"unity-kit-exit (\d+)[ \r]*$", re.MULTILINE)
SHOWN = 20000  # characters of output printed; the Bash tool cuts a result at 30000
HOST_LIMIT_MINUTES = 120  # the host kills a background command after 2 hours


def read(path):
    with open(path, encoding="utf-8", errors="replace") as file:
        return file.read()


def split_exit(text):
    """(output without the mark, exit status), or None while the command runs."""
    marks = list(MARK.finditer(text))
    if not marks:
        return None
    return text[:marks[-1].start()].rstrip(), int(marks[-1].group(1))


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output")
    parser.add_argument("--seconds", type=float, default=110)
    args = parser.parse_args(argv)
    if not os.path.isfile(args.output):
        print("no such file: %s. Give the output file the Bash tool named when it started the command." % args.output)
        return 2
    stop = time.monotonic() + args.seconds
    while True:
        ended = split_exit(read(args.output))
        if ended or time.monotonic() >= stop:
            break
        time.sleep(min(1, args.seconds))
    if ended:
        output, status = ended
        print("ENDED, exit status %d" % status)
        if len(output) > SHOWN:
            print("(the last %d characters; the whole output: %s)" % (SHOWN, args.output))
            output = output[-SHOWN:]
        print(output)
        return 0
    minutes = (time.time() - os.path.getctime(args.output)) / 60
    if minutes >= HOST_LIMIT_MINUTES:
        print("NO END after %d min: the host kills a background command after 2 hours. Stop waiting and report it."
              % minutes)
    else:
        print("RUNNING, %d min so far. Make the same call again now, unless the time allowed for the command is over; do not end your turn to wait." % minutes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
