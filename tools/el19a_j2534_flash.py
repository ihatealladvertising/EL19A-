#!/usr/bin/env python3
"""EL19A J2534 flash-write script: security access (step 3) and transfer (step 5).

Scope (offline only, no J2534 device glue):
  * 0x27 01/02 security access: seed -> sub_31382 key -> 27 02 key frame.
  * Transfer frames: 34 80 RAM write, 36 block transfer (32 B, key 0x685BFBBA),
    37 expected word, BF 01 arm, 34 83 finalize.
  * Hard stop rules: no retry after a bad key (two failures -> NRC 0x36 and
    state 7 hard halt sub_31354), stop on any negative response, stop on
    out-of-range writes or index errors.

Static basis (VERSA f501.bin; see EVIDENCE/EL19A_PROGRAMMING_CHAIN_PLAN.md):
  sub_2FC6C   0x27/01 builds seed at FFFF8448, 0x27/02 compares the 4 key bytes
              at FFFF8005..08; fail increments U32[FFFF844C]; >= 2 -> NRC 0x36.
  sub_31382   key = NcsCoDec.encode(seed, 0xC6E19CF0).
  sub_1C5C    34 80 d2 d1 d0 len payload; dest>=FFFF8500, dest+len<=FFFFBD00,
              len<=255; CRC16 check residue 0xF0B8 (sub_15CC at 0x1CB8);
              byte[FFFF83AD] bit 3 must be set (else NRC 0x33); sub_33FE()==0x40
              gate in sub_1D64.
  sub_30B2C   34 80 in state 2: sets FFFF8444 bit 0x80, state 3, replies 74 80,
              calls sub_31070; gates U16[FFFFB36E]==U16[0x94C6] and
              U8[FFFF1D48]==0, else NRC 0x78.
  sub_30D04   36: 2-byte index at FFFF8005..06, encoded 32 B block at
              FFFF8008..8027; sequential index rule (duplicate ack 76, else
              NRC 0x36); state-5 path loc_2CC1C also gates on U8[FFFF82E1]
              bit 4 and U8[FFFF8230] > 0x3E (else NRC 0x22).
  sub_30DAC   37: stores expected word FFFF8005..06 at FFFF8454, sets state 4.
  sub_30E6C   BF 00 -> FF 00; BF 01 -> state 5, FF 01 (state 4 only).
  loc_30C08   34 83: checks FFFF99F1 bit 7 busy, FFFF8602+0xB bit 0x20, gate
              checks. Live handler and reachability remain UNESTABLISHED.
  Unestablished stages 10 85, 31 81, 31 82 and live 34 83 are BLOCKED here.

Frame notes NOT yet proven by static analysis (confirm on bench):
  * 0x36/0x37 request byte at FFFF8004 (subfunction) and the byte at FFFF8007
    between index and encoded block are placeholders (0x00).
  * CRC16 placement and byte order on the physical frame (modeled here as
    ~CRC16 little-endian appended to every frame; --no-crc disables it).
"""

import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import el19a_security_bypass as sb  # noqa: E402

MAX_KEY_FAILS = 2

NRC_NAMES = {
    0x11: "serviceNotSupported",
    0x12: "subFunctionNotSupported",
    0x13: "incorrectMessageLengthOrInvalidFormat",
    0x22: "conditionsNotCorrect",
    0x33: "securityAccessDenied",
    0x35: "invalidKey",
    0x36: "exceedNumberOfAttempts",
    0x78: "requestCorrectlyReceived-ResponsePending",
    0x91: "transferDataSuspended",
}


class StopCondition(Exception):
    """Hard stop: do not continue the flash sequence."""


# ----------------------------------------------------------------------------
# Frames
# ----------------------------------------------------------------------------
def crc16_append(frame):
    """Append ~CRC16 as 2 little-endian bytes so the residue is 0xF0B8."""
    crc = sb.nis_crc16(frame)
    return bytes(frame) + struct.pack("<H", (~crc) & 0xFFFF)


