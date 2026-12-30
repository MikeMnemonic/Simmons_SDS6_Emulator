"""Tk front panel of the SDS6, drawn on one canvas to look like the real unit.

Layout from a photo of the front panel: logo, LED matrix behind a smoked glass window with the
printed grid (pattern numbers 1-99 in rows 1-4, channel numbers between steps 16 and 17),
coloured bar markers for 6 / 8 / 9-step bars above it and beat brackets below it, channel select
keys on the left, the white channel route strip on the right, the 32 step keys (blue every 4th),
20 function keys in bracket outlines with red / green LEDs, the tempo knobs and the keypad box
with the green LED and the 2-digit display. The TAP and MIDI OUT strips (emulator extras) sit
below the panel.

Mouse: keys press their switch; clicking a matrix LED toggles that hit (channel + step);
drag a tempo knob to turn it.
"""
import math

# ---------------------------------------------------------------- colours
BG = "#1e1e20"             # panel paint
GLASS = "#0b0909"          # matrix window
GLASS_EDGE = "#3a3a3d"
PRINT = "#dcdcdc"          # white printing
PRINT_DIM = "#9a9a9a"
LOGO = "#41a6ea"
RED_MARK, BLUE_MARK, GREEN_MARK = "#d0503a", "#4a86c8", "#46a878"
KEY_COLOURS = {"white": "#ecebe4", "yellow": "#f2dc3a", "blue": "#3d9bd6", "red": "#e0342c"}
STEP_BLUE = "#4d9fcf"
PRESSED = "#e08040"        # held step key / selected channel
LED_OFF_DOT = "#3a1414"
LED_HALO, LED_CORE, LED_HOT = "#5c0f1c", "#ff3c58", "#ffc8d2"
LED_DIM_CORE = "#a02a3c"
SEG_ON, SEG_OFF = "#ff2a2a", "#2c0a0a"

# ---------------------------------------------------------------- geometry
WIDTH, HEIGHT = 1280, 718
PITCH = 30
COL_X = [190 + PITCH * c for c in range(16)] + [700 + PITCH * c for c in range(16)]
GAP_X = 670                                   # channel numbers between steps 16 and 17
ROW_Y = [190 + PITCH * r for r in range(8)]
GLASS_BOX = (162, 168, 1178, 422)
STEP_KEY_TOP = 462
FUNC_X = [80 + 62 * i for i in range(10)]
FUNC_ROWS = (548, 628)                        # key tops of the two function key rows
KEY = 30                                      # function / keypad key size
KEYPAD_X = [870 + 82 * j for j in range(5)]
KEYPAD_ROWS = (600, 652)
KNOBS = ((745, 577), (745, 647))              # COARSE, FINE centres


def _x(step):
    """Centre x of step 1..32."""
    return COL_X[step - 1]


