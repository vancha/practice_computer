
import tkinter as tk

RAM_SIZE = 256
RUN_DELAY = 250  # Milliseconds between instructions during continuous execution

# Opcode: (mnemonic, number of operand bytes)
INSTRUCTIONS = {
    0x10: ("LDA", 1),
    0x11: ("LDB", 1),
    0x20: ("ADD", 0),
    0x21: ("SUB", 0),
    0x30: ("STA", 1),
    0x31: ("LDM", 1),
    0x40: ("JMP", 1),
    0xFF: ("HLT", 0),
}


class Tiny8:
    def __init__(self):
        self.memory = [0] * RAM_SIZE
        self.a = 0
        self.b = 0
        self.pc = 0
        self.halted = False

    def reset(self):
        # Reset the CPU, but preserve RAM.
        self.a = 0
        self.b = 0
        self.pc = 0
        self.halted = False

    def step(self):
        if self.halted:
            return "CPU is halted."

        instruction_address = self.pc

        opcode = self.memory[self.pc]
        self.pc = (self.pc + 1) & 0xFF

        if opcode not in INSTRUCTIONS:
            self.halted = True
            raise ValueError(
                f"Unknown opcode ${opcode:02X} "
                f"at address ${instruction_address:02X}"
            )

        name, operand_count = INSTRUCTIONS[opcode]
        operand = None

        if operand_count:
            operand = self.memory[self.pc]
            self.pc = (self.pc + 1) & 0xFF

        if name == "LDA":
            self.a = operand

        elif name == "LDB":
            self.b = operand

        elif name == "ADD":
            self.a = (self.a + self.b) & 0xFF

        elif name == "SUB":
            self.a = (self.a - self.b) & 0xFF

        elif name == "STA":
            self.memory[operand] = self.a

        elif name == "LDM":
            self.a = self.memory[operand]

        elif name == "JMP":
            self.pc = operand

        elif name == "HLT":
            self.halted = True

        result = f"${instruction_address:02X}: {name}"

        if operand is not None:
            result += f" ${operand:02X}"

        result += (
            f"    A=${self.a:02X}"
            f" B=${self.b:02X}"
            f" PC=${self.pc:02X}"
        )

        if self.halted:
            result += "    HALTED"

        return result


class Toggle(tk.Canvas):
    """A clickable switch, either maintained or momentary."""

    def __init__(self, parent, label, initial=False,
                 command=None, momentary=False):
        super().__init__(
            parent,
            width=42,
            height=72,
            bg="#252a30",
            highlightthickness=0
        )

        self.label = label
        self.value = initial
        self.command = command
        self.momentary = momentary

        self.bind("<Button-1>", self.flip)
        self.draw()

    def flip(self, event=None):
        self.set(not self.value)

        if self.command:
            self.command()

        if self.momentary:
            self.after(150, lambda: self.set(False))

    def set(self, value):
        self.value = bool(value)
        self.draw()

    def draw(self):
        self.delete("all")

        self.create_text(
            21, 9,
            text=self.label,
            fill="white",
            font=("TkDefaultFont", 8, "bold")
        )

        self.create_rectangle(
            11, 23, 31, 57,
            fill="#444b53",
            outline="#929ba4"
        )

        if self.value:
            self.create_line(
                21, 43, 21, 27,
                fill="#eeeeee",
                width=5
            )
            self.create_oval(
                16, 22, 26, 32,
                fill="#f0c75e",
                outline="#fff0b0"
            )
            state = "ON"
            color = "#f0c75e"
        else:
            self.create_line(
                21, 37, 21, 53,
                fill="#eeeeee",
                width=5
            )
            self.create_oval(
                16, 48, 26, 58,
                fill="#aeb7c0",
                outline="#e1e5e9"
            )
            state = "OFF"
            color = "#9ba5ae"

        self.create_text(
            21, 67,
            text=state,
            fill=color,
            font=("TkDefaultFont", 7, "bold")
        )


