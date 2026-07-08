from __future__ import annotations

from impose import impose


@impose(impose_api_method="PATCH")
def move_s3_files(source: str, destination: str, dry_run: bool = True) -> str:
    """Move objects from one S3 prefix to another.

    The dry-run default makes the command safer for admin workflows. In a real
    tool this could list matching objects, copy them to the destination prefix,
    and remove the source objects only when dry-run is disabled.

    Args:
        source: Source S3 URI or prefix to move objects from.
        destination: Destination S3 URI or prefix to move objects to.
        dry_run: Preview the move without changing storage.
    """
    mode = "Would move" if dry_run else "Moved"
    message = f"{mode} files from {source} to {destination}."
    print(message)
    return message
