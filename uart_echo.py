"""
UART echo-test: type three 16-bit words, or stream a WAV as int16 samples.

FPGA: RX pin 18, TX pin 17, 115200 8N1, CLOCK_FREQ=27_000_000
byte_comb order: low byte first, then high byte.

Usage:
  python uart_echo.py COM9
  python uart_echo.py COM9 --wav clap_mono.wav
  python uart_echo.py COM9 --wav clap_mono.wav --max-samples 100
"""

from __future__ import annotations

import argparse
import sys
import wave
from pathlib import Path

import serial
import serial.tools.list_ports

BAUD = 115200
ARRAY_LEN = 3
DEFAULT_WAV = "clap_mono.wav"


def list_ports():
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("No serial ports found.")
        return
    print("Available ports:")
    for p in ports:
        print(f"  {p.device}: {p.description}")


def parse_hex_word(text: str) -> int:
    s = text.strip().lower()
    if s.startswith("0x"):
        value = int(s, 16)
    else:
        value = int(s, 16)
    if not 0 <= value <= 0xFFFF:
        raise ValueError("must be 0x0000 .. 0xFFFF")
    return value


def parse_word_list(text: str) -> list[int]:
    parts = text.replace(",", " ").split()
    if not parts:
        raise ValueError("empty")
    return [parse_hex_word(p) for p in parts]


def fmt_word(w: int) -> str:
    lo = w & 0xFF
    hi = (w >> 8) & 0xFF
    return (
        f"0x{w:04X}  bin={w:016b}  "
        f"low=0x{lo:02X} ({lo:08b})  high=0x{hi:02X} ({hi:08b})"
    )


def load_wav_words(path: str | Path) -> tuple[list[int], int]:
    """Same conversion as wav2dig.py: 16-bit PCM samples as 0x0000..0xFFFF."""
    path = Path(path)
    with wave.open(str(path), "rb") as wf:
        n_channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    print(f"WAV {path.name}: {n_channels} ch, {sample_width} bytes/sample, "
          f"{sample_rate} Hz, {n_frames} frames "
          f"({n_frames / sample_rate:.2f} s)")

    if sample_width != 2:
        raise ValueError(f"need 16-bit WAV (sample_width=2), got {sample_width}")

    import numpy as np

    samples = np.frombuffer(raw, dtype=np.int16)
    if n_channels > 1:
        samples = samples.reshape(-1, n_channels)[:, 0]
        print(f"  using channel 0 of {n_channels}")

    # Two's-complement bits on the wire (e.g. -1 -> 0xFFFF)
    words = (samples.astype(np.uint16)).tolist()
    print(f"  samples: {len(words)}  first 8: {[f'0x{w:04X}' for w in words[:8]]}")
    return words, sample_rate


def write_wav_words(path: str | Path, words: list[int], sample_rate: int) -> None:
    """Write 16-bit mono PCM from UART words (uint16 bits -> int16 samples)."""
    import numpy as np

    path = Path(path)
    samples = np.array(words, dtype=np.uint16).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    print(f"  wrote {path}  ({len(words)} samples, {sample_rate} Hz, "
          f"{len(words) / sample_rate:.2f} s)")


def echo_word(ser: serial.Serial, tx: int, timeout: float) -> int | None:
    """Send one 16-bit word (little-endian) and read the echo. None on timeout."""
    payload = tx.to_bytes(2, byteorder="little")
    ser.reset_input_buffer()
    ser.write(payload)
    ser.flush()
    raw = ser.read(2)
    if len(raw) < 2:
        return None
    return int.from_bytes(raw, byteorder="little")


