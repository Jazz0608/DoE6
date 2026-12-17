from enum import Enum


class DOEState(Enum):

    INIT = "INIT"

    LOAD_PROFILE = "LOAD_PROFILE"

    RUN_TEST_POINT = "RUN_TEST_POINT"

    COMPLETE = "COMPLETE"

    CLEANUP = "CLEANUP"