class SDS6ControlPanel:
    """Shared Tk window for the SDS6 controls and displays."""

    POTENTIOMETER_START_ANGLE = 315
    POTENTIOMETER_SWEEP = 270
    POTENTIOMETER_POINTER_LENGTH = 14

    def __init__(self, keypad, seven_segment, matrix_display, matrix_switch, keyboard):
        self.keypad = keypad
        self.seven_segment = seven_segment
        self.matrix_display = matrix_display
        self.matrix_switch = matrix_switch
        self.keyboard = keyboard
        self._started = False
        self._root = None
        self._tk = None
        self._c = None                      # the panel canvas
        self._cache = {}                    # item -> last fill (only changed items are redrawn)
        self._keypad_faces = {}             # digit -> (item, colour)
        self._segments = []
        self._green_led = None
        self._matrix_leds = []              # [row][column] -> (halo, core, hot)
        self._step_keys = []
        self._channel_keys = []             # (row value for matrix_switch, item)
        self._keyboard_faces = []
        self._keyboard_leds = []
        self._potentiometer_values = [128, 128]
        self._potentiometer_pointers = []
        self.on_potentiometer = None        # callback(coarse, fine) when a pot moves
        self.midi_monitor = None            # MidiMonitor: shown in the MIDI OUT strip
        self._midi_text = None
        self._midi_count = None
        self.tap_inputs = None              # TapInputs: TAP strip + PC keys 1-8 (E44/F44)
        self._tap_buttons = []
        self._mouse_key = None              # the key the mouse is holding down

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
            self._root.configure(bg=BG)
            self._root.resizable(False, False)

            self._c = tk.Canvas(self._root, width=WIDTH, height=HEIGHT, background=BG,
                                highlightthickness=0)
            self._c.pack()
            self._build_panel()

            extras = tk.Frame(self._root, padx=10, bg=BG)
            extras.pack(fill="x", pady=(0, 8))
            if self.tap_inputs is not None:
                tap_frame = tk.LabelFrame(
                    extras, text="TAP (E44/F44 firmware) - PC keys 1-8", padx=8, pady=4,
                    bg=BG, fg=PRINT
                )
                tap_frame.pack(fill="x", pady=(0, 6))
                self._build_taps(tap_frame)

            if self.midi_monitor is not None:
                midi_frame = tk.LabelFrame(
                    extras, text="MIDI OUT", padx=8, pady=4, bg=BG, fg=PRINT
                )
                midi_frame.pack(fill="x")
                self._build_midi_monitor(midi_frame)

            self._root.protocol("WM_DELETE_WINDOW", self._root.destroy)
            self._refresh()
            self._root.mainloop()
        except Exception:
            # The emulator remains usable in headless environments.
            self._root = None

    # ------------------------------------------------------------ drawing helpers
    def _text(self, x, y, text, size=8, fill=PRINT, bold=True, anchor="center", family="Arial"):
        return self._c.create_text(x, y, text=text, fill=fill, anchor=anchor, justify="center",
                                   font=(family, size, "bold" if bold else "normal"))

    def _clickable(self, item, action):
        self._c.tag_bind(item, "<Button-1>", lambda event: self._mouse_down(action()))
        self._c.tag_bind(item, "<Enter>", lambda event: self._c.configure(cursor="hand2"))
        self._c.tag_bind(item, "<Leave>", lambda event: self._c.configure(cursor=""))

    def _mouse_down(self, key):
        """key: the press just made (PanelIO.press), held until the mouse button goes up."""
        self._mouse_up()
        if key:
            self.keypad.panel.hold(key)
            self._mouse_key = key

    def _mouse_up(self, event=None):
        if self._mouse_key:
            self.keypad.panel.release(self._mouse_key)
            self._mouse_key = None

    def _bracket(self, x, top, bottom, half=22, foot=4):
        """The white [ ] outline printed around each key."""
        c = self._c
        for side in (-1, 1):
            edge = x + side * half
            c.create_line(edge - side * foot, top, edge, top, edge, bottom,
                          edge - side * foot, bottom, fill=PRINT, width=1)

    def _key(self, x, top, colour, size=KEY):
        """A square key cap; returns the face item."""
        c = self._c
        c.create_rectangle(x - size / 2 + 2, top + 3, x + size / 2 + 2, top + size + 3,
                           fill="#0a0a0a", outline="")                        # shadow
        return c.create_rectangle(x - size / 2, top, x + size / 2, top + size,
                                  fill=colour, outline="#8a8a86", width=1)

    def _set(self, item, fill):
        if self._cache.get(item) != fill:
            self._cache[item] = fill
            self._c.itemconfigure(item, fill=fill)

    def _show(self, item, visible):
        key = (item, "state")
        if self._cache.get(key) != visible:
            self._cache[key] = visible
            self._c.itemconfigure(item, state="normal" if visible else "hidden")

    # ------------------------------------------------------------ the panel
    def _build_panel(self):
        c = self._c
        c.create_rectangle(1, 1, WIDTH - 2, HEIGHT - 2, outline="#2c2c2f", width=2)
        self._build_logo()
        self._build_matrix()
        self._build_keyboard()
        self._build_potentiometers()
        self._build_keypad()

    def _build_logo(self):
        c = self._c
        x0, y0, x1, y1, r = 40, 20, 470, 88, 10
        for (ax, ay), start in (((x0, y0), 90), ((x1 - 2 * r, y0), 0),
                                ((x0, y1 - 2 * r), 180), ((x1 - 2 * r, y1 - 2 * r), 270)):
            c.create_arc(ax, ay, ax + 2 * r, ay + 2 * r, start=start, extent=90,
                         style="arc", outline=LOGO)
        c.create_line(x0 + r, y0, x1 - r, y0, fill=LOGO)
        c.create_line(x0 + r, y1, x1 - r, y1, fill=LOGO)
        c.create_line(x0, y0 + r, x0, y1 - r, fill=LOGO)
        c.create_line(x1, y0 + r, x1, y1 - r, fill=LOGO)
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2 + 1, text="SIMMONS SDS6", fill=LOGO,
                      font=("Century Gothic", 38))

    def _build_matrix(self):
        c = self._c
        gx0, gy0, gx1, gy1 = GLASS_BOX

        # step numbers and the bar markers (6-step bars red, 8 blue, 9 green; R = repeat)
        for step in range(1, 33):
            self._text(_x(step), 112, str(step), 7)
        marks = ((RED_MARK, 128, ((7, "2"), (13, "3"), (19, "4"), (25, "R")), -4),
                 (GREEN_MARK, 140, ((10, "2"), (19, "3"), (28, "R")), 4),
                 (BLUE_MARK, 152, ((9, "2"), (17, "3"), (25, "4")), 2))
        for colour, y, items, offset in marks:
            for step, label in items:
                self._text(_x(step), y, label, 7, fill=colour)
                c.create_line(_x(step) + offset, y + 6, _x(step) + offset, gy0, fill=colour)
        self._text(GAP_X, 140, "◄——  MATRIX  ——►", 7)

        # glass window
        c.create_rectangle(gx0 - 3, gy0 - 3, gx1 + 3, gy1 + 3, fill=GLASS_EDGE, outline="")
        c.create_rectangle(gx0, gy0, gx1, gy1, fill=GLASS, outline="#000000")
        c.create_line(gx0 + 2, gy0 + 2, gx1 - 2, gy0 + 2, fill="#26262a")  # top reflection

        # coloured bar lines behind the grid
        for colour, _, items, offset in marks:
            for step, _ in items:
                c.create_line(_x(step) + offset, gy0 + 4, _x(step) + offset, gy1 - 4,
                              fill=colour, dash=(6, 4))

        # printed grid: dashes between the LED positions, pattern numbers 1-99 in rows 1-4
        xs = COL_X[:16] + [GAP_X] + COL_X[16:]
        for r, y in enumerate(ROW_Y):
            for a, b in zip(xs, xs[1:]):
                c.create_line(a + 8, y, b - 8, y, fill=PRINT, width=2)
            c.create_line(gx0 + 6, y, xs[0] - 8, y, fill=PRINT, width=2)
            self._text(GAP_X, y, str(r + 1), 7)
            for col, x in enumerate(COL_X):
                if r < 7:
                    c.create_line(x, y + 8, x, y + PITCH - 8, fill=PRINT, width=2)
                number = 32 * r + col + 1
                if number <= 99:
                    self._text(x, y, str(number), 7)
                else:
                    c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=LED_OFF_DOT, outline="")
        for col, x in enumerate(COL_X):
            c.create_line(x, gy0 + 4, x, ROW_Y[0] - 8, fill=PRINT, width=2)

        # the LEDs: halo + core + hot spot, hidden while off
        for r, y in enumerate(ROW_Y):
            row = []
            for x in COL_X:
                halo = c.create_oval(x - 11, y - 11, x + 11, y + 11, fill=LED_HALO, outline="")
                core = c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=LED_CORE, outline="")
                hot = c.create_oval(x - 2.5, y - 3, x + 2, y + 1.5, fill=LED_HOT, outline="")
                for item in (halo, core, hot):
                    c.itemconfigure(item, state="hidden")
                row.append((halo, core, hot))
            self._matrix_leds.append(row)
        c.bind("<Button-1>", self._click_matrix_led, add="+")
        c.bind("<ButtonRelease-1>", self._mouse_up, add="+")

        # channel select keys
        self._text(84, 148, "CHANNEL\nSELECT", 7)
        for n, y in enumerate(ROW_Y, start=1):
            face = self._key(84, y - 12, KEY_COLOURS["white"], size=24)
            self._text(110, y, str(n), 7)
            row_value = self.matrix_switch.HEIGHT - n       # matrix_switch row (7 = channel 1)
            self._clickable(face, lambda value=row_value: self.matrix_switch.select_vertical(value))
            self._channel_keys.append((row_value, face))

        # channel route strip
        self._text(1225, 148, "CHANNEL\nROUTE", 7)
        c.create_rectangle(1200, gy0 - 6, 1252, gy1 + 6, fill="#ecebe6", outline="#bdbdb8")
        for y in ROW_Y:
            c.create_line(gx1 + 6, y, 1196, y, fill=PRINT, width=2)

        # beat brackets: 6-step bars in 3s (red), 4s (blue), 3s (green)
        red_y, blue_y, green_y = 432, 442, 452
        for start in (1, 7, 13, 19):
            c.create_line(_x(start), STEP_KEY_TOP - 2, _x(start), red_y, _x(start + 3), red_y,
                          _x(start + 3), red_y + 6, fill=RED_MARK)
        c.create_line(_x(1), blue_y, _x(29), blue_y, fill=BLUE_MARK)
        for step in range(1, 30, 4):
            c.create_line(_x(step), blue_y, _x(step), STEP_KEY_TOP - 2, fill=BLUE_MARK)
        c.create_line(_x(1), green_y, _x(25), green_y, fill=GREEN_MARK)
        for step in range(1, 26, 3):
            c.create_line(_x(step), green_y, _x(step), STEP_KEY_TOP - 2, fill=GREEN_MARK)

        # step keys
        for col in range(self.matrix_switch.WIDTH):
            face = self._key(COL_X[col], STEP_KEY_TOP, self._step_colour(col), size=24)
            self._text(COL_X[col], STEP_KEY_TOP + 36, str(col + 1), 7)
            self._clickable(face, lambda value=col: self.matrix_switch.press_horizontal(value))
            self._step_keys.append(face)

    @staticmethod
    def _step_colour(column):
        return STEP_BLUE if column % 4 == 0 else KEY_COLOURS["white"]

    def _click_matrix_led(self, event):
        """A click on the glass toggles the hit nearest to it (channel + step)."""
        gx0, gy0, gx1, gy1 = GLASS_BOX
        if not (gx0 <= event.x <= gx1 and gy0 <= event.y <= gy1):
            return
        column = min(range(len(COL_X)), key=lambda i: abs(COL_X[i] - event.x))
        row = min(range(len(ROW_Y)), key=lambda i: abs(ROW_Y[i] - event.y))   # 0 = channel 1
        if abs(COL_X[column] - event.x) > PITCH / 2 or abs(ROW_Y[row] - event.y) > PITCH / 2:
            return
        if column < self.matrix_display.WIDTH and row < self.matrix_display.HEIGHT:
            self._mouse_down(self.matrix_switch.press_led(column, row))

    def _build_keyboard(self):
        c = self._c
        for index, (name, *_, colour) in enumerate(self.keyboard.SWITCH_CONFIG):
            row, col = divmod(index, self.keyboard.COLUMNS)
            x, top = FUNC_X[col], FUNC_ROWS[row]
            self._bracket(x, top - 16, top + KEY + 4)
            if index in (9, 19):                       # ENTER: green only, ABORT: yellow only
                leds = (c.create_oval(x + 4, top - 12, x + 10, top - 6, outline=""),)
            else:
                leds = (c.create_oval(x - 10, top - 12, x - 4, top - 6, outline=""),
                        c.create_oval(x + 4, top - 12, x + 10, top - 6, outline=""))
            face = self._key(x, top, KEY_COLOURS.get(colour, colour))
            self._text(x, top + KEY + 8, name.replace("\r", "\n"), 7, anchor="n",
                       family="Arial Narrow")
            self._clickable(face, lambda value=index: self.keyboard.toggle_switch(value))
            self._keyboard_faces.append((face, KEY_COLOURS.get(colour, colour)))
            self._keyboard_leds.append(leds)

    def _build_potentiometers(self):
        c = self._c
        x = KNOBS[0][0]
        self._text(x, 534, "TEMPO", 7)
        c.create_line(x - 34, 546, x - 34, 534, x - 24, 534, fill=PRINT)
        c.create_line(x + 34, 546, x + 34, 534, x + 24, 534, fill=PRINT)
        for index, ((kx, ky), label) in enumerate(zip(KNOBS, ("COARSE", "FINE"))):
            for angle in (self.POTENTIOMETER_START_ANGLE,
                          self.POTENTIOMETER_START_ANGLE + self.POTENTIOMETER_SWEEP):
                a = math.radians(angle)
                c.create_line(kx + 22 * math.cos(a), ky - 22 * math.sin(a),
                              kx + 28 * math.cos(a), ky - 28 * math.sin(a), fill=PRINT, width=2)
            c.create_line(kx - 28, ky, kx - 22, ky, fill=PRINT, width=2)
            c.create_line(kx + 22, ky, kx + 28, ky, fill=PRINT, width=2)
            c.create_oval(kx - 19, ky - 19, kx + 19, ky + 19, fill="#0e0e0e",
                          outline="#5a5a5a", tags=(f"knob{index}",))
            for k in range(28):                                    # knurled skirt
                a = 2 * math.pi * k / 28
                c.create_line(kx + 14 * math.cos(a), ky + 14 * math.sin(a),
                              kx + 18 * math.cos(a), ky + 18 * math.sin(a),
                              fill="#6a6a6a", tags=(f"knob{index}",))
            c.create_oval(kx - 12, ky - 12, kx + 12, ky + 12, fill="#181818",
                          outline="#303030", tags=(f"knob{index}",))
            pointer = c.create_line(kx, ky, kx, ky - 14, fill="#f4f4f4", width=3,
                                    capstyle="round", tags=(f"knob{index}",))
            self._text(kx, ky + 31, label, 7)
            self._potentiometer_pointers.append(pointer)
            for event in ("<Button-1>", "<B1-Motion>"):
                c.tag_bind(f"knob{index}", event,
                           lambda e, value_index=index: self._rotate_potentiometer(value_index, e))
        for index, value in enumerate(self._potentiometer_values):
            self._set_potentiometer(index, value)                  # pointers at the start values

    def _rotate_potentiometer(self, index, event):
        kx, ky = KNOBS[index]
        angle = math.degrees(math.atan2(ky - event.y, event.x - kx))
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
        if index >= len(self._potentiometer_pointers):
            return
        kx, ky = KNOBS[index]
        angle = math.radians(
            self.POTENTIOMETER_START_ANGLE
            + self._potentiometer_values[index]
            * self.POTENTIOMETER_SWEEP
            / 255
        )
        self._c.coords(
            self._potentiometer_pointers[index],
            kx, ky,
            kx + self.POTENTIOMETER_POINTER_LENGTH * math.cos(angle),
            ky - self.POTENTIOMETER_POINTER_LENGTH * math.sin(angle),
        )

    def get_potentiometer_values(self):
        """Return the current values of the two potentiometers."""
        return tuple(self._potentiometer_values)

    def _build_keypad(self):
        c = self._c
        x0, y0, x1, y1 = 820, 526, 1250, 708
        c.create_line(990, y0, x0, y0, x0, y1, x1, y1, x1, y0, 1080, y0, fill=PRINT)
        self._text(1035, y0, "KEYPAD", 7)
        self._green_led = c.create_oval(856, 551, 864, 559, fill="#1e4a28", outline="")
        self._build_display(965, 538)
        for row, keys in enumerate(self.keypad.TELEPHONE_LAYOUT):
            for col, key in enumerate(keys):
                x, top = KEYPAD_X[col], KEYPAD_ROWS[row]
                self._bracket(x, top - 6, top + KEY + 4, half=24)
                face = self._key(x, top, KEY_COLOURS["white"])
                self._text(x, top + KEY + 10, key, 7)
                self._clickable(face, lambda value=key: self.keypad.press_key(value))
                self._keypad_faces[key] = (face, KEY_COLOURS["white"])

    def _build_display(self, x0, y0):
        c = self._c
        c.create_rectangle(x0, y0, x0 + 92, y0 + 52, fill="#140404", outline="#000000", width=2)
        # segments as pointed bars (like the LED segments), with the display's slight even lean
        w, h, t, slant = 20, 38, 4, 0.05
        for digit in range(self.seven_segment.DIGIT_COUNT):
            x, y = x0 + 20 + digit * 38, y0 + 7

            def p(px, py):
                return x + px + (h - py) * slant, y + py

            def bar(x1, y1, x2, y2):
                """Pointed bar from (x1, y1) to (x2, y2), horizontal or vertical, t wide."""
                g, half = 1, t / 2
                if y1 == y2:
                    x1, x2 = x1 + g, x2 - g
                    pts = ((x1, y1), (x1 + half, y1 - half), (x2 - half, y1 - half), (x2, y1),
                           (x2 - half, y1 + half), (x1 + half, y1 + half))
                else:
                    y1, y2 = y1 + g, y2 - g
                    pts = ((x1, y1), (x1 + half, y1 + half), (x1 + half, y2 - half), (x1, y2),
                           (x1 - half, y2 - half), (x1 - half, y1 + half))
                return [v for pt in pts for v in p(*pt)]
            bars = {
                "a": (0, 0, w, 0), "b": (w, 0, w, h / 2), "c": (w, h / 2, w, h),
                "d": (0, h, w, h), "e": (0, h / 2, 0, h), "f": (0, 0, 0, h / 2),
                "g": (0, h / 2, w, h / 2),
            }
            segments = {name: c.create_polygon(bar(*b), fill=SEG_OFF, outline="")
                        for name, b in bars.items()}
            dx, dy = p(w + 5, h)
            segments["dp"] = c.create_oval(dx - 2, dy - 2, dx + 2, dy + 2, fill=SEG_OFF,
                                           outline="")
            self._segments.append(segments)

    # ------------------------------------------------------------ extras below the panel
    def _build_taps(self, parent):
        """Tap 1-8 = voice 1-8 (key row $FE of columns $20-$27). PC keys 1-8 press them too
        (the top-row and numeric-pad digits); auto-repeat while a key is held keeps it pressed."""
        for n in range(1, self.tap_inputs.COUNT + 1):
            button = self._tk.Button(
                parent,
                text=str(n),
                width=6,
                bg="#000000",
                fg="#ffffff",
                activebackground="#303030",
                activeforeground="#ffffff",
            )
            button.bind("<Button-1>", lambda event, value=n: self._mouse_down(self.tap_inputs.tap(value)))
            button.bind("<ButtonRelease-1>", self._mouse_up)
            button.grid(row=0, column=n - 1, padx=3, pady=2)
            self._tap_buttons.append(button)
        self._tk.Label(
            parent,
            text="stopped: plays the voice   running: also records it in the current step",
            bg=BG,
            fg="#808080",
            font=("Consolas", 8),
        ).grid(row=0, column=self.tap_inputs.COUNT, padx=(12, 0), sticky="w")
        self._root.bind("<KeyPress>", self._tap_key)

    def _tap_key(self, event):
        digits = ("1", "2", "3", "4", "5", "6", "7", "8")
        if event.char in digits:
            self.tap_inputs.tap(int(event.char))
        elif event.keysym.startswith("KP_") and event.keysym[3:] in digits:
            self.tap_inputs.tap(int(event.keysym[3:]))      # numeric pad with Num Lock off

    def _build_midi_monitor(self, parent):
        tk = self._tk
        text = tk.Text(parent, height=6, width=100, bg="#101010", fg="#40ff80",
                       insertbackground="#40ff80", font=("Consolas", 9), relief="flat",
                       state="disabled")
        scroll = tk.Scrollbar(parent, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.grid(row=0, column=0, sticky="ew")
        scroll.grid(row=0, column=1, sticky="ns")
        side = tk.Frame(parent, bg=BG)
        side.grid(row=0, column=2, sticky="n", padx=(8, 0))
        self._midi_count = tk.Label(side, text="clock: 0", bg=BG, fg="#ffffff",
                                    font=("Consolas", 9))
        self._midi_count.pack(anchor="w")
        tk.Button(side, text="Clear", width=8, command=self._clear_midi).pack(anchor="w", pady=(6, 0))
        tk.Label(side, text="MIDI on: ENTER 0\nMIDI off: ENTER 1", bg=BG, fg="#808080",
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

    # ------------------------------------------------------------ refresh
    @staticmethod
    def _darker(colour):
        r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
        return "#%02x%02x%02x" % (r * 3 // 5, g * 3 // 5, b * 3 // 5)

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
                if key in self._keypad_faces:
                    face, colour = self._keypad_faces[key]
                    pressed = bool(keypad_matrix[row] & (1 << bit))
                    self._set(face, self._darker(colour) if pressed else colour)

        with self.seven_segment._lock:
            digits = list(self.seven_segment.digits)
            green_led = self.seven_segment.green_led
        for digit, value in enumerate(digits):
            for bit, name in enumerate(self.seven_segment.SEGMENT_NAMES):
                self._set(self._segments[digit][name], SEG_ON if value & (1 << bit) else SEG_OFF)
        self._set(self._green_led, "#3cff6a" if green_led else "#1e4a28")

        with self.matrix_display._lock:
            columns = list(self.matrix_display.columns)
            dim = list(self.matrix_display.dim)
        for row in range(self.matrix_display.HEIGHT):
            mask = 1 << (self.matrix_display.HEIGHT - 1 - row)
            for column in range(self.matrix_display.WIDTH):
                halo, core, hot = self._matrix_leds[row][column]
                lit = bool(columns[column] & mask)
                bright = lit and not dim[column] & mask        # dim = low-duty flash (loop line)
                self._show(core, lit)
                self._show(halo, bright)
                self._show(hot, bright)
                if lit:
                    self._set(core, LED_CORE if bright else LED_DIM_CORE)

        with self.matrix_switch._lock:
            horizontal = list(self.matrix_switch.horizontal)
            selected_vertical = self.matrix_switch.selected_vertical
        for column, face in enumerate(self._step_keys):
            self._set(face, PRESSED if horizontal[column] else self._step_colour(column))
        for row, face in self._channel_keys:
            self._set(face, PRESSED if row == selected_vertical else KEY_COLOURS["white"])

        with self.keyboard._lock:
            keyboard_switches = list(self.keyboard.switches)
            red_leds = list(self.keyboard.red_leds)
            green_leds = list(self.keyboard.green_leds)
        for index, (face, colour) in enumerate(self._keyboard_faces):
            self._set(face, self._darker(colour) if keyboard_switches[index] else colour)
            leds = self._keyboard_leds[index]
            if index == 19:
                self._set(leds[0], "#ffd23c")                  # ABORT: always lit
            elif index == 9:
                self._set(leds[0], "#4cff6e" if green_leds[index] else "#1e4a28")
            else:
                self._set(leds[0], "#ff3a3a" if red_leds[index] else "#4a1616")
                self._set(leds[1], "#4cff6e" if green_leds[index] else "#1e4a28")

        if self._tap_buttons:
            for button, held in zip(self._tap_buttons, self.tap_inputs.held):
                button.configure(relief=self._tk.SUNKEN if held else self._tk.RAISED)

        self._root.after(50, self._refresh)
