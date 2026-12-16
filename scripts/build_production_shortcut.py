"""Build the importable Mac Shortcut on macOS using Apple's signing tool."""
from pathlib import Path
import plistlib
import subprocess
import tempfile

here = Path(__file__).resolve().parent
target = here.parent / 'app/static/assets/shortcuts/TLC Open Production File.shortcut'
source = here / 'production-opener.applescript'
workflow = {
    'WFWorkflowName': target.stem,
    'WFWorkflowIcon': {'WFWorkflowIconStartColor': 4292093695, 'WFWorkflowIconGlyphNumber': 59511},
    'WFWorkflowInputContentItemClasses': ['WFStringContentItem'],
    'WFWorkflowHasShortcutInputVariables': True,
    'WFWorkflowTypes': [],
    'WFWorkflowActions': [{
        'WFWorkflowActionIdentifier': 'is.workflow.actions.runapplescript',
        'WFWorkflowActionParameters': {
            'Script': source.read_text(),
            'Input': {'WFSerializationType': 'WFTextTokenAttachment', 'Value': {'Type': 'ExtensionInput'}},
        },
    }],
}

if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir="/private/tmp") as folder:
        subprocess.run(['osacompile', '-o', Path(folder) / 'check.scpt', source], check=True)
        unsigned = Path(folder) / "source.shortcut"
        signed = Path(folder) / "signed.shortcut"
        unsigned.write_bytes(plistlib.dumps(workflow, fmt=plistlib.FMT_BINARY))
        subprocess.run(['shortcuts', 'sign', '--mode', 'anyone', '--input', unsigned,
                        '--output', signed], check=True)
        target.write_bytes(signed.read_bytes())
