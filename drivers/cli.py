from pathlib import Path

from drivers.profile_loader import load_profile
from drivers.executor import run_profile


def profile_list():

    profile_dir = Path("profiles")

    for file in sorted(
        profile_dir.glob("*.py")
    ):

        if file.name == "__init__.py":
            continue

        print(file.stem)


def profile_show(profile_name):

    profile = load_profile(
        profile_name
    )

    print()
    print(f"Name : {profile.name}")

    print()
    print("Test Points")
    print("-" * 40)

    for point in profile.test_points:

        print(
            f"PDO={point.voltage}V "
            f"LOAD={point.current:.1f}A"
        )


def run(profile_name):

    run_profile(
        profile_name
    )
