from __future__ import annotations

from impose import impose


@impose(impose_api_method="POST")
def seed_data(environment: str, rows: int = 100) -> str:
    """Seed sample data into an environment.

    Use this command after creating a new development or staging environment.
    The example only prints what would happen, but a real admin tool could
    connect to a database, create reference records, and prepare test users.

    Args:
        environment: Environment to seed, such as dev, staging, or prod.
        rows: Number of sample records to create.
    """
    message = f"Seeded {rows} rows into the {environment} environment."
    print(message)
    return message


@impose(impose_api_method="GET")
def download_data(dataset: str, destination: str) -> str:
    """Download an admin dataset to a local destination.

    This represents an operational export command. A production version could
    validate access, stream an object from storage, and write it to the given
    destination path.

    Args:
        dataset: Dataset identifier to download.
        destination: Local path where the dataset should be written.
    """
    message = f"Downloaded dataset {dataset} to {destination}."
    print(message)
    return message