class Tiny8Panel:
    def __init__(self, root):
        self.root = root
        self.cpu = Tiny8()

        self.address_switches = []
        self.data_switches = []

        self.running = False

        self.root.title("Tiny 8 - Switch Panel Computer")
        self.root.configure(bg="#252a30")
        self.root.resizable(False, False)

        panel = tk.Frame(
            root,
            bg="#252a30",
            padx=16,
            pady=16
        )
        panel.pack()

        tk.Label(
            panel,
            text="TINY 8",
            bg="#252a30",
            fg="#f0c75e",
            font=("TkDefaultFont", 22, "bold")
        ).pack(anchor="w")

        tk.Label(
            panel,
            text="8-BIT EDUCATIONAL COMPUTER",
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w", pady=(0, 12))

        # Programming switches
        self.make_switch_bank(
            panel, "MEMORY ADDRESS", self.address_switches
        )

        self.make_switch_bank(
            panel, "DATA", self.data_switches
        )

        # Control switches
        controls = tk.Frame(panel, bg="#252a30")
        controls.pack(anchor="w", pady=12)

        tk.Label(
            controls,
            text="CONTROL",
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w")

        control_row = tk.Frame(controls, bg="#252a30")
        control_row.pack(anchor="w")

        actions = [
            ("STORE", self.store),
            ("RESET\nCPU", self.reset_cpu),
            ("START", self.start),
            ("STOP", self.stop),
            ("STEP", self.single_step),
        ]

        for label, action in actions:
            switch = Toggle(
                control_row,
                label,
                command=lambda fn=action: self.run_control(fn),
                momentary=True
            )
            switch.pack(side="left", padx=3)

        # Register display
        registers = tk.LabelFrame(
            panel,
            text="REGISTERS",
            bg="#252a30",
            fg="#aeb7c0",
            padx=8,
            pady=8
        )
        registers.pack(fill="x")

        self.register_labels = {}

        for index, name in enumerate(("A", "B", "PC", "ADDRESS", "DATA")):
            cell = tk.Frame(
                registers,
                bg="#11161b",
                padx=8,
                pady=5
            )
            cell.grid(row=0, column=index, padx=3)

            tk.Label(
                cell,
                text=name,
                bg="#11161b",
                fg="#aeb7c0",
                font=("TkDefaultFont", 8, "bold")
            ).pack()

            value = tk.Label(
                cell,
                text="00",
                bg="#11161b",
                fg="#8fe388",
                font=("TkFixedFont", 16, "bold"),
                width=4
            )
            value.pack()

            self.register_labels[name] = value

        # CPU status
        status_frame = tk.Frame(panel, bg="#252a30")
        status_frame.pack(fill="x", pady=(10, 0))

        tk.Label(
            status_frame,
            text="CPU:",
            bg="#252a30",
            fg="#aeb7c0"
        ).pack(side="left")

        self.status = tk.StringVar(value="STOPPED")

        tk.Label(
            status_frame,
            textvariable=self.status,
            bg="#252a30",
            fg="#f0c75e",
            font=("TkDefaultFont", 9, "bold")
        ).pack(side="left", padx=5)

        self.message = tk.StringVar(value="Ready.")

        tk.Label(
            panel,
            textvariable=self.message,
            bg="#11161b",
            fg="#d7e0e8",
            anchor="w",
            padx=8,
            pady=8,
            font=("TkFixedFont", 9),
            width=75
        ).pack(fill="x", pady=(10, 0))

        self.refresh()

    def make_switch_bank(self, parent, title, switches):
        frame = tk.Frame(parent, bg="#252a30")
        frame.pack(anchor="w", pady=4)

        tk.Label(
            frame,
            text=title,
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w")

        row = tk.Frame(frame, bg="#252a30")
        row.pack(anchor="w")

        # Bit 7 is on the left, bit 0 on the right.
        for bit in range(7, -1, -1):
            switch = Toggle(
                row,
                str(bit),
                command=self.refresh
            )
            switch.pack(side="left", padx=2)
            switches.append(switch)

    @staticmethod
    def read_switches(switches):
        value = 0

        for switch in switches:
            value = (value << 1) | int(switch.value)

        return value

    def set_switches(self, switches, value):
        for index, switch in enumerate(switches):
            bit = 7 - index
            switch.set(bool(value & (1 << bit)))

    def run_control(self, action):
        try:
            action()
        except ValueError as error:
            self.message.set(str(error))

        self.refresh()

    # STORE writes exactly one byte to the selected memory address.
    def store(self):
        address = self.read_switches(self.address_switches)
        data = self.read_switches(self.data_switches)

        self.cpu.memory[address] = data

        # Advance the address switches for convenient sequential entry.
        next_address = (address + 1) & 0xFF
        self.set_switches(self.address_switches, next_address)

        self.message.set(
            f"Stored ${data:02X} at memory address ${address:02X}"
        )

    # START always begins execution at address 00.
    def start(self):
        self.stop()
        self.cpu.pc = 0
        self.cpu.halted = False
        self.running = True

        self.status.set("RUNNING")
        self.message.set("Started program at address $00")

        self.run_program()

    def run_program(self):
        if not self.running:
            return

        try:
            result = self.cpu.step()
            self.message.set(result)
            self.refresh()

            if self.cpu.halted:
                self.running = False
                self.status.set("HALTED")
                return

            self.root.after(RUN_DELAY, self.run_program)

        except ValueError as error:
            self.running = False
            self.status.set("HALTED")
            self.message.set(str(error))
            self.refresh()

    def stop(self):
        self.running = False
        self.status.set("STOPPED")

    # STEP executes one instruction without starting continuous execution.
    def single_step(self):
        self.running = False

        try:
            result = self.cpu.step()
            self.message.set(result)

            if self.cpu.halted:
                self.status.set("HALTED")
            else:
                self.status.set("STOPPED")

        except ValueError as error:
            self.message.set(str(error))
            self.status.set("HALTED")

    # Reset registers, but leave the program in RAM.
    def reset_cpu(self):
        self.stop()
        self.cpu.reset()
        self.message.set("CPU reset. Memory preserved.")

    def refresh(self):
        values = {
            "A": self.cpu.a,
            "B": self.cpu.b,
            "PC": self.cpu.pc,
            "ADDRESS": self.read_switches(self.address_switches),
            "DATA": self.read_switches(self.data_switches),
        }

        for name, value in values.items():
            self.register_labels[name].config(
                text=f"{value:02X}"
            )


if __name__ == "__main__":
    root = tk.Tk()
    Tiny8Panel(root)
    root.mainloop()

