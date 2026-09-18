from drivers.doe_state_machine import DOEStateMachine

machine = DOEStateMachine()

print(machine.state)

while machine.state.name != "CLEANUP":

    print(machine.next())

print("Done")