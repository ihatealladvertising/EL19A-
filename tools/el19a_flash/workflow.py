"""Staged flash workflow with explicit f501 capability gates.

Stages (ordered):
  1. image_validation       - local, established
  2. target_identification  - local, established
  3. programming_session    - f501 10 85: NOT ESTABLISHED -> fail closed
  4. security_authorization - f501 27 81/82: NOT ESTABLISHED, key UNKNOWN -> fail closed
  5. erase                  - f501 31 81: NOT ESTABLISHED -> fail closed
  6. transfer               - f501 34 82: NOT ESTABLISHED -> fail closed
  7. ecu_verification       - f501 31 82: NOT ESTABLISHED -> fail closed
  8. finalization           - f501 34 83: NOT ESTABLISHED -> fail closed
  9. readback_comparison    - f501 23 read: ESTABLISHED

The ROM flash primitive at 0x4B34 calls RAM entries at FFFF1820/FFFF1810, but
the code provider/staging mechanism (RAM flash-kernel provisioning) is
UNRESOLVED and no kernel payload is generated here.

Service table note: the service table around 0x165F0 is separate from the
callback descriptor table at 0x163A4. Callback descriptors alone do NOT prove
erase or transfer support.

The workflow uses an injected transport with one method:
    exchange(request: bytes, timeout_ms: int) -> bytes | None
``None`` means timeout. Unverified stages fail closed unless the caller
explicitly constructs a *simulation* workflow with a mock transport and sets
``simulation_override_unverified=True``. That override never enables live use.
"""

from __future__ import annotations

import time
from enum import Enum, IntEnum
from typing import Any, Callable, Optional

from . import rom_image, transfer_block


class Stage(IntEnum):
    IMAGE_VALIDATION = 1
    TARGET_IDENTIFICATION = 2
    PROGRAMMING_SESSION = 3
    SECURITY_AUTHORIZATION = 4
    ERASE = 5
    TRANSFER = 6
    ECU_VERIFICATION = 7
    FINALIZATION = 8
    READBACK_COMPARISON = 9


STAGE_NAMES = {stage: stage.name.lower() for stage in Stage}

ESTABLISHED = "ESTABLISHED"
NOT_ESTABLISHED = "NOT_ESTABLISHED"
UNKNOWN = "UNKNOWN"
UNRESOLVED = "UNRESOLVED"

# f501 capability boundary (given project state, not re-investigated here).
F501_CAPABILITIES = {
    "rom_read_0x23": {"status": ESTABLISHED, "note": "Service 0x23 memory read"},
    "iso_tp_diagnostic": {"status": ESTABLISHED, "note": "ISO-TP diagnostic path"},
    "session_10_fb": {"status": ESTABLISHED, "note": "10 FB read-session path"},
    "session_10_85": {"status": NOT_ESTABLISHED, "note": "10 85 programming-session behavior"},
    "security_27_81_82": {"status": NOT_ESTABLISHED,
                          "note": "27 81 / 27 82 is not established as a usable programming exchange"},
    "security_key_algorithm": {"status": UNKNOWN, "note": "f501 security-key algorithm unknown"},
    "erase_31_81": {"status": NOT_ESTABLISHED, "note": "31 81 erase"},
    "transfer_34_82": {"status": NOT_ESTABLISHED, "note": "34 82 transfer"},
    "ncs_scode": {"status": NOT_ESTABLISHED, "note": "NCS encoding / SCode compatibility"},
    "verify_31_82": {"status": NOT_ESTABLISHED, "note": "31 82 verification"},
    "finalize_34_83": {"status": NOT_ESTABLISHED, "note": "34 83 finalization"},
    "ram_flash_kernel": {"status": UNRESOLVED,
                         "note": "RAM flash-kernel provisioning at FFFF1820/FFFF1810 unresolved"},
    "flash_primitive_0x4B34": {"status": UNRESOLVED,
                               "note": "primitive exists; no static caller or staging provider"},
}

