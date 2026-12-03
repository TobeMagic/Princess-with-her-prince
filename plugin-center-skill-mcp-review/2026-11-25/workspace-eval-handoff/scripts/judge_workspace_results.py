#!/usr/bin/env python3
"""Compatibility wrapper. New reports MUST use turn-isolated thread history."""
import os,runpy,sys
from pathlib import Path
script=Path(__file__).with_name('judge_turn_isolated.py')
if not os.environ.get('EVAL_HISTORY_JSON'):
 print('EVAL_HISTORY_JSON is required; run scripts/capture_thread_history_generic.cjs first',file=sys.stderr)
 sys.exit(2)
runpy.run_path(str(script),run_name='__main__')