def frame_27_01():
    return b"\x27\x01"


def frame_27_02(key_bytes):
    if len(key_bytes) != 4:
        raise ValueError("0x27/02 key must be 4 bytes")
    return b"\x27\x02" + bytes(key_bytes)


def parse_seed_response(resp):
    """Parse 67 01 <seed4>. Raise StopCondition on NRC or bad shape."""
    if not resp:
        raise StopCondition("no response to 27 01")
    if resp[0] == 0x7F:
        nrc = resp[2] if len(resp) >= 3 else None
        raise StopCondition("27 01 negative response NRC %s" % _nrc_text(nrc))
    if len(resp) < 6 or resp[0] != 0x67 or resp[1] != 0x01:
        raise StopCondition("27 01 unexpected response %s" % resp.hex().upper())
    return struct.unpack(">I", resp[2:6])[0]


def frame_34_80(dest, data):
    return sb.build_34_80_frame(dest, data)


def frame_34_83():
    return b"\x34\x83"


def frame_36(index, block32, sub_byte=0x00, pad_byte=0x00):
    if not (0 <= index <= 0xFFFF):
        raise ValueError("0x36 index must be 16-bit")
    if len(block32) != 32:
        raise ValueError("0x36 block must be 32 bytes")
    return bytes((0x36, sub_byte)) + struct.pack(">H", index) + bytes((pad_byte,)) + bytes(block32)


def frame_37(expected_word, sub_byte=0x00):
    if not (0 <= expected_word <= 0xFFFF):
        raise ValueError("0x37 expected word must be 16-bit")
    return bytes((0x37, sub_byte)) + struct.pack(">H", expected_word)


def frame_bf(subfunction):
    if subfunction not in (0, 1):
        raise ValueError("BF subfunction must be 0 or 1")
    return bytes((0xBF, subfunction))


# ----------------------------------------------------------------------------
# Stop-rule checks
# ----------------------------------------------------------------------------
def _nrc_text(nrc):
    if nrc is None:
        return "(none)"
    return "0x%02X (%s)" % (nrc, NRC_NAMES.get(nrc, "unknown"))


def check_response(step_name, resp):
    """Validate one response. Raise StopCondition on any negative response."""
    if not resp:
        raise StopCondition("%s: no response (timeout)" % step_name)
    if resp[0] == 0x7F:
        nrc = resp[2] if len(resp) >= 3 else None
        if nrc == 0x36:
            raise StopCondition("%s: NRC 0x36 exceedNumberOfAttempts - state 7 "
                                "hard halt (sub_31354) risk, STOP" % step_name)
        raise StopCondition("%s: negative response NRC %s" % (step_name, _nrc_text(nrc)))


