from importlib import import_module


def load_profile(profile_name):

    module = import_module(
        f"profiles.{profile_name}"
    )

    return module.PROFILE