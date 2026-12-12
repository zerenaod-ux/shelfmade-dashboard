"""Which Modal GPUs work on this account without a card? Prints one line per GPU."""
import modal
app = modal.App('gpu-probe')
@app.function(gpu='T4', timeout=120)
def t4(): import subprocess; return subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True).stdout
@app.function(gpu='A10G', timeout=120)
def a10(): import subprocess; return subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True).stdout
