from core.models.power_profile_model import (
    PowerProfileModel,
)

profile = PowerProfileModel(
    name="PD100",
    protocol="PD",
)

profile.add_step(5, 3)
profile.add_step(9, 3)
profile.add_step(12, 3)
profile.add_step(15, 3)
profile.add_step(20, 5)

print(profile.max_power())