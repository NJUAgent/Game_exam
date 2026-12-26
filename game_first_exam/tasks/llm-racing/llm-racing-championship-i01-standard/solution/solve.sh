#!/bin/bash
set -euo pipefail
sed -e 's/LATERAL_ACCEL = 12/LATERAL_ACCEL = 9/' -e 's/BRAKE_DECEL = 12/BRAKE_DECEL = 9/' /app/kit/baseline-driver.js > /app/output/driver.js
python3 /app/kit/racing.py practice silverstone
