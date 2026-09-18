from drivers.doe_state_models import DOEState


class DOEStateMachine:

    def __init__(self):
        self.state = DOEState.INIT

    def next(self):

        if self.state == DOEState.INIT:
            self.state = DOEState.LOAD_PROFILE

        elif self.state == DOEState.LOAD_PROFILE:
            self.state = DOEState.RUN_TEST_POINT

        elif self.state == DOEState.RUN_TEST_POINT:
            self.state = DOEState.COMPLETE

        elif self.state == DOEState.COMPLETE:
            self.state = DOEState.CLEANUP

        return self.state