def echo_array(
    ser: serial.Serial,
    tx_arr: list[int],
    timeout: float,
    verbose: bool,
) -> tuple[list[int], int, int, int]:
    """Echo each word. Timeouts become 0 (silence). Returns (rx_words, ok, mismatch, timeout)."""
    ok = mismatch = timed_out = 0
    n = len(tx_arr)
    report_every = max(1, n // 20)
    rx_arr: list[int] = []

    for i, tx in enumerate(tx_arr):
        rx = echo_word(ser, tx, timeout)
        if rx is None:
            timed_out += 1
            rx_arr.append(0)
            if verbose or timed_out <= 5:
                print(f"  [{i}] TX {fmt_word(tx)}")
                print(f"  [{i}] RX timeout")
        else:
            # FPGA may scale the sample (e.g. ×2); still count as received
            ok += 1
            rx_arr.append(rx)
            if verbose:
                print(f"  [{i}] TX {fmt_word(tx)}")
                print(f"  [{i}] RX {fmt_word(rx)}")

        if not verbose and (i + 1) % report_every == 0:
            print(f"  ... {i+1}/{n}  received={ok}  timeout={timed_out}")

    return rx_arr, ok, mismatch, timed_out


def read_array() -> list[int] | None:
    """Read ARRAY_LEN hex words from one line or three prompts."""
    try:
        text = input(
            f"hex[{ARRAY_LEN}]> "
            f"(e.g. A55C 1234 FF00; q to quit): "
        )
    except EOFError:
        return None

    if text.strip() == "" or text.strip().lower() in ("q", "quit", "exit"):
        return None

    try:
        words = parse_word_list(text)
    except ValueError as e:
        print(f"  invalid ({e})\n")
        return []

    while len(words) < ARRAY_LEN:
        try:
            more = input(f"  word {len(words)+1}/{ARRAY_LEN}> ")
        except EOFError:
            return None
        if more.strip() == "" or more.strip().lower() in ("q", "quit", "exit"):
            return None
        try:
            words.extend(parse_word_list(more))
        except ValueError as e:
            print(f"  invalid ({e})")

    if len(words) > ARRAY_LEN:
        print(f"  using first {ARRAY_LEN} values (got {len(words)})")
        words = words[:ARRAY_LEN]
    return words


def open_serial(port: str, baud: int, timeout: float) -> serial.Serial:
    ser = serial.Serial(
        port=port,
        baudrate=baud,
        bytesize=serial.EIGHTBITS,
        parity=serial.PARITY_NONE,
        stopbits=serial.STOPBITS_ONE,
        timeout=timeout,
    )
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    print(f"Port reports baud = {ser.baudrate}")
    return ser


def main():
    parser = argparse.ArgumentParser(
        description="UART echo-test hex words or a WAV sample array"
    )
    parser.add_argument("port", nargs="?", help="Serial port (e.g. COM9)")
    parser.add_argument("--baud", type=int, default=BAUD)
    parser.add_argument(
        "--timeout",
        type=float,
        default=1.0,
        help="Seconds to wait for each echoed word (default 1.0)",
    )
    parser.add_argument(
        "--wav",
        nargs="?",
        const=DEFAULT_WAV,
        default=None,
        help=f"Echo-test this WAV as int16 samples (default {DEFAULT_WAV})",
    )
    parser.add_argument(
        "--max-samples",
        type=int,
        default=0,
        help="If >0, only send the first N WAV samples",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=0.0,
        help="If >0, only send the first N seconds of the WAV (e.g. 10)",
    )
    parser.add_argument(
        "--out",
        default="clap_echo.wav",
        help="WAV file to write from FPGA TX samples (default clap_echo.wav)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print every sample (default: progress + errors only for WAV)",
    )
    args = parser.parse_args()

    if not args.port:
        list_ports()
        print("\nUsage: python uart_echo.py COM9")
        print("       python uart_echo.py COM9 --wav clap_mono.wav")
        sys.exit(0)

    print(f"Opening {args.port} at {args.baud} 8N1...")
    try:
        ser = open_serial(args.port, args.baud, args.timeout)
    except serial.SerialException as e:
        print(f"Failed to open port: {e}")
        sys.exit(1)

    try:
        if args.wav:
            tx_arr, sample_rate = load_wav_words(args.wav)
            if args.seconds > 0:
                n = int(args.seconds * sample_rate)
                tx_arr = tx_arr[:n]
                print(f"  limited to {args.seconds}s = {len(tx_arr)} samples "
                      f"at {sample_rate} Hz")
            if args.max_samples > 0:
                tx_arr = tx_arr[: args.max_samples]
                print(f"  limited to {len(tx_arr)} samples")
            print(f"Echo-testing {len(tx_arr)} samples (low byte first)...\n")
            rx_arr, ok, mismatch, timed_out = echo_array(
                ser, tx_arr, args.timeout, args.verbose
            )
            write_wav_words(args.out, rx_arr, sample_rate)
            print("\n  summary")
            print(f"    sent     {len(tx_arr)}")
            print(f"    received {ok}  (value compare ignored; FPGA may scale)")
            print(f"    timeout  {timed_out}")
            if timed_out == 0:
                print(f"    OK  got a sample back for every send → {args.out}")
            else:
                print("    FAIL  some samples timed out (silence in output WAV)")
            return

        print(f"Enter {ARRAY_LEN} 16-bit hex words, or Ctrl+C to quit.")
        print("For WAV: python uart_echo.py COM9 --wav clap_mono.wav\n")
        while True:
            tx_arr = read_array()
            if tx_arr is None:
                break
            if len(tx_arr) != ARRAY_LEN:
                continue

            print(f"\n  array TX = {[f'0x{w:04X}' for w in tx_arr]}")
            _rx, ok, mismatch, timed_out = echo_array(
                ser, tx_arr, args.timeout, verbose=True
            )
            if timed_out == 0:
                print(f"    OK  received {ok}/{ARRAY_LEN} (values not compared)\n")
            else:
                print(f"    FAIL  timeout={timed_out} received={ok}\n")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        ser.close()


if __name__ == "__main__":
    main()
