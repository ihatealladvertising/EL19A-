import csv
import json
from pathlib import Path
import tempfile
import unittest

from lib.romtool.dtc_endpoint_tracer import (
    DtcEndpointTraceError,
    ENDPOINT_TSV_COLUMNS,
    PATH_TSV_COLUMNS,
    run_dtc_endpoint_trace,
    write_wo90354_outputs,
)


ROOT = Path(__file__).resolve().parents[1]
ROM_PATH = ROOT / "VERSA f501.bin"
INDEX_DIR = ROOT / "INDEX"
CONTROL_DIR = ROOT / "CONTROL"
EVIDENCE_DIR = ROOT / "EVIDENCE"


class DtcEndpointTracerTests(unittest.TestCase):
    def test_fail_closed_on_missing_or_mismatched_rom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_rom = Path(tmp) / "bad.bin"
            bad_rom.write_bytes(b"\x00" * 1024)
            with self.assertRaises(DtcEndpointTraceError):
                run_dtc_endpoint_trace(rom_path=bad_rom, index_dir=INDEX_DIR)
            with self.assertRaises(DtcEndpointTraceError):
                run_dtc_endpoint_trace(rom_path=Path(tmp) / "missing.bin", index_dir=INDEX_DIR)

    def test_fail_closed_on_corrupted_rom_operand_byte(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Even with valid SHA bypass not allowed, corrupted image fails SHA check immediately
            rom_copy = Path(tmp) / "VERSA f501.bin"
            data = bytearray(ROM_PATH.read_bytes())
            data[0x09266] = 0x00
            data[0x09267] = 0x00
            rom_copy.write_bytes(bytes(data))
            with self.assertRaises(DtcEndpointTraceError):
                run_dtc_endpoint_trace(rom_path=rom_copy, index_dir=INDEX_DIR)

    def test_pinned_el19a_trace_meets_wo90354_acceptance(self) -> None:
        bundle = run_dtc_endpoint_trace(
            rom_path=ROM_PATH,
            index_dir=INDEX_DIR,
            control_dir=CONTROL_DIR,
            evidence_dir=EVIDENCE_DIR,
            write_outputs=False,
        )
        summary = bundle["summary"]
        self.assertGreaterEqual(summary["monitor_family_count"], 5)
        self.assertIn("EVAP", summary["monitor_families"])
        self.assertIn("MAF_AIR_METERING", summary["monitor_families"])
        self.assertIn("FUEL_TRIM_CONTROL", summary["monitor_families"])
        self.assertIn("IGNITION_MISFIRE", summary["monitor_families"])
        self.assertIn("COOLANT_TEMP_PLAUSIBILITY", summary["monitor_families"])

        by_id = {r["endpoint_id"]: r for r in bundle["endpoint_rows"]}
        # Pilot P0456 0x9266 correction verified live (U16_BE 0x00C8 = 200)
        self.assertEqual(by_id["EP_P0456_0x9266"]["decoded_int"], "200")
        self.assertEqual(by_id["EP_P0456_0x9266"]["raw_bytes_hex"], "00C8")
        # Separate 0xA46A0..0xA4746 arm isolated to P0455 slot 40
        self.assertEqual(by_id["EP_P0455_ARM_0x9352"]["population_class"], "NEGATIVE_CONTROL")
        self.assertEqual(by_id["EP_P0455_ARM_0x9352"]["slot_idx"], "40")
        # Pilot P0101 + explicit 0x92CA negative control
        self.assertEqual(by_id["EP_P0101_0x08307"]["slot_idx"], "132")
        self.assertEqual(by_id["EP_P0101_0x08307"]["decoded_int"], "179")
        self.assertEqual(by_id["EP_NEG_0x92CA_CTL"]["population_class"], "NEGATIVE_CONTROL")
        self.assertEqual(by_id["EP_NEG_0x92CA_CTL"]["decoded_int"], "2000")

        # All 3 priority destinations verified
        paths = {p["destination_domain"]: p for p in bundle["signal_actuator_paths"]}
        self.assertEqual(
            set(paths.keys()),
            {"MAF_INPUT_AND_AIRFLOW", "INJECTOR_FUEL_DELIVERY", "IGNITION_COIL_COMMAND"},
        )
        self.assertEqual(paths["MAF_INPUT_AND_AIRFLOW"]["endpoint_grade"], "MAF_SIGNAL_CONSUMER_VERIFIED")
        self.assertEqual(paths["INJECTOR_FUEL_DELIVERY"]["endpoint_grade"], "INJECTOR_COMMAND_ENDPOINT_VERIFIED")
        self.assertEqual(paths["IGNITION_COIL_COMMAND"]["endpoint_grade"], "IGNITION_COIL_COMMAND_ENDPOINT_VERIFIED")

        # Shared helper convergence distinguishes diagnostic vs non-diagnostic callers
        helpers = {h["helper_name"]: h for h in bundle["shared_helper_convergence"]}
        self.assertGreater(helpers["sub_22E7C"]["diagnostic_ref_count"], 0)
        self.assertGreater(helpers["sub_22E7C"]["non_diagnostic_control_ref_count"], 0)
        self.assertGreater(helpers["sub_71F74"]["total_rom_refs"], 200)

        # Deterministic serialization into temp dirs yields identical hashes
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            out1 = write_wo90354_outputs(bundle, d1)
            out2 = write_wo90354_outputs(bundle, d2)
            for k in out1:
                self.assertEqual(out1[k]["sha256"], out2[k]["sha256"])

            with open(out1["tsv"]["path"], "r", encoding="utf-8") as f:
                cols = next(csv.reader(f, delimiter="\t"))
                self.assertEqual(cols, ENDPOINT_TSV_COLUMNS)
            with open(out1["paths_tsv"]["path"], "r", encoding="utf-8") as f:
                cols = next(csv.reader(f, delimiter="\t"))
                self.assertEqual(cols, PATH_TSV_COLUMNS)
            payload = json.loads(Path(out1["json"]["path"]).read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["non_calibration_policy"], "RESEARCH_EVIDENCE_ONLY_DO_NOT_PROMOTE_TO_XML")


if __name__ == "__main__":
    unittest.main()