# ----------------------------------------------------------------------------
# Offline simulated ECU (per ROM rules; not ECU behavior)
# ----------------------------------------------------------------------------
class SimulatedEcu:
    """State model for dry-run checks: states 0..5, flags, key, block index."""

    def __init__(self, seed):
        self.seed = seed & 0xFFFFFFFF
        self.expected_key = sb.key_for_seed(self.seed)[0]
        self.key_fails = 0
        self.diag_state = 0        # U32[FFFF8440]
        self.flag_8444 = 0         # byte[FFFF8444]
        self.flag_8445 = 0         # byte[FFFF8445]
        self.block_count = 0       # U16[FFFF844E] last accepted block index
        self.expected_word = None  # U16[FFFF8454]
        self.armed = False
        self.halt = False
        self.gates_ok = True       # U16[FFFFB36E]/U8[FFFF1D48], bench-unknown
        self.busy = False          # U8[FFFF99F1] bit7
        self.writes = []           # (dest, bytes)

    def _nrc(self, sid, nrc):
        return bytes((0x7F, sid, nrc))

    def send(self, frame):
        if self.halt:
            raise StopCondition("simulated ECU is halted (state 7)")
        if not frame:
            return b""
        sid = frame[0]
        if sid == 0x27:
            return self._sid27(frame)
        if sid == 0x34:
            return self._sid34(frame)
        if sid == 0x36:
            return self._sid36(frame)
        if sid == 0x37:
            return self._sid37(frame)
        if sid == 0xBF:
            return self._sidbf(frame)
        if sid == 0x10:
            # sub_2FE6C accepts only 10/11/FE; 0x85 is UNESTABLISHED
            if len(frame) >= 2 and frame[1] == 0x85:
                return self._nrc(0x10, 0x12)
            return self._nrc(0x10, 0x12)
        if sid == 0x31:
            # no erase routine (31 81) or verify handler (31 82)
            return self._nrc(0x31, 0x12)
        return self._nrc(sid, 0x11)

    def _sid27(self, frame):
        if len(frame) < 2:
            return self._nrc(0x27, 0x13)
        sub = frame[1]
        if self.key_fails >= MAX_KEY_FAILS:
            return self._nrc(0x27, 0x36)
        if sub == 0x01:
            self.diag_state = 1
            return b"\x67\x01" + struct.pack(">I", self.seed)
        if sub == 0x02:
            if self.diag_state == 2:
                return b"\x67\x02"
            if self.diag_state != 1:
                return self._nrc(0x27, 0x22)
            if len(frame) != 6:
                return self._nrc(0x27, 0x13)
            key = struct.unpack(">I", frame[2:6])[0]
            if key == self.expected_key:
                self.diag_state = 2
                return b"\x67\x02"
            self.key_fails += 1
            self.diag_state = 0
            if self.key_fails >= MAX_KEY_FAILS:
                self.halt = True  # state 7 -> sub_31354
                return self._nrc(0x27, 0x36)
            return self._nrc(0x27, 0x35)
        return self._nrc(0x27, 0x12)

    def _sid34(self, frame):
        if len(frame) < 2:
            return self._nrc(0x34, 0x13)
        sub = frame[1]
        if sub == 0x83:
            if self.busy:
                return self._nrc(0x34, 0x21)
            # handler exists (loc_30C08) but live use is not proven
            return b"\x74\x83"
        if sub != 0x80:
            return self._nrc(0x34, 0x12)
        # sub_30B2C main path
        if self.diag_state not in (2, 3):
            return self._nrc(0x34, 0x12)
        if len(frame) < 6:
            return self._nrc(0x34, 0x13)
        if self.diag_state == 2:
            if not self.gates_ok:
                return self._nrc(0x34, 0x78)
            self.flag_8444 |= 0x80
            self.diag_state = 3
            self.block_count = 0
            self.expected_word = None
        dest = 0xFF000000 | (frame[2] << 16) | (frame[3] << 8) | frame[4]
        ln = frame[5]
        data = frame[6:6 + ln]
        if len(data) != ln:
            return self._nrc(0x34, 0x13)
        if dest < sb.WRITE_RAM_LO or dest + ln > sb.WRITE_RAM_HI:
            return self._nrc(0x34, 0x31)
        self.writes.append((dest, data))
        return b"\x74\x80"

    def _sid36(self, frame):
        if self.diag_state != 3:
            return self._nrc(0x36, 0x22)
        if len(frame) < 37:
            return self._nrc(0x36, 0x13)
        idx = struct.unpack(">H", frame[2:4])[0]
        last = self.block_count  # U16[FFFF844E] = last accepted index
        if idx != 0 and idx == last:
            return bytes((0x76,)) + struct.pack(">H", idx)  # duplicate ack
        if not ((last == 0 and idx == 0) or idx == last + 1):
            return self._nrc(0x36, 0x36)
        block = frame[5:37]
        if sb.fw_sub_313D4(block) != sb.nis_decode(block, sb.STUB_KEY):
            return self._nrc(0x36, 0x72)
        self.block_count = idx
        return bytes((0x76,)) + struct.pack(">H", idx)

    def _sid37(self, frame):
        if self.diag_state != 3:
            return self._nrc(0x37, 0x22)
        if len(frame) < 4:
            return self._nrc(0x37, 0x13)
        if self.flag_8444 & 0x02:
            return self._nrc(0x37, 0x78)
        self.expected_word = struct.unpack(">H", frame[2:4])[0]
        self.flag_8445 &= ~0x01
        self.flag_8444 |= 0x02
        self.diag_state = 4
        return b"\x77"

    def _sidbf(self, frame):
        if self.diag_state != 4:
            return self._nrc(0xBF, 0x12)
        if len(frame) < 2:
            return self._nrc(0xBF, 0x13)
        if frame[1] == 0x00:
            return b"\xFF\x00"
        if frame[1] == 0x01:
            self.diag_state = 5
            return b"\xFF\x01"
        return self._nrc(0xBF, 0x12)


