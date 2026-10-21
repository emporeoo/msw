"""Reuse the accepted installed-image gate and read-only arm64-final exporter."""
import sys
from phase import PHASE,ROOT,load

if __name__=='__main__':
    exporter=load('k0_native_exporter',ROOT/'analysis/phase7j0-native-movement/export_native_sight.py')
    exporter.PHASE=PHASE
    exporter.PRIVATE=PHASE/'private/native'
    exporter.PRIVATE.mkdir(exist_ok=True,parents=True)
    exporter.main()
