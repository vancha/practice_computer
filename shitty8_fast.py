
import tkinter as tk
from tkinter import messagebox

RAM_SIZE = 256
RUN_BATCH_SIZE = 1000  # Instructions executed before yielding to the GUI
RUN_DELAY = 1  # Milliseconds between batches; no per-instruction speed limit

# Memory map for the simple I/O devices.
FRAMEBUFFER_START = 0xC0  # 32 bytes: 16x16 monochrome pixels
FRAMEBUFFER_END = 0xDF
IO_KEYBOARD = 0xFE        # Read: ASCII code of the currently held key; 0 otherwise
IO_OUTPUT = 0xFF         # Write: send a byte to the output console

SCREEN_WIDTH = 16
SCREEN_HEIGHT = 16
PIXELS_PER_BYTE = 8

# Opcode: (mnemonic, number of operand bytes)
INSTRUCTIONS = {
    0x10: ("LDA", 1),
    0x11: ("LDB", 1),
    0x20: ("ADD", 0),
    0x21: ("SUB", 0),
    0x22: ("TAB", 0),  # Transfer A to B
    0x23: ("TBA", 0),  # Transfer B to A
    0x30: ("STA", 1),
    0x31: ("LDM", 1),
    0x40: ("JMP", 1),
    0x41: ("JEQ", 1),  # Jump if A == 0
    0x42: ("JNE", 1),  # Jump if A != 0
    0xFF: ("HLT", 0),
}


class Tiny8:
    def __init__(self):
        self.memory = [0] * RAM_SIZE
        self.a = 0
        self.b = 0
        self.pc = 0
        self.halted = False

        # Memory-mapped I/O device state.
        self.keyboard_value = 0
        self.keyboard_keysym = None
        self.output_buffer = []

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

        elif name == "TAB":
            self.b = self.a

        elif name == "TBA":
            self.a = self.b

        elif name == "STA":
            # The keyboard register is read-only from the CPU's point of view.
            if operand != IO_KEYBOARD:
                self.memory[operand] = self.a
            if operand == IO_OUTPUT:
                self.output_buffer.append(self.a)

        elif name == "LDM":
            if operand == IO_KEYBOARD:
                self.a = self.keyboard_value
            else:
                self.a = self.memory[operand]

        elif name == "JMP":
            self.pc = operand

        elif name == "JEQ":
            if self.a == 0:
                self.pc = operand

        elif name == "JNE":
            if self.a != 0:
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


