"""
picoCTF - Pachinko
Category : Web Exploitation
Author   : 6876h9

Vulnerability: The /check endpoint accepts a user-supplied NAND circuit, serializes it
into a 64 KB memory buffer alongside randomly-generated input/output states, and feeds
it to an emulated CPU. The server checks whether memory[0x1000] equals 0x1337 on halt.

The goal is to submit a circuit that implements NOT on each of 4 bits — i.e., invert
every input line. A single NAND gate with both inputs tied to the same source produces
NOT. Nodes 1-4 are the output slots; nodes 5-8 are the four input lines. For each
output i we add one NAND gate (node i+8) whose both inputs are input node i+4, then
connect that gate to output node i.

Run:
    python solve.py <host> <port>
    e.g. python solve.py activist-birds.picoctf.net 49768
"""

import sys
import requests
import json


def build_not_circuit() -> list[dict]:
    """
    Build a minimal circuit that inverts all four input lines.

    Node numbering (mirrors the server's resetGame() logic):
      Outputs : 1, 2, 3, 4   (index + 1)
      Inputs  : 5, 6, 7, 8   (created first, nodeId starts at 5 after reset)

    For each pair (input_node, output_node):
      - Add one NAND gate (intermediate node) with both inputs == input_node.
      - NAND(x, x) = NOT x — this inverts the signal.
      - Wire the gate's output to the corresponding output node.
    """
    circuit = []

    # Intermediate NAND gates occupy node IDs 9..12
    for i in range(4):
        input_node  = i + 5   # 5, 6, 7, 8
        nand_node   = i + 9   # 9, 10, 11, 12
        output_node = i + 1   # 1, 2, 3, 4

        # Gate: NAND(input, input) → nand_node
        circuit.append({
            "input1": input_node,
            "input2": input_node,
            "output": nand_node
        })

        # Route gate output → output slot
        circuit.append({
            "input1": nand_node,
            "input2": nand_node,
            "output": output_node
        })

    return circuit


def submit(host: str, port: int) -> None:
    url      = f"http://{host}:{port}/check"
    circuit  = build_not_circuit()
    payload  = {"circuit": circuit}
    headers  = {"Content-Type": "application/json"}

    print(f"[*] Target  : {url}")
    print(f"[*] Circuit : {json.dumps(circuit, separators=(',', ':'))}\n")

    response = requests.post(url, json=payload, headers=headers, timeout=15)

    if response.status_code != 200:
        print(f"[-] HTTP {response.status_code}: {response.text}")
        sys.exit(1)

    data = response.json()
    print(f"[+] Response: {data}")

    flag = data.get("flag", "").strip()
    if flag:
        print(f"\n[+] FLAG: {flag}")
    else:
        print("\n[-] No flag in response. Circuit logic may need adjustment.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: python {sys.argv[0]} <host> <port>")
        sys.exit(1)

    submit(sys.argv[1], int(sys.argv[2]))
