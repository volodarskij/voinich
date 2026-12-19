"""Run all eight code cells in a fresh local Jupyter kernel, including training."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import nbformat
from nbclient import NotebookClient
from make_notebook import NAME, HERE

with TemporaryDirectory() as d:
    doc = nbformat.read(HERE/NAME, as_version=4)
    nbformat.validate(doc)
    client = NotebookClient(doc, timeout=180, kernel_name='python3', resources={'metadata':{'path':d}})
    client.execute()
    assert len([c for c in doc.cells if c.cell_type=='code' and c.execution_count])==8
    for cell in doc.cells:
        for output in cell.get('outputs',[]):
            if output.output_type=='stream':
                print(output.text[:1250])
    result = next(Path(d).glob('voynich28*/summary.json'))
    rows = json.loads(result.read_text())
    assert len(rows)==6 and all(0<=r['accuracy']<=100 for r in rows)
    assert len(list(result.parent.glob('*.pt')))==4 and len(list(Path(d).glob('*.zip')))==1
    (HERE/'smoke_cpu.json').write_bytes(result.read_bytes())