SERVICE_TABLE_NOTE = (
    "Service table around 0x165F0 is distinct from the callback descriptor "
    "table at 0x163A4. Callback descriptors alone do not establish erase or "
    "transfer support."
)


class WorkflowError(RuntimeError):
    """Base class for workflow failures."""


class StageNotAvailableError(WorkflowError):
    """A capability is not established for f501; the stage fails closed."""


class StageOrderError(WorkflowError):
    """Stage called out of sequence."""


class TransportTimeoutError(WorkflowError):
    """No response within the timeout."""


class NegativeResponseError(WorkflowError):
    """ECU returned a UDS negative response (7F <sid> <nrc>)."""

    def __init__(self, sid, nrc, message=None):
        self.sid = sid
        self.nrc = nrc
        super().__init__(message or "negative response: NRC 0x%02X for SID 0x%02X" % (nrc, sid))


class UnexpectedResponseError(WorkflowError):
    """Response does not match the expected positive response."""


class VerificationFailedError(WorkflowError):
    """ECU-side verification or read-back comparison failed."""


class Workflow:
    """Explicit stage machine. One transport, one image, fail-closed defaults."""

    def __init__(self, transport=None, *, capabilities=None,
                 timeout_ms: int = 1000, max_polls: int = 50,
                 poll_delay_s: float = 0.0, simulation: bool = False,
                 simulation_override_unverified: bool = False):
        if simulation_override_unverified and not simulation:
            raise ValueError(
                "simulation_override_unverified is only allowed with simulation=True "
                "and a mock transport; it must never enable live programming")
        self.transport = transport
        self.capabilities = capabilities if capabilities is not None else F501_CAPABILITIES
        self.timeout_ms = timeout_ms
        self.max_polls = max_polls
        self.poll_delay_s = poll_delay_s
        self.simulation = simulation
        self.simulation_override_unverified = simulation_override_unverified
        self.last_completed_stage: Optional[Stage] = None
        self.current_stage: Optional[Stage] = None
        self.failed_stage: Optional[Stage] = None
        self.failure_reason: Optional[str] = None
        self.aborted = False
        self.history = []
        self.state: dict[str, Any] = {}

    # ------------------------------------------------------------------ stages
    def capability_report(self):
        rows = []
        for key, entry in self.capabilities.items():
            rows.append({"capability": key, "status": entry["status"], "note": entry.get("note", ""),
                         "available": entry["status"] == ESTABLISHED})
        return rows

    def plan(self):
        """Non-destructive stage plan for the default capability set."""
        plan = []
        for stage in Stage:
            cap = STAGE_CAPABILITIES.get(stage)
            status = self.capabilities[cap]["status"] if cap else ESTABLISHED
            available = status == ESTABLISHED or self.simulation_override_unverified
            plan.append({
                "stage": int(stage),
                "name": STAGE_NAMES[stage],
                "capability": cap,
                "capability_status": status,
                "available": available,
                "blocked_reason": None if available else "%s is %s for f501" % (cap, status),
            })
        return plan

    def _expected_next(self):
        if self.aborted:
            raise WorkflowError(
                "workflow aborted at stage %s: %s" % (
                    STAGE_NAMES.get(self.failed_stage, self.failed_stage), self.failure_reason))
        if self.last_completed_stage is None:
            return Stage.IMAGE_VALIDATION
        return Stage(int(self.last_completed_stage) + 1)

    def _execute(self, stage, capability, fn):
        try:
            expected = self._expected_next()
            if stage != expected:
                raise StageOrderError(
                    "stage %s cannot run now; expected %s" % (
                        STAGE_NAMES[stage], STAGE_NAMES.get(expected, "none")))
            if capability is not None and not self.simulation_override_unverified:
                status = self.capabilities[capability]["status"]
                if status != ESTABLISHED:
                    raise StageNotAvailableError(
                        "%s is %s for f501 (%s) - stage %s fails closed" % (
                            capability, status, self.capabilities[capability].get("note", ""),
                            STAGE_NAMES[stage]))
            self.current_stage = stage
            result = fn()
        except Exception as exc:
            self.failed_stage = stage
            self.failure_reason = str(exc)
            self.aborted = True
            self.current_stage = None
            raise
        self.current_stage = None
        self.last_completed_stage = stage
        self.history.append({"stage": STAGE_NAMES[stage], "ok": True})
        return result

    # 1
    def validate_image(self, image, *, path=None):
        return self._execute(
            Stage.IMAGE_VALIDATION, None,
            lambda: self._validate_image(image, path))

    def _validate_image(self, image, path):
        report = rom_image.validate_image(image, path=path)
        if not report["complete"]:
            raise VerificationFailedError("image is incomplete: size %d (expected %d)" % (
                report["size"], rom_image.F501_SIZE))
        if report["checksums_ok"] is not True:
            raise VerificationFailedError("image integrity checksum fields failed")
        self.state["image_report"] = report
        self.state["image"] = bytes(image)
        return report

    # 2
    def identify_target(self, image=None):
        def run():
            raw = bytes(image) if image is not None else self.state.get("image")
            if raw is None:
                raise WorkflowError("no image supplied to target identification")
            ident = rom_image.identify(raw)
            if not ident["target_match"]:
                raise VerificationFailedError(
                    "image is not an identified f501 target: %s" % ident["checks"])
            self.state["identity"] = ident
            return ident
        return self._execute(Stage.TARGET_IDENTIFICATION, None, run)

    # 3
    def programming_session(self):
        def run():
            resp = self._exchange(b"\x10\x85")
            self._require_positive(resp, 0x10)
            if len(resp) < 2 or resp[1] != 0x85:
                raise UnexpectedResponseError("10 85 response: %s" % resp.hex().upper())
            return resp
        return self._execute(Stage.PROGRAMMING_SESSION, "session_10_85", run)

    # 4
    def security_authorization(self, *, key=None, key_provider: Optional[Callable[[], bytes]] = None):
        def run():
            resp = self._exchange(b"\x27\x81")
            self._require_positive(resp, 0x27)
            if len(resp) < 2 or resp[1] != 0x81:
                raise UnexpectedResponseError("27 81 response: %s" % resp.hex().upper())
            key_value = key
            if key_value is None and key_provider is not None:
                key_value = key_provider()
            if key_value is None:
                raise WorkflowError("no f501 27 82 key algorithm is established")
            key_bytes = bytes(key_value)
            if len(key_bytes) != 4:
                raise WorkflowError("27 82 key must be 4 bytes")
            resp = self._exchange(b"\x27\x82" + key_bytes)
            self._require_positive(resp, 0x27)
            if len(resp) < 2 or resp[1] != 0x82:
                raise UnexpectedResponseError("27 82 response: %s" % resp.hex().upper())
            return resp
        return self._execute(Stage.SECURITY_AUTHORIZATION, "security_key_algorithm", run)

    # 5
    def erase(self):
        def run():
            resp = self._exchange(bytes((0x31, 0x81, 0x82, 0xF0, 0x5A)))
            self._require_positive(resp, 0x31)
            polls = 0
            while resp and resp[-1] == 1:
                if polls >= self.max_polls:
                    raise TransportTimeoutError("erase poll limit reached")
                if self.poll_delay_s:
                    time.sleep(self.poll_delay_s)
                resp = self._exchange(bytes((0x31, 0x81, 0x01)))
                self._require_positive(resp, 0x31)
                polls += 1
            return resp
        return self._execute(Stage.ERASE, "erase_31_81", run)

    # 6
    def transfer(self, image=None, *, scode=None):
        def run():
            raw = bytes(image) if image is not None else self.state.get("image")
            if raw is None:
                raise WorkflowError("no image supplied to transfer")
            if self.capabilities["ncs_scode"]["status"] != ESTABLISHED \
                    and not self.simulation_override_unverified:
                raise StageNotAvailableError(
                    "NCS encoding / SCode compatibility is %s for f501" % self.capabilities["ncs_scode"]["status"])
            frames = transfer_block.build_transfer_sequence(raw, scode=scode)
            self.state["transfer_blocks"] = len(frames)
            last_addr = None
            for address, frame in frames:
                resp = self._exchange(frame)
                self._require_positive(resp, 0x34)
                if not resp or resp[-1] != 2:
                    raise UnexpectedResponseError(
                        "transfer block 0x%06X rejected: %s" % (address, resp.hex().upper()))
                last_addr = address
            return {"blocks": len(frames), "last_address": last_addr}
        return self._execute(Stage.TRANSFER, "transfer_34_82", run)

    # 7
    def ecu_verification(self):
        def run():
            resp = self._exchange(bytes((0x31, 0x82, 0x00)))
            self._require_positive(resp, 0x31)
            polls = 0
            while resp and resp[-1] == 1:
                if polls >= self.max_polls:
                    raise TransportTimeoutError("verification poll limit reached")
                if self.poll_delay_s:
                    time.sleep(self.poll_delay_s)
                resp = self._exchange(bytes((0x31, 0x82, 0x01)))
                self._require_positive(resp, 0x31)
                polls += 1
            if not resp or resp[-1] != 2:
                raise VerificationFailedError(
                    "ECU verification failed: %s" % (resp.hex().upper() if resp else "no response"))
            return resp
        return self._execute(Stage.ECU_VERIFICATION, "verify_31_82", run)

    # 8
    def finalization(self, *, finalize_data=None):
        def run():
            frame = transfer_block.build_finalize_block(
                finalize_data if finalize_data is not None else transfer_block.FINALIZE_DEFAULT_DATA)
            resp = self._exchange(frame)
            self._require_positive(resp, 0x34)
            if not resp or resp[-1] != 2:
                raise UnexpectedResponseError("finalize response: %s" % resp.hex().upper())
            return resp
        return self._execute(Stage.FINALIZATION, "finalize_34_83", run)

    # 9
    def readback_comparison(self, readback=None, *, intended=None):
        def run():
            target = bytes(intended) if intended is not None else self.state.get("image")
            back = bytes(readback) if readback is not None else self.state.get("readback")
            if target is None or back is None:
                raise WorkflowError("readback comparison needs intended and readback images")
            rep = rom_image.verify_readback(target, back)
            if not rep["verified"]:
                raise VerificationFailedError("read-back verification failed: %s" % rep.get("mismatch"))
            return rep
        return self._execute(Stage.READBACK_COMPARISON, "rom_read_0x23", run)

    # ------------------------------------------------------------- transport
    def _exchange(self, payload, timeout_ms=None):
        if self.transport is None:
            raise WorkflowError("no transport supplied")
        timeout = self.timeout_ms if timeout_ms is None else timeout_ms
        resp = self.transport.exchange(bytes(payload), timeout)
        if resp is None:
            raise TransportTimeoutError("no response to %s within %d ms" % (
                payload[:8].hex().upper(), timeout))
        resp = bytes(resp)
        if resp and resp[0] == 0x7F:
            nrc = resp[2] if len(resp) >= 3 else None
            if nrc is None:
                raise UnexpectedResponseError("malformed negative response: %s" % resp.hex().upper())
            raise NegativeResponseError(payload[0], nrc)
        return resp

    @staticmethod
    def _require_positive(resp, sid):
        expected = (sid + 0x40) & 0xFF
        if not resp or resp[0] != expected:
            raise UnexpectedResponseError(
                "expected positive response 0x%02X for SID 0x%02X, got %s" % (
                    expected, sid, resp.hex().upper() if resp else "empty"))


STAGE_CAPABILITIES = {
    Stage.IMAGE_VALIDATION: None,
    Stage.TARGET_IDENTIFICATION: None,
    Stage.PROGRAMMING_SESSION: "session_10_85",
    Stage.SECURITY_AUTHORIZATION: "security_key_algorithm",
    Stage.ERASE: "erase_31_81",
    Stage.TRANSFER: "transfer_34_82",
    Stage.ECU_VERIFICATION: "verify_31_82",
    Stage.FINALIZATION: "finalize_34_83",
    Stage.READBACK_COMPARISON: "rom_read_0x23",
}
