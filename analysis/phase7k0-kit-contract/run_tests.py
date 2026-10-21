"""Latest full runner: preserved 7J-2 suite plus phase-local research-tool checks."""
import argparse
from datetime import datetime,timezone
import json
import re
import subprocess
import sys
import unittest
from phase import PHASE,ROOT,J2,sha,git


def main():
    parser=argparse.ArgumentParser();parser.add_argument('label');args=parser.parse_args()
    assert re.fullmatch('[a-z0-9-]+',args.label)
    target=PHASE/('tests-'+args.label+'.json');assert not target.exists(),'fresh label required'
    pins=json.loads((PHASE/'tooling_pins.json').read_text())
    for name,h in pins['historical_test_sources'].items():assert sha(ROOT/name)==h,name
    for name,h in pins['phase_tools'].items():assert sha(PHASE/name)==h,name
    assert git('rev-parse','HEAD')==pins['baseline_head']
    label='k0-'+args.label
    # Historical approval JSON contains a CP1252 section sign and uses locale reads.
    inherited=subprocess.run([sys.executable,'-X','utf8=0',str(PHASE/'phase.py'),'baseline',label],cwd=ROOT)
    prior=json.loads((J2/('tests-'+label+'.json')).read_text())
    log=PHASE/'private'/('tools-'+args.label+'.txt')
    assert not log.exists()
    sys.path.insert(0,str(ROOT))
    import test_tooling
    with log.open('x',encoding='utf-8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_tooling))
    for name,h in pins['historical_test_sources'].items():assert sha(ROOT/name)==h,name
    tool_pass=result.wasSuccessful() and not result.skipped and not result.expectedFailures
    out=dict(phase='7K-0',label=args.label,timestamp_utc=datetime.now(timezone.utc).isoformat(),
        tests_run=prior['tests_run']+result.testsRun,successful_tests=prior['successful_tests']+result.testsRun-len(result.errors)-len(result.failures),
        inherited_tests=prior['tests_run'],tool_tests=result.testsRun,passed=inherited.returncode==0 and prior['passed'] and tool_pass,
        failures=prior['failures']+[t.id() for t,_ in result.failures],errors=prior['errors']+[t.id() for t,_ in result.errors],
        skipped=prior['skipped']+[t.id() for t,_ in result.skipped],expected_failures=prior['expected_failures'],
        unexpected_successes=prior['unexpected_successes']+[t.id() for t in result.unexpectedSuccesses],
        inherited_record=(J2/('tests-'+label+'.json')).relative_to(ROOT).as_posix(),inherited_sha256=sha(J2/('tests-'+label+'.json')),
        tooling_pins_sha256=sha(PHASE/'tooling_pins.json'),historical_test_sources=len(pins['historical_test_sources']),new_supersessions=0)
    target.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2));return 0 if out['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
