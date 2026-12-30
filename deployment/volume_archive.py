"""Nén và giải nén kho công khai, kho riêng; không đi theo liên kết và không khôi phục chủ sở hữu."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import tarfile
import tempfile


ROOTS = {"media": Path("/app/media"), "private_vault": Path("/app/private_vault")}
WINDOWS_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])", re.IGNORECASE)


def safe_path(path):
    """Từ chối liên kết và điểm chuyển hướng trên toàn đường dẫn, kể cả junction của Windows."""
    path = Path(path).absolute()
    if ".." in path.parts:
        raise ValueError("Unsafe parent traversal in storage path")
    for component in (*reversed(path.parents), path):
        try:
            info = component.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked storage paths are forbidden")
    return path


def safe_name(name):
    parts = name.split("/")
    if any(
        not part or part in (".", "..") or part.endswith((" ", "."))
        or WINDOWS_DEVICE.fullmatch(part.split(".", 1)[0].rstrip(" "))
        or any(ord(char) < 32 or char in '<>:"\\|?*' for char in part)
        for part in parts
    ):
        raise ValueError("Unsafe archive entry")
    return parts


def summarize(files):
    checksum = hashlib.sha256()
    for name, size, digest in sorted(files):
        checksum.update(json.dumps([name, size, digest], ensure_ascii=True).encode() + b"\n")
    return {
        "files": len(files), "expanded_bytes": sum(size for _, size, _ in files),
        "tree_sha256": checksum.hexdigest(),
    }


def storage_inventory(root):
    root = safe_path(root)
    if not root.is_dir():
        raise ValueError("Required storage root must exist and be readable")
    files = []
    pending = [root]
    while pending:
        directory = pending.pop()
        for path in directory.iterdir():
            name = path.relative_to(root).as_posix()
            safe_name(name)
            safe_path(path)
            if path.is_dir():
                pending.append(path)
            elif path.is_file():
                with path.open("rb") as source:
                    files.append((name, path.stat().st_size, hashlib.file_digest(source, "sha256").hexdigest()))
            else:
                raise ValueError("Storage contains special files")
    return summarize(files)


def validate_archive(path):
    """Kiểm mọi mục trong gói trước khi ghi bất cứ tệp nào ra kho."""
    seen = set()
    files = []
    file_paths = set()
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            name = member.name
            safe_name(name)
            folded = name.casefold()
            if not (member.isfile() or member.isdir()) or folded in seen:
                raise ValueError("Unsafe or duplicate archive entry")
            seen.add(folded)
            if member.isfile():
                file_paths.add(folded)
                with archive.extractfile(member) as stream:
                    checksum = hashlib.file_digest(stream, "sha256").hexdigest()
                files.append((name, member.size, checksum))
        for name in seen:
            if any(str(parent) in file_paths for parent in PurePosixPath(name).parents):
                raise ValueError("Archive file conflicts with a directory")
    return summarize(files)


def export_archive(root, output, *, public=False):
    root = safe_path(root)
    if not root.is_dir():
        raise ValueError("Storage root must be a regular directory")
    paths = sorted(root.rglob("*"))
    if any(path.is_symlink() or not (path.is_file() or path.is_dir()) for path in paths):
        raise ValueError("Storage contains links or special files; backup refused")
    with tarfile.open(fileobj=output, mode="w|gz") as archive:
        for path in paths:
            safe_path(path)
            safe_name(path.relative_to(root).as_posix())
            info = archive.gettarinfo(str(path), arcname=path.relative_to(root).as_posix())
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = (0o755 if info.isdir() else 0o644) if public else (0o700 if info.isdir() else 0o600)
            if not (info.isfile() or info.isdir()):
                raise ValueError("Storage contains linked or special files; backup refused")
            if info.isfile():
                with path.open("rb") as source:
                    archive.addfile(info, source)
            else:
                archive.addfile(info)


def restore_archive(path, root, *, public=False):
    validate_archive(path)
    root = safe_path(root)
    if not root.is_dir() or any(root.iterdir()):
        raise ValueError("Restore requires an existing empty storage directory")
    directory_mode, file_mode = (0o755, 0o644) if public else (0o700, 0o600)
    root.chmod(directory_mode)

    def ensure_directory(directory):
        current = root
        for part in directory.relative_to(root).parts:
            current = safe_path(current / part)
            current.mkdir(exist_ok=True, mode=directory_mode)
            current.chmod(directory_mode)

    with tarfile.open(path, "r:gz") as archive:
        for member in archive.getmembers():
            target = safe_path(root.joinpath(*PurePosixPath(member.name).parts))
            if member.isdir():
                ensure_directory(target)
            else:
                ensure_directory(target.parent)
                with target.open("xb") as destination, archive.extractfile(member) as source:
                    target.chmod(file_mode)
                    shutil.copyfileobj(source, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("export", "restore"))
    parser.add_argument("storage", choices=ROOTS)
    args = parser.parse_args()
    root = ROOTS[args.storage]
    if args.action == "export":
        export_archive(root, sys.stdout.buffer, public=args.storage == "media")
    else:
        with tempfile.TemporaryDirectory(prefix="kmg-restore-") as temporary:
            archive_path = Path(temporary) / "storage.tar.gz"
            with archive_path.open("xb") as output:
                shutil.copyfileobj(sys.stdin.buffer, output)
            restore_archive(archive_path, root, public=args.storage == "media")


if __name__ == "__main__":
    main()