# ----------------------------------------------------------------------------
# Plan builder
# ----------------------------------------------------------------------------
def build_plan(seed, payload, mode="34-80", dest=None, kernel=None,
               expected_word=None, finalize=False, include_unestablished=False):
    """Return (steps, blocked). steps: list of dicts with name/frame/expect."""
    steps = []
    blocked = []

    key, kb = sb.key_for_seed(seed)
    steps.append({
        "name": "27 01 request seed",
        "frame": frame_27_01(),
        "expect": "67 01 <seed4>",
        "resp": lambda r: ("67 01 %08X" % parse_seed_response(r)),
    })
    steps.append({
        "name": "27 02 send key (%08X)" % key,
        "frame": frame_27_02(kb),
        "expect": "67 02",
    })

    dest = sb.WRITE_RAM_LO if dest is None else dest
    if kernel is not None:
        for i, fr in enumerate(sb.build_34_80_frames(dest, kernel, chunk=32)):
            steps.append({
                "name": "34 80 kernel write +0x%X (%d B)" % (i * 32, min(32, len(kernel) - i * 32)),
                "frame": fr,
                "expect": "74 80",
            })
        dest_after_kernel = dest + len(kernel)
    else:
        dest_after_kernel = dest

    if mode in ("34-80", "both"):
        if not payload:
            raise ValueError("payload is empty")
        # If the kernel already moved state 2 -> 3, further 34 80 frames stay in state 3.
        frames = sb.build_34_80_frames(dest if kernel is None else dest_after_kernel, payload, chunk=32)
        for i, fr in enumerate(frames):
            steps.append({
                "name": "34 80 data write +0x%X" % (i * 32),
                "frame": fr,
                "expect": "74 80",
            })

    if mode in ("36", "36-trigger"):
        if kernel is None and mode == "36":
            # state 2 -> 3 needs one 34 80 frame; zero-length write is the minimal form.
            steps.append({
                "name": "34 80 state 2 -> 3 trigger (0 bytes)",
                "frame": frame_34_80(sb.WRITE_RAM_LO, b""),
                "expect": "74 80",
            })
        if mode == "36":
            if len(payload) % 32:
                raise ValueError("0x36 payload must be a multiple of 32 bytes")
            base_idx = 0
            for idx, enc in sb.build_36_blocks(payload, block_index=base_idx):
                steps.append({
                    "name": "36 block index %d" % idx,
                    "frame": frame_36(idx, enc),
                    "expect": "76 %04X" % idx,
                })

    if expected_word is not None:
        steps.append({
            "name": "37 expected word 0x%04X" % expected_word,
            "frame": frame_37(expected_word),
            "expect": "77",
        })
        steps.append({
            "name": "BF 01 arm (state 5)",
            "frame": frame_bf(1),
            "expect": "FF 01",
        })

    if finalize:
        if include_unestablished:
            steps.append({
                "name": "34 83 finalize (UNESTABLISHED handler path)",
                "frame": frame_34_83(),
                "expect": "74 83 (unproven)",
            })
        else:
            blocked.append("34 83 finalize: handler reachability UNESTABLISHED "
                           "(use --include-unestablished to add the frame)")

    return steps, blocked