class LedRegister(tk.Frame):
    """An 8-bit register display made from individual LEDs."""

    def __init__(self, parent, name):
        super().__init__(parent, bg="#11161b", padx=9, pady=7)

        tk.Label(
            self, text=name, bg="#11161b", fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w")

        row = tk.Frame(self, bg="#11161b")
        row.pack(pady=(5, 0))

        self.leds = []
        # Most significant bit on the left, least significant on the right.
        for bit in range(7, -1, -1):
            cell = tk.Frame(row, bg="#11161b")
            cell.pack(side="left", padx=3)
            tk.Label(
                cell, text=str(bit), bg="#11161b", fg="#77838e",
                font=("TkDefaultFont", 7)
            ).pack()
            led = tk.Canvas(
                cell, width=17, height=17, bg="#11161b",
                highlightthickness=0
            )
            led.pack(pady=(2, 0))
            led_id = led.create_oval(2, 2, 15, 15, fill="#26332b", outline="#526258")
            self.leds.append((led, led_id))

    def set_value(self, value):
        for bit, (canvas, led_id) in zip(range(7, -1, -1), self.leds):
            on = bool(value & (1 << bit))
            canvas.itemconfig(
                led_id,
                fill="#8fe388" if on else "#26332b",
                outline="#c4ffb9" if on else "#526258"
            )


class Tiny8Panel:
    def __init__(self, root):
        self.root = root
        self.cpu = Tiny8()

        self.address_switches = []
        self.data_switches = []

        self.running = False
        self.memory_window = None
        self.memory_cells = {}
        self.console_window = None
        self.console_text = None
        self.output_position = 0
        self.input_status = None
        self.framebuffer_window = None
        self.framebuffer_canvas = None
        self.framebuffer_pixels = []

        self.root.title("Tiny 8 - Switch Panel Computer")
        self.root.configure(bg="#252a30")
        self.root.resizable(False, False)

        # Keep program-loading tools in a menu, away from the front panel.
        menu_bar = tk.Menu(self.root)
        program_menu = tk.Menu(menu_bar, tearoff=0)
        program_menu.add_command(
            label="Assemble source...", command=self.open_assembler
        )
        program_menu.add_command(
            label="Load hex bytes...", command=self.open_program_loader
        )
        menu_bar.add_cascade(label="Program", menu=program_menu)

        view_menu = tk.Menu(menu_bar, tearoff=0)
        view_menu.add_command(
            label="RAM contents...", command=self.open_memory_viewer
        )
        view_menu.add_command(
            label="I/O console...", command=self.open_io_console
        )
        view_menu.add_command(
            label="Framebuffer...", command=self.open_framebuffer
        )
        menu_bar.add_cascade(label="View", menu=view_menu)
        self.root.config(menu=menu_bar)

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

        # Address and data switch banks sit side by side, with a divider.
        switch_banks = tk.Frame(panel, bg="#252a30")
        switch_banks.pack(anchor="w", pady=(0, 8))

        address_bank = self.make_switch_bank(
            switch_banks, "MEMORY ADDRESS", self.address_switches
        )
        address_bank.pack(side="left", anchor="n")

        tk.Frame(
            switch_banks, bg="#69737d", width=2, height=91
        ).pack(side="left", fill="y", padx=12, pady=3)

        data_bank = self.make_switch_bank(
            switch_banks, "DATA", self.data_switches
        )
        data_bank.pack(side="left", anchor="n")

        # A, B and PC LED banks share one row, below a horizontal divider.
        tk.Frame(panel, bg="#69737d", height=2).pack(fill="x", pady=(3, 9))

        registers = tk.Frame(panel, bg="#252a30")
        registers.pack(fill="x", pady=(0, 8))

        self.register_leds = {}
        for index, name in enumerate(("A", "B", "PC")):
            if index:
                tk.Frame(
                    registers, bg="#69737d", width=2, height=64
                ).pack(side="left", fill="y", padx=12, pady=3)
            display = LedRegister(registers, name)
            display.pack(side="left", anchor="n", padx=2)
            self.register_leds[name] = display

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

        # Address and data remain compact numeric readouts; they mirror the switches.
        io_frame = tk.Frame(panel, bg="#252a30")
        io_frame.pack(fill="x", pady=(7, 0))
        self.io_labels = {}
        for name in ("ADDRESS", "DATA"):
            cell = tk.Frame(io_frame, bg="#11161b", padx=8, pady=4)
            cell.pack(side="left", padx=(0, 6))
            tk.Label(
                cell, text=name, bg="#11161b", fg="#aeb7c0",
                font=("TkDefaultFont", 8, "bold")
            ).pack()
            value = tk.Label(
                cell, text="00", bg="#11161b", fg="#8fe388",
                font=("TkFixedFont", 13, "bold"), width=4
            )
            value.pack()
            self.io_labels[name] = value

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
        frame.pack_propagate(True)
        frame.configure(pady=4)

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

        return frame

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

    def open_program_loader(self):
        window = tk.Toplevel(self.root)
        window.title("Load program into RAM")
        window.configure(bg="#252a30")
        window.resizable(True, True)
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="START ADDRESS (HEX)",
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 4))

        address_entry = tk.Entry(
            window,
            width=10,
            font=("TkFixedFont", 12)
        )
        address_entry.insert(0, f"{self.read_switches(self.address_switches):02X}")
        address_entry.pack(anchor="w", padx=12)

        tk.Label(
            window,
            text="PROGRAM BYTES (HEX) — spaces or new lines are fine",
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 4))

        program_text = tk.Text(
            window,
            width=48,
            height=12,
            bg="#11161b",
            fg="#8fe388",
            insertbackground="#ffffff",
            font=("TkFixedFont", 11),
            wrap="word"
        )
        program_text.pack(fill="both", expand=True, padx=12)

        tk.Label(
            window,
            text="You can use spaces, commas, newlines, and $ or 0x prefixes.",
            bg="#252a30",
            fg="#aeb7c0"
        ).pack(anchor="w", padx=12, pady=(6, 0))

        def load():
            try:
                address_text = address_entry.get().strip()
                start_address = int(
                    address_text.removeprefix("$").removeprefix("0x").removeprefix("0X"),
                    16
                )

                if not 0 <= start_address < RAM_SIZE:
                    raise ValueError("Start address must be between $00 and $FF.")

                # Allow semicolon comments, one or more bytes per line.
                tokens = []
                for line in program_text.get("1.0", "end").splitlines():
                    line = line.split(";", 1)[0]
                    tokens.extend(line.replace(",", " ").split())

                if not tokens:
                    raise ValueError("Please enter at least one byte.")

                values = []
                for token in tokens:
                    cleaned = token.removeprefix("$").removeprefix("0x").removeprefix("0X")
                    try:
                        value = int(cleaned, 16)
                    except ValueError:
                        raise ValueError(f"'{token}' is not a valid hexadecimal byte.")

                    if not 0 <= value <= 0xFF:
                        raise ValueError(f"'{token}' is outside the byte range ($00-$FF).")

                    values.append(value)

                if start_address + len(values) > RAM_SIZE:
                    raise ValueError(
                        f"Program does not fit: {len(values)} bytes from "
                        f"${start_address:02X} would exceed RAM address $FF."
                    )

                # Only write after all input has been validated.
                for offset, value in enumerate(values):
                    self.cpu.memory[start_address + offset] = value

                next_address = (start_address + len(values)) & 0xFF
                self.set_switches(self.address_switches, next_address)
                self.refresh()
                self.message.set(
                    f"Loaded {len(values)} bytes at ${start_address:02X}-"
                    f"${start_address + len(values) - 1:02X}"
                )
                window.destroy()

            except ValueError as error:
                messagebox.showerror("Could not load program", str(error), parent=window)

        button_row = tk.Frame(window, bg="#252a30")
        button_row.pack(fill="x", padx=12, pady=12)

        tk.Button(
            button_row,
            text="LOAD INTO MEMORY",
            command=load,
            bg="#f0c75e",
            fg="#252a30",
            activebackground="#ffe08a",
            relief="raised",
            padx=12,
            pady=6
        ).pack(side="right")

        address_entry.focus_set()

    def open_memory_viewer(self):
        """Open a live, read-only view of all 256 bytes of RAM."""
        if self.memory_window is not None and self.memory_window.winfo_exists():
            self.memory_window.deiconify()
            self.memory_window.lift()
            self.refresh_memory_view()
            return

        window = tk.Toplevel(self.root)
        self.memory_window = window
        window.title("Tiny 8 - RAM contents")
        window.configure(bg="#252a30")
        window.resizable(False, False)
        window.transient(self.root)

        tk.Label(
            window,
            text="RAM — 256 BYTES",
            bg="#252a30",
            fg="#f0c75e",
            font=("TkDefaultFont", 14, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 2))

        tk.Label(
            window,
            text="Addresses $00–$FF · values shown in hexadecimal · updates while the CPU runs",
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 9)
        ).pack(anchor="w", padx=12, pady=(0, 10))

        table = tk.Frame(window, bg="#252a30", padx=12, pady=4)
        table.pack()

        # Column headings show the low nibble; row headings show the high nibble.
        tk.Label(
            table, text="ADDR", width=5, bg="#252a30", fg="#aeb7c0",
            font=("TkFixedFont", 9, "bold")
        ).grid(row=0, column=0, padx=2, pady=2)

        for column in range(16):
            tk.Label(
                table, text=f"{column:X}", width=3,
                bg="#252a30", fg="#aeb7c0",
                font=("TkFixedFont", 9, "bold")
            ).grid(row=0, column=column + 1, padx=1, pady=2)

        self.memory_cells = {}
        for row in range(16):
            base_address = row * 16
            tk.Label(
                table, text=f"${base_address:02X}", width=5,
                bg="#252a30", fg="#aeb7c0",
                font=("TkFixedFont", 9, "bold")
            ).grid(row=row + 1, column=0, padx=2, pady=1)

            for column in range(16):
                address = base_address + column
                cell = tk.Label(
                    table, text="00", width=3,
                    bg="#11161b", fg="#8fe388",
                    font=("TkFixedFont", 9), padx=2, pady=2
                )
                cell.grid(row=row + 1, column=column + 1, padx=1, pady=1)
                self.memory_cells[address] = cell

        tk.Label(
            window,
            text="The highlighted byte is the address currently pointed to by PC.",
            bg="#252a30",
            fg="#aeb7c0",
            font=("TkDefaultFont", 8)
        ).pack(anchor="w", padx=12, pady=(8, 12))

        window.protocol("WM_DELETE_WINDOW", self.close_memory_viewer)
        self.refresh_memory_view()

    def close_memory_viewer(self):
        if self.memory_window is not None:
            self.memory_window.destroy()
        self.memory_window = None
        self.memory_cells = {}

    def refresh_memory_view(self):
        """Update the RAM table, including the current PC location."""
        if self.memory_window is None or not self.memory_window.winfo_exists():
            return

        for address, cell in self.memory_cells.items():
            cell.config(
                text=f"{self.cpu.memory[address]:02X}",
                bg="#604b20" if address == self.cpu.pc else "#11161b",
                fg="#fff0b0" if address == self.cpu.pc else "#8fe388"
            )

    def open_io_console(self):
        """Open the text output display and keyboard input window."""
        if self.console_window is not None and self.console_window.winfo_exists():
            self.console_window.deiconify()
            self.console_window.lift()
            self.refresh_console()
            return

        window = tk.Toplevel(self.root)
        self.console_window = window
        window.title("Tiny 8 - I/O console")
        window.configure(bg="#252a30")
        window.geometry("560x340")
        window.transient(self.root)

        tk.Label(
            window,
            text="TINY 8 — I/O CONSOLE",
            bg="#252a30", fg="#f0c75e",
            font=("TkDefaultFont", 13, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 3))

        tk.Label(
            window,
            text="Program output appears below. Hold a key while this window is focused; its ASCII value is available at memory address $FE.",
            bg="#252a30", fg="#aeb7c0",
            wraplength=530, justify="left"
        ).pack(anchor="w", padx=12, pady=(0, 8))

        self.console_text = tk.Text(
            window, bg="#11161b", fg="#8fe388",
            insertbackground="#ffffff",
            font=("TkFixedFont", 12), wrap="word",
            height=12
        )
        self.console_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self.console_text.bind("<KeyPress>", self.handle_console_key)
        self.console_text.bind("<KeyRelease>", self.handle_console_key_release)

        footer = tk.Frame(window, bg="#252a30")
        footer.pack(fill="x", padx=12, pady=(0, 10))

        self.input_status = tk.StringVar(value="KEYBOARD ($FE): 00")
        tk.Label(
            footer, textvariable=self.input_status,
            bg="#252a30", fg="#aeb7c0"
        ).pack(side="left")

        tk.Button(
            footer, text="CLEAR OUTPUT",
            command=self.clear_console,
            bg="#3b4651", fg="#ffffff",
            activebackground="#526170"
        ).pack(side="right")

        window.protocol("WM_DELETE_WINDOW", self.close_io_console)
        self.refresh_console()
        self.console_text.focus_set()

    def close_io_console(self):
        if self.console_window is not None:
            self.console_window.destroy()
        self.console_window = None
        self.console_text = None
        self.input_status = None

    def clear_console(self):
        if self.console_text is not None:
            self.console_text.delete("1.0", "end")
        self.cpu.output_buffer.clear()
        self.output_position = 0

    def set_keyboard_from_event(self, event):
        """Expose the currently held ASCII key through memory address $FE."""
        if event.char and len(event.char) == 1 and ord(event.char) < 128:
            self.cpu.keyboard_value = ord(event.char)
            self.cpu.keyboard_keysym = event.keysym
            self.cpu.memory[IO_KEYBOARD] = self.cpu.keyboard_value
        self.refresh_keyboard_status()
        self.refresh_memory_view()

    def handle_console_key(self, event):
        self.set_keyboard_from_event(event)
        # Keep keystrokes out of the output-only console text area.
        return "break"

    def handle_console_key_release(self, event):
        if event.keysym == self.cpu.keyboard_keysym:
            self.cpu.keyboard_value = 0
            self.cpu.keyboard_keysym = None
            self.cpu.memory[IO_KEYBOARD] = 0
        self.refresh_keyboard_status()
        self.refresh_memory_view()
        return "break"

    def refresh_keyboard_status(self):
        if self.input_status is not None:
            self.input_status.set(
                f"KEYBOARD ($FE): {self.cpu.keyboard_value:02X}"
            )

    def refresh_console(self):
        """Append newly written output bytes to the text display."""
        if self.console_text is not None and self.console_text.winfo_exists():
            new_bytes = self.cpu.output_buffer[self.output_position:]
            if new_bytes:
                rendered = []
                for value in new_bytes:
                    if value in (10, 13):
                        rendered.append("\n")
                    elif value == 9:
                        rendered.append("\t")
                    elif 32 <= value <= 126:
                        rendered.append(chr(value))
                    elif value == 8:
                        rendered.append("\b")
                    else:
                        rendered.append(f"<{value:02X}>")

                self.console_text.insert("end", "".join(rendered))
                self.console_text.see("end")
                self.output_position = len(self.cpu.output_buffer)

            self.refresh_keyboard_status()

    def open_framebuffer(self):
        """Open a 16x16 monochrome display backed by RAM $C0-$DF."""
        if self.framebuffer_window is not None and self.framebuffer_window.winfo_exists():
            self.framebuffer_window.deiconify()
            self.framebuffer_window.lift()
            self.refresh_framebuffer()
            return

        window = tk.Toplevel(self.root)
        self.framebuffer_window = window
        window.title("Tiny 8 - Framebuffer")
        window.configure(bg="#252a30")
        window.resizable(False, False)

        tk.Label(
            window,
            text="TINY 8 — 16 × 16 DISPLAY",
            bg="#252a30", fg="#f0c75e",
            font=("TkDefaultFont", 13, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 3))

        tk.Label(
            window,
            text="RAM $C0-$DF · 1 bit per pixel · 1 = on · 0 = off",
            bg="#252a30", fg="#aeb7c0",
            font=("TkDefaultFont", 9)
        ).pack(anchor="w", padx=12, pady=(0, 10))

        pixel_size = 20
        canvas = tk.Canvas(
            window,
            width=SCREEN_WIDTH * pixel_size,
            height=SCREEN_HEIGHT * pixel_size,
            bg="#080d0a",
            highlightthickness=2,
            highlightbackground="#69737d",
            takefocus=True
        )
        canvas.pack(padx=12, pady=(0, 12))
        self.framebuffer_canvas = canvas

        self.framebuffer_pixels = []
        for row in range(SCREEN_HEIGHT):
            for column in range(SCREEN_WIDTH):
                x0 = column * pixel_size
                y0 = row * pixel_size
                pixel = canvas.create_rectangle(
                    x0, y0, x0 + pixel_size, y0 + pixel_size,
                    fill="#101a13", outline="#26352a", width=1
                )
                self.framebuffer_pixels.append(pixel)

        canvas.bind("<KeyPress>", self.handle_framebuffer_key)
        canvas.bind("<KeyRelease>", self.handle_framebuffer_key_release)
        canvas.bind("<Button-1>", lambda event: canvas.focus_set())
        window.protocol("WM_DELETE_WINDOW", self.close_framebuffer)
        canvas.focus_set()
        self.refresh_framebuffer()

    def handle_framebuffer_key(self, event):
        self.set_keyboard_from_event(event)

    def handle_framebuffer_key_release(self, event):
        if event.keysym == self.cpu.keyboard_keysym:
            self.cpu.keyboard_value = 0
            self.cpu.keyboard_keysym = None
            self.cpu.memory[IO_KEYBOARD] = 0
        self.refresh_keyboard_status()
        self.refresh_memory_view()

    def close_framebuffer(self):
        if self.framebuffer_window is not None:
            self.framebuffer_window.destroy()
        self.framebuffer_window = None
        self.framebuffer_canvas = None
        self.framebuffer_pixels = []

    def refresh_framebuffer(self):
        """Render RAM $C0-$DF as 256 monochrome pixels."""
        if (self.framebuffer_canvas is None
                or not self.framebuffer_canvas.winfo_exists()):
            return

        for row in range(SCREEN_HEIGHT):
            for column in range(SCREEN_WIDTH):
                byte_offset = row * (SCREEN_WIDTH // PIXELS_PER_BYTE)
                byte_offset += column // PIXELS_PER_BYTE
                address = FRAMEBUFFER_START + byte_offset
                bit_position = 7 - (column % PIXELS_PER_BYTE)
                is_on = (self.cpu.memory[address] >> bit_position) & 1
                pixel_index = row * SCREEN_WIDTH + column
                self.framebuffer_canvas.itemconfig(
                    self.framebuffer_pixels[pixel_index],
                    fill="#8fe388" if is_on else "#101a13"
                )

    def open_assembler(self):
        """Assemble Tiny 8 mnemonics and load the resulting bytes into RAM."""
        window = tk.Toplevel(self.root)
        window.title("Tiny 8 Assembler")
        window.configure(bg="#252a30")
        window.geometry("760x650")
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="START ADDRESS (HEX)",
            bg="#252a30", fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 4))

        address_entry = tk.Entry(window, width=10, font=("TkFixedFont", 12))
        address_entry.insert(0, f"{self.read_switches(self.address_switches):02X}")
        address_entry.pack(anchor="w", padx=12)

        tk.Label(
            window,
            text="ASSEMBLY SOURCE",
            bg="#252a30", fg="#aeb7c0",
            font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(12, 4))

        source = tk.Text(
            window, width=72, height=18,
            bg="#11161b", fg="#8fe388", insertbackground="#ffffff",
            font=("TkFixedFont", 11), wrap="none"
        )
        source.pack(fill="both", expand=True, padx=12)

        help_text = (
            "Instructions: LDA #value, LDB #value, ADD, SUB, TAB, TBA, "
            "STA address, LDM address, JMP/JEQ/JNE label/address, HLT. "
            "JEQ jumps when A is zero; JNE jumps when A is non-zero. "
            "Labels end with ':'. "
            "I/O: LDM $FD checks keyboard-ready, LDM $FE reads a key, "
            "STA $FF displays a character. "
            "Numbers: $10 or 0x10 for hex; plain numbers are decimal. "
            "Comments start with ';'."
        )
        tk.Label(
            window, text=help_text, justify="left", wraplength=720,
            bg="#252a30", fg="#aeb7c0"
        ).pack(anchor="w", padx=12, pady=(7, 4))

        result_var = tk.StringVar(value="Ready to assemble.")
        tk.Label(
            window, textvariable=result_var, anchor="w", justify="left",
            bg="#11161b", fg="#d7e0e8", padx=8, pady=7,
            font=("TkFixedFont", 9)
        ).pack(fill="x", padx=12, pady=(4, 0))

        def parse_number(token, labels, line_number):
            token = token.strip()
            if token.startswith("$"):
                value = int(token[1:], 16)
            elif token.lower().startswith("0x"):
                value = int(token[2:], 16)
            elif token.isdigit():
                value = int(token, 10)
            elif token.lower() in labels:
                value = labels[token.lower()]
            else:
                raise ValueError(f"Line {line_number}: unknown label or number '{token}'.")
            if not 0 <= value <= 0xFF:
                raise ValueError(f"Line {line_number}: value '{token}' is outside $00-$FF.")
            return value

        def assemble(text, start_address):
            # First pass: remove comments, collect labels and determine byte addresses.
            statements = []
            labels = {}
            address = start_address

            for line_number, raw_line in enumerate(text.splitlines(), start=1):
                line = raw_line.split(";", 1)[0].strip()
                if not line:
                    continue

                if ":" in line:
                    label_text, remainder = line.split(":", 1)
                    label = label_text.strip().lower()
                    if not label or not (label[0].isalpha() or label[0] == "_") or not all(
                        char.isalnum() or char == "_" for char in label
                    ):
                        raise ValueError(f"Line {line_number}: invalid label '{label_text}'.")
                    if label in labels:
                        raise ValueError(f"Line {line_number}: duplicate label '{label_text}'.")
                    if not 0 <= address <= 0xFF:
                        raise ValueError(f"Line {line_number}: program extends beyond RAM.")
                    labels[label] = address
                    line = remainder.strip()
                    if not line:
                        continue

                parts = line.replace(",", " ").split()
                mnemonic = parts[0].upper()
                if mnemonic not in {info[0] for info in INSTRUCTIONS.values()}:
                    raise ValueError(f"Line {line_number}: unknown instruction '{parts[0]}'.")
                operand_count = next(count for name, count in INSTRUCTIONS.values() if name == mnemonic)
                if len(parts) != operand_count + 1:
                    expected = "an operand" if operand_count else "no operand"
                    raise ValueError(f"Line {line_number}: {mnemonic} expects {expected}.")
                operand_token = parts[1] if operand_count else None
                if mnemonic in ("LDA", "LDB"):
                    if operand_token.startswith("#"):
                        operand_token = operand_token[1:]
                    elif operand_token.startswith("$") or operand_token.lower().startswith("0x"):
                        # Hex literals are accepted with or without the immediate marker.
                        pass
                elif operand_token and operand_token.startswith("#"):
                    raise ValueError(f"Line {line_number}: '#' is only used for LDA/LDB immediate values.")

                statements.append((line_number, address, mnemonic, operand_token))
                address += 1 + operand_count
                if address > RAM_SIZE:
                    raise ValueError(f"Line {line_number}: program extends beyond RAM.")

            # Second pass: resolve numeric operands and labels into machine bytes.
            output = []
            for line_number, instruction_address, mnemonic, operand_token in statements:
                opcode = next(op for op, (name, _) in INSTRUCTIONS.items() if name == mnemonic)
                output.append(opcode)
                if operand_token is not None:
                    try:
                        output.append(parse_number(operand_token, labels, line_number))
                    except ValueError as error:
                        raise ValueError(str(error))
            if not output:
                raise ValueError("There are no instructions to assemble.")
            if start_address + len(output) > RAM_SIZE:
                raise ValueError("Program does not fit in RAM (address $FF is the last byte).")
            return output, labels

        def do_assemble(load_into_memory):
            try:
                address_text = address_entry.get().strip()
                if address_text.startswith("$"):
                    start_address = int(address_text[1:], 16)
                elif address_text.lower().startswith("0x"):
                    start_address = int(address_text, 16)
                else:
                    start_address = int(address_text, 16)
                if not 0 <= start_address < RAM_SIZE:
                    raise ValueError("Start address must be between $00 and $FF.")

                machine_code, labels = assemble(source.get("1.0", "end"), start_address)
                preview = " ".join(f"{byte:02X}" for byte in machine_code)
                if load_into_memory:
                    if self.running:
                        self.stop()
                    for offset, byte in enumerate(machine_code):
                        self.cpu.memory[start_address + offset] = byte
                    next_address = start_address + len(machine_code)
                    self.set_switches(self.address_switches, next_address & 0xFF)
                    self.refresh()
                    self.message.set(
                        f"Assembled and loaded {len(machine_code)} bytes at "
                        f"${start_address:02X}-${start_address + len(machine_code) - 1:02X}"
                    )
                    result_var.set(f"Loaded {len(machine_code)} bytes: {preview}")
                    messagebox.showinfo(
                        "Assembly successful",
                        f"Assembled {len(machine_code)} bytes and loaded them into RAM.\n\n"
                        f"Machine code:\n{preview}\n\n"
                        f"Labels: {', '.join(f'{name}=${value:02X}' for name, value in labels.items()) or '(none)'}",
                        parent=window
                    )
                else:
                    result_var.set(f"{len(machine_code)} bytes: {preview}")
            except (ValueError, StopIteration) as error:
                messagebox.showerror("Assembly error", str(error), parent=window)

        buttons = tk.Frame(window, bg="#252a30")
        buttons.pack(fill="x", padx=12, pady=12)
        tk.Button(
            buttons, text="ASSEMBLE & LOAD INTO RAM",
            command=lambda: do_assemble(True),
            bg="#f0c75e", fg="#252a30", activebackground="#ffe08a",
            padx=12, pady=6
        ).pack(side="right")
        tk.Button(
            buttons, text="CHECK / PREVIEW",
            command=lambda: do_assemble(False),
            bg="#3b4651", fg="#ffffff", activebackground="#526170",
            padx=12, pady=6
        ).pack(side="right", padx=(0, 6))

        source.insert("1.0", "Example:\n  lda #1\n  ldb #1\nloop:\n  sta $20\n  sta $23\n  add\n  sta $22\n  ldm $20\n  tab\n  LDm $22\n  JMP loop")
        source.focus_set()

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
            # Run a batch of instructions without an artificial delay between
            # individual steps. Yield periodically so Tk can process input,
            # redraw the framebuffer, and keep the front panel responsive.
            result = None
            for _ in range(RUN_BATCH_SIZE):
                result = self.cpu.step()
                if self.cpu.halted:
                    break

            if result is not None:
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
            self.refresh()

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

        for name in ("A", "B", "PC"):
            self.register_leds[name].set_value(values[name])

        for name in ("ADDRESS", "DATA"):
            self.io_labels[name].config(text=f"{values[name]:02X}")

        self.refresh_memory_view()
        self.refresh_console()
        self.refresh_framebuffer()


if __name__ == "__main__":
    root = tk.Tk()
    Tiny8Panel(root)
    root.mainloop()

