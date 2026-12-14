#!/usr/bin/env python3
"""Host tests of the battery manager codec, refresh cycle, AC sync/debounce, health metadata and charge limit."""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'kits/sheng' if (ROOT / 'kits/sheng').is_dir() else ROOT / 'package'

REQUIRED_BATTERY_TOKENS = (
    'sheng_battmgr_ac_debounce',
    'SHENG_PM_BIT_AC_CONNECTED',
    'sheng_power_policy_set_ac',
    'sheng_battery_ac_connected',
    'sheng_power_read_charge_limit',
    'sheng_battmgr_set_charge_limit(&bm, limit)',
    'void sheng_battery_charge_limit_refresh(void)',
    'bm.suspend_in_flight >= 0',
    'setAtWarnLevel(',
    'setAdapterInfo(',
    'setSerial(',
    'kIOPMPSBatteryHealthKey',
    '"PermanentFailureStatus"',
    '"MaximumCapacityPercent"',
    '"BatteryData"',
)

battery_src = (PACKAGE / 'ShengBattery.cpp').read_text()
missing = [tok for tok in REQUIRED_BATTERY_TOKENS if tok not in battery_src]
if missing:
    raise SystemExit(f'FAIL battery contract: missing {missing} in ShengBattery.cpp')

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'battmgr-host'
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O1', '-g', '-fsanitize=address,undefined',
                    str(PACKAGE / 'tests/battmgr_host.c'), str(PACKAGE / 'ShengBattmgr.c'), '-o', str(exe)], check=True)
    out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout.strip()
print(f'{out} (+ {len(REQUIRED_BATTERY_TOKENS)} ShengBattery.cpp contract checks)')
sys.exit(0 if out.startswith('PASS') else 1)