# ----------------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------------
def _load_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def _emit_plan(seed, args, run):
    payload = _load_bytes(args.payload) if args.payload else b""
    kernel = _load_bytes(args.kernel) if args.kernel else None
    expected_word = None
    if args.expected_word is not None:
        expected_word = int(args.expected_word, 16)
    steps, blocked = build_plan(
        seed=seed, payload=payload, mode=args.mode, dest=args.dest,
        kernel=kernel, expected_word=expected_word, finalize=args.finalize,
        include_unestablished=args.include_unestablished)

    print("EL19A J2534 flash plan (offline model; no ECU test)")
    print("seed=%08X key=%08X mode=%s dest=0x%08X crc=%s" % (
        seed, sb.key_for_seed(seed)[0], args.mode,
        sb.WRITE_RAM_LO if args.dest is None else args.dest,
        "on" if args.crc else "off"))
    if args.mode == "36" and kernel is None:
        print("NOTE: 0x36 runs in state 3; a 34 80 state-2 trigger is included.")
    print("NOTE: 0x36 byte at FFFF8004 (subfunction) and 0x37 subfunction are "
          "placeholders 0x00; not statically proven.")
    print("NOTE: 36 state-5 path loc_2CC1C gates U8[FFFF82E1] bit4 and "
          "U8[FFFF8230] > 0x3E (NRC 0x22); live values not verified.")
    for b in blocked:
        print("BLOCKED: %s" % b)

    sim = SimulatedEcu(seed) if run else None
    ok = True
    for i, st in enumerate(steps, 1):
        body = st["frame"]
        wire = crc16_append(body) if args.crc else body
        print("\n%2d. %s" % (i, st["name"]))
        print("    frame: %s%s" % (
            wire.hex().upper(), "" if args.crc else "  (no CRC)"))
        print("    expect: %s" % st["expect"])
        if not run:
            continue
        try:
            logical = wire[:-2] if args.crc else wire
            resp = sim.send(logical)
            check_response(st["name"], resp)
            want = st.get("expect", "")
            got_ok = _response_matches(want, resp)
            if not got_ok:
                raise StopCondition("unexpected positive response %s" % resp.hex().upper())
            print("    resp  : %s  [OK]" % resp.hex().upper())
        except StopCondition as e:
            print("    STOP  : %s" % e)
            ok = False
            break
    if run:
        print("\nDRY-RUN %s (offline simulated ECU; state=%d)" % (
            "PASS" if ok else "FAIL", sim.diag_state))
    print("GO/NO-GO for live programming: NO-GO (session-entry and RAM-kernel "
          "provisioning unproven)")
    return 0 if ok else 1


def _response_matches(expect, resp):
    if expect.startswith("67 01 "):
        return len(resp) >= 6 and resp[0] == 0x67 and resp[1] == 0x01
    mapping = {
        "67 02": b"\x67\x02",
        "74 80": b"\x74\x80",
        "77": b"\x77",
        "FF 01": b"\xFF\x01",
        "FF 00": b"\xFF\x00",
    }
    if expect in mapping:
        return resp == mapping[expect]
    if expect.startswith("76 "):
        return len(resp) == 3 and resp[0] == 0x76 and \
            resp[1:].hex().upper() == expect.split()[1].zfill(4)
    if expect.startswith("74 83"):
        return resp == b"\x74\x83"
    return True


def cmd_plan(args):
    seed = sb.parse_seed(args.seed)
    return _emit_plan(seed, args, run=False)


def cmd_dry_run(args):
    seed = sb.parse_seed(args.seed)
    return _emit_plan(seed, args, run=True)


