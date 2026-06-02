# picoCTF — Pachinko

| Field      | Value                              |
|------------|------------------------------------|
| Category   | Web Exploitation                   |
| Difficulty | Medium                             |
| Points     | 300                                |
| Author     | notdeghost                         |
| Flag (1)   | `picoCTF{p4ch1nk0_f146_0n3_e947b9d7}` |

---

## Challenge Description

> History has failed us, but no matter.

The challenge presents a browser-based NAND circuit simulator. Players wire up logical
gates between input and output nodes, then submit the circuit to a `/check` endpoint.
The server serializes the circuit into a custom memory layout, runs it through an
emulated CPU (compiled from Verilog to WebAssembly), and returns a flag if the result
at memory address `0x1000` equals `0x1337`.

There are two flags in total. Flag 1 is obtained here; Flag 2 is obtained via
**Pachinko Revisited**.

---

## Source Analysis

The server ships with three files of interest:

### `index.js` — Route Handlers

```
POST /check
```

- Accepts a JSON array of `{ input1, input2, output }` gate descriptors.
- Validates that all three fields are positive integers ≤ 0xFFFF.
- Generates **random** 16-bit input state (each slot is either `0x0000` or `0xFFFF`).
- Derives the expected output state as the bitwise complement of each input slot.
- Serializes the circuit and state into a 64 KB memory buffer.
- Runs the CPU emulator; checks `memory[0x1000]` on halt.

The key line:

```js
if (result === 0x1337) {
    resp += FLAG1 + "\n";
}
```

Flag 1 is returned when the CPU halts with `memory[0x1000] == 0x1337`.

### `utils.js` — Memory Layout

`serializeCircuit` writes into a 64 KB `Uint8Array` as follows:

| Address  | Content                                     |
|----------|---------------------------------------------|
| `0x0000` | `nand_checker.bin` program                  |
| `0x1000` | Output state array (16-bit words)           |
| `0x2000` | Input state array (16-bit words)            |
| `0x3000` | Circuit gates (`input1`, `input2`, `output` as 16-bit words each) |

### `cpu.js` — Emulator

The CPU is a Verilog design compiled to WASM via `wasm-pack`. It reads the circuit from
`0x3000`, evaluates every gate against the input state at `0x2000`, and writes the
computed outputs into `0x1000`. The program then compares the computed outputs against
the expected outputs and writes `0x1337` to `memory[0x1000]` on success.

---

## Vulnerability

The circuit checker's task is: given 4 random input bits, produce their bitwise
complements as outputs. The **NOT** operation is achievable with a single NAND gate
whose both inputs are the same signal:

```
NAND(x, x) = ~(x & x) = ~x = NOT x
```

The node numbering after `resetGame()`:

| Node IDs | Role     |
|----------|----------|
| 1 – 4    | Outputs  |
| 5 – 8    | Inputs   |
| 9+       | Intermediate (NAND) gates |

For each of the four channels, the circuit needs to:
1. Feed input node `i+5` into a NAND gate with itself (node `i+9`), producing NOT.
2. Route that gate's output into output node `i+1` via another NAND with itself
   (NAND(y,y) = y, acting as a buffer).

---

## Exploitation

### Exploit Script

`solve/solve.py` builds and submits the NOT circuit automatically.

```bash
python solve/solve.py activist-birds.picoctf.net 49768
```

**Expected output:**

```
[*] Target  : http://activist-birds.picoctf.net:49768/check
[*] Circuit : [{"input1":5,"input2":5,"output":9},...]

[+] Response: {'status': 'success', 'flag': 'picoCTF{p4ch1nk0_f146_0n3_e947b9d7}\n'}

[+] FLAG: picoCTF{p4ch1nk0_f146_0n3_e947b9d7}
```

### Manual Steps (Browser)

1. Open the challenge instance.
2. Click **Add Intermediate Node** four times to create nodes 9–12.
3. For each input node (5, 6, 7, 8): click it, then click the corresponding
   intermediate node twice (both inputs) to produce a self-NAND (NOT gate).
4. Click the intermediate node, then click the corresponding output node twice.
5. Click **Submit Circuit**.

---

## Flag

```
picoCTF{p4ch1nk0_f146_0n3_e947b9d7}
```

---

## Screenshots

| Description          | File                                      |
|----------------------|-------------------------------------------|
| Challenge page       | `screenshots/challenge_page.png`          |
| NAND Simulator UI    | `screenshots/nand_simulator.png`          |
| Flag obtained        | `screenshots/flag_obtained.png`           |

---

## Requirements

```
requests
```

Install:

```bash
pip install requests
```

---

## Repository Setup

```bash
git init
git remote add origin https://github.com/6876h9/picoCTF-Pachinko.git
git add .
git commit -m "picoCTF Pachinko — web exploitation writeup"
git branch -M main
git push -u origin main
```

---

*Writeup by [6876h9](https://github.com/6876h9)*
