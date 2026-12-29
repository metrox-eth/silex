"""Feedback reader shared by the basket transfer phases."""

import time
from rest_motion import arm, require, path
from thermal_return import ThermalBus
from pick import grip as grip
from arm_visit import Views, Reader, interrupted
import silex


class WithReadRetry(ThermalBus):
    def read(self, i, address, n):
        if address == 62 and n == 4:
            for _ in range(3):
                v, t, alarm = [self.read(i, j, 1)[0] for j in (62, 63, 65)]
                require(not alarm, f"J{i} alarm {alarm}")
                if 107 <= v <= 126 and 0 < t:
                    return [v, t, 0, alarm]
                require(100 <= v < 107 and 0 < t < 60, f"J{i} electrical {v} {t}")
                time.sleep(0.008)
            raise RuntimeError(f"J{i} sustained low supply")
        data, status, alarm = self.sdk.readTxRx(self.port, i, address, n)
        if status == arm.sdk.COMM_RX_CORRUPT and not alarm:
            # Retry only the missing READ, never repeat a motor command.
            time.sleep(0.003)
            return super().read(i, address, n)
        require(
            status == 0 and not alarm and len(data) == n,
            f"J{i} receive {status} alarm {alarm}",
        )
        return data
