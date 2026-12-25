"""minfold: crash-safe file rewrite for the per-minute jobs' state files.

`atomic_write(path, text)` writes a temp file in the SAME directory, flushes
+ fsyncs it, then `os.replace`s it over `path` (atomic on POSIX). A stop at
any point — minute_jobs' time limit (SystemExit 124), SIGTERM, a crash —
leaves either the complete old file or the complete new one, never a
half-written one. The temp file is removed when the write does not finish.
"""
import os
import tempfile


def atomic_write(path, text, mode=0o600):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(path) + ".", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    try:   # the rename itself survives a power cut too
        dfd = os.open(d, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except OSError:
        pass
