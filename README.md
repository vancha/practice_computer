# TINY 8
## OPERATOR'S MANUAL
### Programming and Operating Instructions

**Model T8 — 8-Bit Digital Computer**

---

# 1. INTRODUCTION

The TINY 8 is a small, general-purpose digital computer designed for the execution of simple machine-language programs.

The machine operates on 8-bit data and contains 256 bytes of directly addressable memory.

Programs are entered manually using the ADDRESS and DATA switches on the front panel. No keyboard, assembler, or external programming equipment is required.

The operator controls the machine using the STORE, RESET CPU, START, STOP and STEP switches.

# 2. THE FRONT PANEL

The front panel contains the following controls:

### ADDRESS switches

Eight switches used to select a memory address.

Each switch represents one binary digit (bit).

The leftmost switch represents bit 7, and the rightmost switch represents bit 0.

The selected address is displayed in hexadecimal notation, from `00` to `FF`.

### DATA switches

Eight switches used to specify the data byte to be entered into memory.

The selected byte is displayed in hexadecimal notation.

### STORE

Transfers the byte selected by the DATA switches into the memory location selected by the ADDRESS switches.

After storing, the ADDRESS switches automatically advance by one.

### RESET CPU

Resets the processor registers and stops program execution.

The contents of memory are not affected.

### START

Begins execution of the program from address `00`.

### STOP

Suspends program execution.

### STEP

Executes exactly one machine instruction.

# 3. ENTERING A PROGRAM

Programs are entered one byte at a time.

Each memory location holds one byte. Instructions requiring additional data occupy consecutive memory locations.

To enter a program:

1. Set the ADDRESS switches to the desired starting address.
2. Set the DATA switches to the hexadecimal value of the first byte.
3. Operate the STORE switch.
4. The byte is written into memory.
5. The ADDRESS switches automatically advance.
6. Repeat for each subsequent byte.

The operator should ensure that the correct DATA value is selected before operating STORE.

**IMPORTANT:** The ADDRESS switches select the memory location used for manual programming. They do not determine the processor's current execution position.

# 4. INSTRUCTION REFERENCE

The following instructions are available:

| Code | Instruction | Description |
|---|---|---|
| `10` | LDA | Load the following byte into register A. |
| `11` | LDB | Load the following byte into register B. |
| `20` | ADD | Add register B to register A. |
| `21` | SUB | Subtract register B from register A. |
| `30` | STA | Store register A at the following memory address. |
| `31` | LDM | Load register A from the following memory address. |
| `40` | JMP | Continue execution at the following address. |
| `FF` | HLT | Halt program execution. |

Instructions marked as requiring a following byte occupy two memory locations.

All arithmetic is performed using 8-bit values. Values exceeding `FF` wrap around.

# 5. SAMPLE PROGRAM

The following program adds two numbers and stores the result in memory location `F0`.

### Program listing

| Address | Data | Instruction |
|---|---|---|
| `00` | `10` | LDA |
| `01` | `05` | Load 5 into A |
| `02` | `11` | LDB |
| `03` | `03` | Load 3 into B |
| `04` | `20` | ADD |
| `05` | `30` | STA |
| `06` | `F0` | Store A at address F0 |
| `07` | `FF` | Halt |

### Entering the program

Set the ADDRESS switches to `00`.

Enter the following DATA values, operating STORE after each one:

`10 → 05 → 11 → 03 → 20 → 30 → F0 → FF`

The ADDRESS switches will advance automatically after every operation.

When all eight bytes have been entered, the program is ready to run.

# 6. EXECUTING A PROGRAM

Before starting a program, operate RESET CPU.

This places the processor in its initial state without erasing the program from memory.

### Continuous execution

Operate START.

The processor begins executing instructions from address `00` and continues until it encounters HLT or the operator operates STOP.

### Single-instruction execution

For educational purposes, the processor may be operated one instruction at a time.

Operate RESET CPU, then operate STEP.

Each operation of STEP executes exactly one complete instruction.

This allows the operator to observe changes in the processor registers after every instruction.

### Stopping execution

Operate STOP to suspend continuous execution.

# 7. PROCESSOR REGISTERS

The machine contains three visible processor registers:

| Register | Function |
|---|---|
| A | Primary arithmetic register |
| B | Secondary arithmetic register |
| PC | Program Counter |

The Program Counter (PC) contains the address of the next instruction to be fetched.

During normal operation, the PC advances as instructions and their operands are read.

A JMP instruction changes the PC to the specified address.

# 8. IMPORTANT OPERATING NOTES

- Memory contains 256 bytes, addressed `00` through `FF`.
- The ADDRESS switches and the Program Counter operate independently.
- RESET CPU does not erase memory.
- START always begins execution at address `00`.
- STEP executes one complete instruction, not one individual byte.
- HLT terminates program execution.
- The machine does not provide automatic program verification.

---

**TINY 8 DIGITAL COMPUTER**

*An introduction to the operation of a stored-program computer.*

**END OF MANUAL**
