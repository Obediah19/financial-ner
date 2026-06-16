import glob
import json
import time
import subprocess
import sys
from pathlib import Path
from validate_dataset import validate

def test_generators():
    src_dir = Path(__file__).resolve().parent
    base_dir = src_dir.parent
    reports_dir = base_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    generator_files = sorted(glob.glob(str(src_dir / "generate_*.py")))
    health_results = []

    print(f"Found {len(generator_files)} generator scripts in {src_dir}")

    # Map scripts to their expected outputs if they succeed
    script_outputs = {
        "generate_axis_004_dataset.py": "../processed/spacy_training_axis_004.json",
        "generate_icici_001_dataset.py": "../processed/spacy_training_icici_001.json",
        "generate_icici_001_v2.py": "../processed/spacy_training_icici_001_v2.json",
        "generate_icici_002_dataset.py": "../processed/spacy_training_icici_002.json",
        "generate_icici_003_dataset.py": "../processed/spacy_training_icici_003.json",
        "generate_icici_004_dataset.py": "../processed/spacy_training_icici_004.json",
    }

    for script_path in generator_files:
        script_name = Path(script_path).name
        print(f"Executing {script_name}...")

        start_time = time.time()
        # Run script in subprocess safely
        res = subprocess.run(
            [sys.executable, script_name],
            cwd=str(src_dir),
            capture_output=True,
            text=True,
            encoding="utf-8"
        )
        elapsed_time = time.time() - start_time

        examples_gen = 0
        validation_status = "N/A"
        exception_info = "None"

        if res.returncode != 0:
            validation_status = "FAILED"
            exception_info = res.stderr.strip()
        else:
            # Check output if mapped
            if script_name in script_outputs:
                output_rel = script_outputs[script_name]
                output_abs = src_dir / output_rel
                if output_abs.exists():
                    try:
                        with open(output_abs, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        examples_gen = len(data)
                        
                        # Run validation
                        pdf_key = script_name.replace("generate_", "").replace("_dataset", "").replace(".py", "").upper()
                        # We use validate_dataset.py's validate function
                        is_valid = validate(output_abs, pdf_key, reports_dir)
                        validation_status = "PASSED" if is_valid else "INVALID"
                    except Exception as e:
                        validation_status = "ERROR"
                        exception_info = str(e)
                else:
                    validation_status = "NO_OUTPUT"
            else:
                validation_status = "SKIPPED_VAL"

        health_results.append({
            "name": script_name,
            "runtime": f"{elapsed_time:.2f}s",
            "examples": examples_gen,
            "validation": validation_status,
            "exception": exception_info.splitlines()[0] if exception_info and exception_info != "None" else "None"
        })

    # Generate reports/generator_health_report.txt
    health_report_path = reports_dir / "generator_health_report.txt"
    with open(health_report_path, "w", encoding="utf-8") as hf:
        hf.write("Generator Health Report\n")
        hf.write("="*80 + "\n")
        hf.write(f"{'Generator Name':40s} | {'Runtime':10s} | {'Examples':10s} | {'Validation':10s} | {'Exceptions':10s}\n")
        hf.write("-"*80 + "\n")
        for res in health_results:
            hf.write(f"{res['name']:40s} | {res['runtime']:10s} | {str(res['examples']):10s} | {res['validation']:10s} | {res['exception'][:20]:10s}\n")
            
    print(f"Generator health report saved to {health_report_path}")

if __name__ == "__main__":
    test_generators()