def cmd_selftest(args):
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        ok = ok and bool(cond)
        print("[%s] %s%s" % ("PASS" if cond else "FAIL", name,
                              (" " + extra) if extra else ""))

    # CRC residue
    body = b"\x34\x80\x80\x85\x00\x04test"
    wire = crc16_append(body)
    check("CRC16 residue == 0xF0B8", sb.nis_crc16(wire) == 0xF0B8)
    check("CRC16 append adds 2 bytes", len(wire) == len(body) + 2)

    # 0x27 key model and frame
    seed = 0x12345678
    key, kb = sb.key_for_seed(seed)
    check("27 02 key = NcsCoDec.encode(seed, 0xC6E19CF0)",
          key == sb.nis_encode_word(seed, sb.UNLOCK_KEY) == 0x886A8088,
          "key=%08X" % key)
    check("27 02 frame layout", frame_27_02(kb) == b"\x27\x02" + kb)
    check("27 01 seed parse", parse_seed_response(b"\x67\x01\x12\x34\x56\x78") == seed)

    # Stop rules
    bad = False
    try:
        check_response("27 02", b"\x7F\x27\x36")
    except StopCondition as e:
        bad = "0x36" in str(e) and "hard halt" in str(e)
    check("stop on NRC 0x36 (attempt limit / state 7)", bad)
    bad = False
    try:
        check_response("27 02", b"\x7F\x27\x35")
    except StopCondition:
        bad = True
    check("stop on any negative response", bad)
    bad = False
    try:
        check_response("x", b"")
    except StopCondition:
        bad = True
    check("stop on no response", bad)

    # Simulated ECU: bad key stops at first failure, no second try
    sim = SimulatedEcu(seed)
    sim.send(frame_27_01())
    r = sim.send(frame_27_02(b"\x00\x00\x00\x00"))
    check("bad key gives 7F 27 35 and state 0", r == b"\x7F\x27\x35" and sim.diag_state == 0)
    sim.key_fails = 0  # second attempt in sim only

    # 34 80 frame bounds and layout
    fr = frame_34_80(0xFFFF8500, bytes(range(32)))
    check("34 80 frame layout", fr[:6] == bytes((0x34, 0x80, 0xFF, 0x85, 0x00, 32)) and len(fr) == 38)
    bad = False
    try:
        frame_34_80(0xFFFF8400, b"X")
    except ValueError:
        bad = True
    check("34 80 rejects dest below FFFF8500", bad)

    # 36 block round trip
    plain = bytes((i * 7 + 3) & 0xFF for i in range(64))
    blocks = sb.build_36_blocks(plain, block_index=0)
    f36 = frame_36(blocks[0][0], blocks[0][1])
    check("36 frame length 37 (SID..block)", len(f36) == 37 and f36[0] == 0x36)
    check("36 frame index BE and block at offset 5",
          f36[2:4] == b"\x00\x00" and f36[5:] == blocks[0][1])
    check("36 block decodes with sub_313D4 key",
          sb.fw_sub_313D4(f36[5:]) == plain[:32])

    # 37 / BF frames
    check("37 frame = 37 sub word_hi word_lo",
          frame_37(0xBEEF) == b"\x37\x00\xBE\xEF")
    check("BF 01 frame = BF 01", frame_bf(1) == b"\xBF\x01")

    # Plan gating
    steps, blocked = build_plan(seed, plain[:32], mode="36", expected_word=0x1234,
                                finalize=True, include_unestablished=False)
    names = [s["name"] for s in steps]
    check("plan: 27 01, 27 02 first", names[0].startswith("27 01") and names[1].startswith("27 02"))
    check("plan: 34 80 trigger before 36",
          any(n.startswith("34 80 state 2") for n in names) and
          names.index(next(n for n in names if n.startswith("36 block"))) >
          names.index(next(n for n in names if n.startswith("34 80 state 2"))))
    check("plan: 37 and BF 01 after blocks",
          names.index(next(n for n in names if n.startswith("37"))) >
          names.index(next(n for n in names if n.startswith("36 block"))))
    check("plan: 34 83 blocked without flag",
          not any("34 83" in n for n in names) and len(blocked) == 1)
    # dry-run simulation of that plan
    sim = SimulatedEcu(seed)
    run_ok = True
    try:
        for st in steps:
            resp = sim.send(st["frame"])
            check_response(st["name"], resp)
            if not _response_matches(st["expect"], resp):
                run_ok = False
                break
    except StopCondition as e:
        print("  dry-run stop:", e)
        run_ok = False
    check("dry-run state reaches 5 with finalize blocked", run_ok and sim.diag_state == 5,
          "state=%d last_idx=%d" % (sim.diag_state, sim.block_count))

    # out-of-order 36 index leaves state and gives NRC 0x36
    sim2 = SimulatedEcu(seed)
    sim2.send(frame_27_01())
    sim2.send(frame_27_02(kb))
    sim2.send(frame_34_80(sb.WRITE_RAM_LO, b""))
    blk = sb.build_36_blocks(plain)[0][1]
    r0 = sim2.send(frame_36(0, blk))
    r_bad = sim2.send(frame_36(2, blk))
    r1 = sim2.send(frame_36(1, blk))
    r_dup = sim2.send(frame_36(1, blk))
    check("36 sequential accepted, skip rejected, duplicate ack",
          r0 == b"\x76\x00\x00" and r_bad == b"\x7F\x36\x36" and
          r1 == b"\x76\x00\x01" and r_dup == b"\x76\x00\x01")

    # unestablished stages blocked in the simulator too
    rs = SimulatedEcu(seed)
    check("10 85 -> NRC 0x12 (UNESTABLISHED)",
          rs.send(b"\x10\x85") == b"\x7F\x10\x12")
    check("31 81 -> NRC 0x12 (UNESTABLISHED)",
          rs.send(b"\x31\x81") == b"\x7F\x31\x12")

    print("\nSELFTEST %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def _add_common_args(p):
    p.add_argument("--seed", required=True,
                   help="seed hex (e.g. 0x12345678 or 6701xxxxxxxx)")
    p.add_argument("--payload", default=None, help="payload file (binary)")
    p.add_argument("--kernel", default=None, help="optional RAM kernel file (34 80 frames)")
    p.add_argument("--dest", default=None, help="RAM destination for 34 80 (default FFFF8500)")
    p.add_argument("--mode", choices=["34-80", "36"], default="34-80",
                   help="transfer mode: 34 80 RAM write or 36 block transfer")
    p.add_argument("--expected-word", default=None,
                   help="16-bit expected checksum word for 37 (hex, e.g. 0x1234)")
    p.add_argument("--finalize", action="store_true", help="include 34 83 finalize request")
    p.add_argument("--include-unestablished", action="store_true",
                   help="allow the unestablished 34 83 frame in the plan")
    p.add_argument("--no-crc", dest="crc", action="store_false", default=True,
                   help="do not append the CRC16 bytes to outgoing frames")


def main(argv=None):
    ap = argparse.ArgumentParser(description="EL19A J2534 flash-write script (offline)")
    ap.add_argument("--rom", default=sb.DEFAULT_ROM, help="ROM path (default: VERSA f501.bin)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan", help="print the frame sequence without sending")
    _add_common_args(p)
    p.set_defaults(fn=cmd_plan)

    p = sub.add_parser("dry-run", help="run the sequence through the offline ECU model")
    _add_common_args(p)
    p.set_defaults(fn=cmd_dry_run)

    sub.add_parser("selftest", help="check frames, key model and stop rules").set_defaults(fn=cmd_selftest)

    args = ap.parse_args(argv)
    if args.cmd in ("plan", "dry-run"):
        if not args.payload and not args.kernel:
            ap.error("--payload or --kernel is required")
        if args.dest is not None:
            args.dest = int(args.dest, 16)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
