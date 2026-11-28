import math


class SDS6ControlPanel:
    """Shared Tk window for the SDS6 controls and displays."""

    POTENTIOMETER_START_ANGLE = 315
    POTENTIOMETER_SWEEP = 270
    POTENTIOMETER_SIZE = 64
    POTENTIOMETER_CENTER = POTENTIOMETER_SIZE / 2
    POTENTIOMETER_POINTER_LENGTH = 22

    def __init__(self, keypad, seven_segment, matrix_display, matrix_switch, keyboard):
        self.keypad = keypad
        self.seven_segment = seven_segment
        self.matrix_display = matrix_display
        self.matrix_switch = matrix_switch
        self.keyboard = keyboard
        self._started = False
        self._root = None
        self._tk = None
        self._buttons = {}
        self._segments = []
        self._canvas = None
        self._green_led_canvas = None
        self._green_led = None
        self._matrix_canvas = None
        self._matrix_leds = []
        self._horizontal_switch_canvas = None
        self._vertical_switch_canvas = None
        self._horizontal_switches = []
        self._vertical_switches = []
        self._keyboard_buttons = []
        self._keyboard_leds = []
        self._potentiometer_values = [128, 128]
        self._potentiometer_widgets = []
        self.on_potentiometer = None        # callback(coarse, fine) when a pot moves
        self.midi_monitor = None            # MidiMonitor: shown in the MIDI OUT strip
        self._midi_text = None
        self._midi_count = None

    def run(self):
        """Run the shared Tk event loop on the caller's main thread."""
        if self._started:
            return

        self._started = True
        self._run()

    def _run(self):
        try:
            import tkinter as tk

            self._tk = tk
            self._root = tk.Tk()
            self._root.title("SDS6 Controls")
            self._root.configure(bg="#000000")
            self._root.resizable(False, False)

            container = tk.Frame(self._root, padx=10, pady=10, bg="#000000")
            container.pack()

            matrix_frame = tk.LabelFrame(
                container, text="LED Matrix", padx=8, pady=8, bg="#000000", fg="#ffffff"
            )
            matrix_frame.grid(
                row=0, column=0, columnspan=3, sticky="ew", pady=(0, 10)
            )
            self._build_matrix(matrix_frame)

            keypad_frame = tk.LabelFrame(
                container, text="KEYPAD", padx=8, pady=8, bg="#000000", fg="#ffffff"
            )
            keypad_frame.grid(row=2, column=2, sticky="nsew", pady=(10, 0))

            keypad_body = tk.Frame(keypad_frame, bg="#000000")
            keypad_body.pack()

            display_frame = tk.Frame(keypad_body, bg="#000000")
            display_frame.grid(row=0, column=2)
            self._build_display(display_frame)

            green_led_canvas = self._build_green_led(keypad_body)
            green_led_canvas.grid(row=0, column=1, sticky="n", padx=(0, 8))

            keypad_controls = tk.Frame(keypad_body, bg="#000000")
            keypad_controls.grid(row=1, column=1, columnspan=2, pady=(10, 0))
            self._build_keypad(keypad_controls)

            keyboard_frame = tk.Frame(container, padx=0, pady=0, bg="#000000")
            keyboard_frame.grid(row=2, column=0, sticky="n", pady=(10, 0))
            self._build_keyboard(keyboard_frame)

            potentiometer_frame = tk.LabelFrame(
                container, text="TEMPO", padx=8, pady=8, bg="#000000", fg="#ffffff"
            )
            potentiometer_frame.grid(row=2, column=1, sticky="nsew", pady=(10, 0))
            self._build_potentiometers(potentiometer_frame)
            for index, value in enumerate(self._potentiometer_values):
                self._set_potentiometer(index, value)       # draw the pointers at the start values

            if self.midi_monitor is not None:
                midi_frame = tk.LabelFrame(
                    container, text="MIDI OUT", padx=8, pady=4, bg="#000000", fg="#ffffff"
                )
                midi_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
                self._build_midi_monitor(midi_frame)

            self._root.protocol("WM_DELETE_WINDOW", self._root.destroy)
            self._refresh()
            self._root.mainloop()
        except Exception:
            # The emulator remains usable in headless environments.
            self._root = None

    def _build_keypad(self, parent):
        for row, key_row in enumerate(self.keypad.TELEPHONE_LAYOUT):
            for column, key in enumerate(key_row):
                options = {"text": key, "width": 4, "height": 2}
                if key in "0123456789":
                    options["command"] = lambda value=key: self.keypad.press_key(value)
                else:
                    options["state"] = self._tk.DISABLED

                button = self._tk.Button(
                    parent,
                    bg="#000000",
                    fg="#ffffff",
                    activebackground="#000000",
                    activeforeground="#ffffff",
                    highlightbackground="#000000",
                    **options,
                )
                button.grid(row=row, column=column, padx=2, pady=2)
                self._buttons[key] = button

    def _build_keyboard(self, parent):
        for row in range(self.keyboard.ROWS):
            row_frame = self._tk.Frame(parent, bg="#000000")
            row_frame.pack()
            for column in range(self.keyboard.COLUMNS):
                switch_index = row * self.keyboard.COLUMNS + column
                group = self._tk.Frame(
                    row_frame,
                    width=76,
                    height=86,
                    borderwidth=0,
                    relief=self._tk.FLAT,
                    padx=3,
                    pady=3,
                    background="#000000",
                )
                group.grid(row=0, column=column, padx=2, pady=2)
                group.pack_propagate(False)
                group.grid_propagate(False)

                led_canvas = self._tk.Canvas(
                    group,
                    width=28,
                    height=12,
                    background="#000000",
                    highlightthickness=0,
                )
                led_canvas.pack(pady=(2, 0))
                if switch_index in (9, 19):
                    led_items = (
                        led_canvas.create_oval(
                            10,
                            2,
                            17,
                            9,
                            fill="#d0c020" if switch_index == 19 else "#406040",
                            outline="#101010",
                        ),
                    )
                else:
                    led_items = (
                        led_canvas.create_oval(
                            3, 2, 10, 9, fill="#602020", outline="#101010"
                        ),
                        led_canvas.create_oval(
                            17, 2, 24, 9, fill="#406040", outline="#101010"
                        ),
                    )

                button = self._tk.Button(
                    group,
                    width=4,
                    height=2,
                    bg="#000000",
                    fg="#ffffff",
                    background=self.keyboard.SWITCH_CONFIG[switch_index][4],
                    activebackground=self.keyboard.SWITCH_CONFIG[switch_index][4],
                    command=lambda value=switch_index: self.keyboard.toggle_switch(value),
                )
                button.pack()
                self._tk.Label(
                    group,
                    text=self.keyboard.SWITCH_CONFIG[switch_index][0],
                    background="#000000",
                    foreground="#ffffff",
                    width=14,
                    wraplength=80,
                ).pack()
                self._keyboard_buttons.append(button)
                self._keyboard_leds.append((led_canvas, led_items))

    def _build_potentiometers(self, parent):
        for index, label in enumerate(("COARSE", "FINE")):
            self._tk.Label(parent, text=label, bg="#000000", fg="#ffffff").pack()
            canvas = self._tk.Canvas(
                parent,
                width=self.POTENTIOMETER_SIZE,
                height=self.POTENTIOMETER_SIZE,
                background="#000000",
                highlightthickness=0,
            )
            canvas.pack(pady=(0, 8) if index == 0 else 0)
            canvas.create_oval(6, 6, 58, 58, fill="#d9d9d9", outline="#151515")
            pointer = canvas.create_line(
                self.POTENTIOMETER_CENTER,
                self.POTENTIOMETER_CENTER,
                self.POTENTIOMETER_CENTER + 16,
                self.POTENTIOMETER_CENTER + 16,
                fill="#000000",
                width=3,
            )
            self._potentiometer_widgets.append((canvas, pointer))
            canvas.bind(
                "<Button-1>",
                lambda event, value_index=index: self._rotate_potentiometer(
                    value_index, event
                ),
            )
            canvas.bind(
                "<B1-Motion>",
                lambda event, value_index=index: self._rotate_potentiometer(
                    value_index, event
                ),
            )

    def _rotate_potentiometer(self, index, event):
        center = self.POTENTIOMETER_CENTER
        angle = math.degrees(math.atan2(center - event.y, event.x - center))
        if angle < 0:
            angle += 360
        if angle < self.POTENTIOMETER_START_ANGLE:
            angle += 360
        end_angle = self.POTENTIOMETER_START_ANGLE + self.POTENTIOMETER_SWEEP
        angle = max(self.POTENTIOMETER_START_ANGLE, min(end_angle, angle))
        value = round(
            (angle - self.POTENTIOMETER_START_ANGLE)
            * 255
            / self.POTENTIOMETER_SWEEP
        )
        self._set_potentiometer(index, value)

    def _set_potentiometer(self, index, value):
        self._potentiometer_values[index] = int(float(value))
        if self.on_potentiometer:
            self.on_potentiometer(*self._potentiometer_values)
        if index >= len(self._potentiometer_widgets):
            return
        canvas, pointer = self._potentiometer_widgets[index]
        angle = math.radians(
            self.POTENTIOMETER_START_ANGLE
            + self._potentiometer_values[index]
            * self.POTENTIOMETER_SWEEP
            / 255
        )
        endpoint = (
            self.POTENTIOMETER_CENTER
            + self.POTENTIOMETER_POINTER_LENGTH * math.cos(angle),
            self.POTENTIOMETER_CENTER
            - self.POTENTIOMETER_POINTER_LENGTH * math.sin(angle),
        )
        canvas.coords(
            pointer,
            self.POTENTIOMETER_CENTER,
            self.POTENTIOMETER_CENTER,
            *endpoint,
        )

    def get_potentiometer_values(self):
        """Return the current values of the two potentiometers."""
        return tuple(self._potentiometer_values)

    def _build_display(self, parent):
        scale = 0.35
        self._canvas = self._tk.Canvas(
            parent,
            width=84,
            height=64,
            background="#151515",
            highlightthickness=0,
        )
        self._canvas.pack()

        for digit in range(self.seven_segment.DIGIT_COUNT):
            x_offset = (15 + digit * 115) * scale
            y_offset = 20 * scale
            lines = {
                "a": ((x_offset + 20 * scale, y_offset), (x_offset + 75 * scale, y_offset)),
                "b": ((x_offset + 80 * scale, y_offset + 8 * scale), (x_offset + 80 * scale, y_offset + 68 * scale)),
                "c": ((x_offset + 80 * scale, y_offset + 82 * scale), (x_offset + 80 * scale, y_offset + 142 * scale)),
                "d": ((x_offset + 20 * scale, y_offset + 150 * scale), (x_offset + 75 * scale, y_offset + 150 * scale)),
                "e": ((x_offset + 15 * scale, y_offset + 82 * scale), (x_offset + 15 * scale, y_offset + 142 * scale)),
                "f": ((x_offset + 15 * scale, y_offset + 8 * scale), (x_offset + 15 * scale, y_offset + 68 * scale)),
                "g": ((x_offset + 20 * scale, y_offset + 75 * scale), (x_offset + 75 * scale, y_offset + 75 * scale)),
            }
            digit_segments = {}
            for name, (start, end) in lines.items():
                digit_segments[name] = self._canvas.create_line(
                    *start, *end, fill="#3a1010", width=4
                )
            digit_segments["dp"] = self._canvas.create_oval(
                x_offset + 87 * scale,
                y_offset + 140 * scale,
                x_offset + 99 * scale,
                y_offset + 152 * scale,
                fill="#3a1010",
                outline="",
            )
            self._segments.append(digit_segments)

    def _build_green_led(self, parent):
        self._green_led_canvas = self._tk.Canvas(
            parent,
            width=50,
            height=50,
            background=parent.cget("background"),
            highlightthickness=0,
        )
        self._green_led = self._green_led_canvas.create_oval(
            21, 21, 30, 30, fill="#406040", outline="#203020"
        )
        return self._green_led_canvas

    def _click_matrix_led(self, event, cell_size):
        column = int(event.x // cell_size)
        row = int(event.y // cell_size)                 # 0 = top row = channel 1
        if 0 <= column < self.matrix_display.WIDTH and 0 <= row < self.matrix_display.HEIGHT:
            self.matrix_switch.press_led(column, row)

    def _build_matrix(self, parent):
        cell_size = 32
        matrix_body = self._tk.Frame(parent, bg="#000000")
        matrix_body.pack()
        vertical_frame = self._tk.Frame(matrix_body, bg="#000000")
        vertical_frame.grid(row=0, column=0)
        self._vertical_switch_canvas = self._tk.Canvas(
            vertical_frame,
            width=cell_size + 24,
            height=self.matrix_switch.HEIGHT * cell_size,
            background="#000000",
            highlightthickness=0,
        )
        self._vertical_switch_canvas.pack()
        for row in range(self.matrix_switch.HEIGHT - 1, -1, -1):
            display_row = self.matrix_switch.HEIGHT - 1 - row
            switch_number = display_row + 1
            switch = self._vertical_switch_canvas.create_rectangle(
                2,
                display_row * cell_size + 2,
                cell_size - 2,
                (display_row + 1) * cell_size - 2,
                fill="#ffffff",
                outline="#101010",
            )
            self._vertical_switch_canvas.create_text(
                cell_size + 8,
                display_row * cell_size + (cell_size / 2),
                text=str(switch_number),
                anchor="w",
                fill="#dfe6eb",
                font=("TkDefaultFont", 9, "bold"),
            )
            self._vertical_switches.append((row, switch))
            self._vertical_switch_canvas.tag_bind(
                switch,
                "<Button-1>",
                lambda event, value=row: self.matrix_switch.select_vertical(value),
            )

        self._matrix_canvas = self._tk.Canvas(
            matrix_body,
            width=self.matrix_display.WIDTH * cell_size + 6,
            height=self.matrix_display.HEIGHT * cell_size + 6,
            background="#202020",
            highlightthickness=0,
        )
        self._matrix_canvas.grid(row=0, column=1)
        self._matrix_leds = [
            [
                self._matrix_canvas.create_oval(
                    column * cell_size + 3,
                    row * cell_size + 3,
                    column * cell_size + cell_size - 3,
                    row * cell_size + cell_size - 3,
                    fill="#602020",
                    outline="#101010",
                )
                for column in range(self.matrix_display.WIDTH)
            ]
            for row in range(self.matrix_display.HEIGHT)
        ]
        # Clicking an LED toggles that hit: the same key as holding the row's channel button
        # and pressing the column's position button.
        self._matrix_canvas.bind(
            "<Button-1>",
            lambda event: self._click_matrix_led(event, cell_size),
        )

        horizontal_frame = self._tk.Frame(matrix_body, bg="#000000")
        horizontal_frame.grid(row=1, column=1)
        self._horizontal_switch_canvas = self._tk.Canvas(
            horizontal_frame,
            width=self.matrix_switch.WIDTH * cell_size + 8,
            height=cell_size + 28,
            background="#202020",
            highlightthickness=0,
        )
        self._horizontal_switch_canvas.pack()
        for column in range(self.matrix_switch.WIDTH):
            switch = self._horizontal_switch_canvas.create_rectangle(
                column * cell_size + 2,
                2,
                (column + 1) * cell_size - 2,
                cell_size - 2,
                fill="#0000ff" if column % 4 == 0 else "#ffffff",
                outline="#101010",
            )
            self._horizontal_switch_canvas.create_text(
                column * cell_size + (cell_size / 2),
                cell_size + 12,
                text=str(column + 1),
                anchor="n",
                fill="#dfe6eb",
                font=("TkDefaultFont", 8, "bold"),
            )
            self._horizontal_switches.append(switch)
            self._horizontal_switch_canvas.tag_bind(
                switch,
                "<Button-1>",
                lambda event, value=column: self.matrix_switch.press_horizontal(value),
            )

    def _build_midi_monitor(self, parent):
        tk = self._tk
        text = tk.Text(parent, height=7, width=100, bg="#101010", fg="#40ff80",
                       insertbackground="#40ff80", font=("Consolas", 9), relief="flat",
                       state="disabled")
        scroll = tk.Scrollbar(parent, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.grid(row=0, column=0, sticky="ew")
        scroll.grid(row=0, column=1, sticky="ns")
        side = tk.Frame(parent, bg="#000000")
        side.grid(row=0, column=2, sticky="n", padx=(8, 0))
        self._midi_count = tk.Label(side, text="clock: 0", bg="#000000", fg="#ffffff",
                                    font=("Consolas", 9))
        self._midi_count.pack(anchor="w")
        tk.Button(side, text="Clear", width=8, command=self._clear_midi).pack(anchor="w", pady=(6, 0))
        tk.Label(side, text="MIDI on: ENTER 0\nMIDI off: ENTER 1", bg="#000000", fg="#808080",
                 justify="left", font=("Consolas", 8)).pack(anchor="w", pady=(6, 0))
        self._midi_text = text

    def _clear_midi(self):
        self._midi_text.configure(state="normal")
        self._midi_text.delete("1.0", "end")
        self._midi_text.configure(state="disabled")

    def _refresh_midi(self):
        lines = self.midi_monitor.take()
        if lines:
            text = self._midi_text
            text.configure(state="normal")
            text.insert("end", "".join(line + "\n" for line in lines))
            excess = int(text.index("end-1c").split(".")[0]) - 500
            if excess > 0:
                text.delete("1.0", f"{excess + 1}.0")
            text.see("end")
            text.configure(state="disabled")
        self._midi_count.configure(text=f"clock: {self.midi_monitor.clocks}")

    def _refresh(self):
        if self._root is None:
            return
        if self._midi_text is not None:
            self._refresh_midi()

        with self.keypad._lock:
            keypad_matrix = list(self.keypad.matrix)
            key_matrix = self.keypad.key_matrix
        for row, key_row in enumerate(key_matrix):
            for bit, key in enumerate(key_row):
                if key in self._buttons:
                    pressed = bool(keypad_matrix[row] & (1 << bit))
                    self._buttons[key].configure(
                        relief=self._tk.SUNKEN if pressed else self._tk.RAISED
                    )

        with self.seven_segment._lock:
            digits = list(self.seven_segment.digits)
            green_led = self.seven_segment.green_led
        for digit, value in enumerate(digits):
            for bit, name in enumerate(self.seven_segment.SEGMENT_NAMES):
                colour = "#ff3030" if value & (1 << bit) else "#3a1010"
                self._canvas.itemconfigure(self._segments[digit][name], fill=colour)
        self._green_led_canvas.itemconfigure(
            self._green_led,
            fill="#30d050" if green_led else "#406040",
        )

        with self.matrix_display._lock:
            columns = list(self.matrix_display.columns)
            dim = list(self.matrix_display.dim)
        for row in range(self.matrix_display.HEIGHT):
            bit = self.matrix_display.HEIGHT - 1 - row
            for column in range(self.matrix_display.WIDTH):
                mask = 1 << bit
                if not columns[column] & mask:
                    colour = "#602020"                 # off
                elif dim[column] & mask:
                    colour = "#a03030"                 # low-duty flash (loop line)
                else:
                    colour = "#ff3030"                 # hit / scan line
                self._matrix_canvas.itemconfigure(
                    self._matrix_leds[row][column], fill=colour
                )

        with self.matrix_switch._lock:
            horizontal = list(self.matrix_switch.horizontal)
            selected_vertical = self.matrix_switch.selected_vertical
        for column, switch in enumerate(self._horizontal_switches):
            self._horizontal_switch_canvas.itemconfigure(
                switch,
                fill=("#d06030" if horizontal[column]
                      else "#0000ff" if column % 4 == 0 else "#ffffff"),
            )
        for row, switch in self._vertical_switches:
            self._vertical_switch_canvas.itemconfigure(
                switch,
                fill="#d06030" if row == selected_vertical else "#ffffff",
            )

        with self.keyboard._lock:
            keyboard_switches = list(self.keyboard.switches)
            red_leds = list(self.keyboard.red_leds)
            green_leds = list(self.keyboard.green_leds)
        for index, button in enumerate(self._keyboard_buttons):
            button.configure(
                relief=self._tk.SUNKEN if keyboard_switches[index] else self._tk.RAISED
            )
            canvas, led_items = self._keyboard_leds[index]
            for led_index, led in enumerate(led_items):
                canvas.itemconfigure(
                    led,
                    fill=(
                        "#d0c020" if index == 19
                        else "#ff3030" if led_index == 0 and red_leds[index]
                        else "#602020" if led_index == 0
                        else "#30d050" if green_leds[index]
                        else "#406040"
                    ),
                )

        self._root.after(50, self._refresh)