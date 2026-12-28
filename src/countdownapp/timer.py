import datetime

from PyQt6 import QtCore, QtGui, QtWidgets


class CountdownTimer(QtWidgets.QLabel):
    finished = QtCore.pyqtSignal()

    def __init__(self, parent: QtWidgets.QWidget):
        super().__init__(parent)
        self._end_time: datetime.datetime | None = None
        self._active = False
        self._color: QtGui.QColor | None = None
        self._padding_x = 0
        self._padding_y = 0
        self._last_display_text: str | None = None
        self._animation_enabled = True
        self._animation_zoom = 1.2
        self._animation_start_seconds = 60
        self._init_ui()

        self._tick_timer = QtCore.QTimer(self)
        self._tick_timer.timeout.connect(self._update_countdown)

        self._digit_scales: dict[int, float] = {}
        self._digit_opacities: dict[int, float] = {}
        self._digit_animations: dict[int, QtCore.QVariantAnimation] = {}
        self._digit_animation_phases: dict[int, tuple[bool, bool]] = {}

    def _init_ui(self):
        # Make the background translucent
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, on=True)
        self.setFont(QtGui.QFont("Arial", 200, QtGui.QFont.Weight.Bold, italic=False))
        self.setFontColor(QtGui.QColor("white"))
        self.setMargin(0)

    def setFontColor(self, color: QtGui.QColor):
        self._color = color
        self._updateStyleSheet()

    def _updateStyleSheet(self):
        stylesheet = (
            f"color: {self._color.name()}; "
            f"margin: {self._padding_y}px {self._padding_x}px; "
            f"qproperty-indent:0;"
        )
        self.setStyleSheet(stylesheet)

    def paintEvent(self, event):
        """Paint each digit with its scale transform around its own center."""
        painter = QtGui.QPainter(self)
        painter.setCompositionMode(
            QtGui.QPainter.CompositionMode.CompositionMode_Source
        )
        painter.fillRect(self.rect(), QtCore.Qt.GlobalColor.transparent)
        painter.setCompositionMode(
            QtGui.QPainter.CompositionMode.CompositionMode_SourceOver
        )
        text = self.text()
        if not text:
            return
        painter.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing)
        painter.setFont(self.font())

        metrics = QtGui.QFontMetricsF(self.font())
        contents = QtCore.QRectF(self.contentsRect())
        text_width = metrics.horizontalAdvance(text)
        alignment = self.alignment()
        if alignment & QtCore.Qt.AlignmentFlag.AlignRight:
            text_x = contents.right() - text_width
        elif alignment & QtCore.Qt.AlignmentFlag.AlignHCenter:
            text_x = contents.center().x() - text_width / 2
        else:
            text_x = contents.left()

        if alignment & QtCore.Qt.AlignmentFlag.AlignBottom:
            baseline = contents.bottom() - metrics.descent()
        elif alignment & QtCore.Qt.AlignmentFlag.AlignTop:
            baseline = contents.top() + metrics.ascent()
        else:
            baseline = (
                contents.center().y() + (metrics.ascent() - metrics.descent()) / 2
            )

        color = self._color or self.palette().color(QtGui.QPalette.ColorRole.WindowText)
        painter.setPen(color)

        previous_advance = 0.0
        for index, character in enumerate(text):
            next_advance = metrics.horizontalAdvance(text[: index + 1])
            x = text_x + previous_advance
            if character.isdigit():
                glyph_bounds = metrics.tightBoundingRect(character)
                anchor = QtCore.QPointF(
                    x + glyph_bounds.center().x(),
                    baseline + glyph_bounds.center().y(),
                )
                painter.save()
                painter.translate(anchor)
                scale = self._digit_scales.get(index, 1.0)
                painter.scale(scale, scale)
                painter.translate(-anchor)
                painter.setOpacity(self._digit_opacities.get(index, 1.0))
                painter.drawText(QtCore.QPointF(x, baseline), character)
                painter.restore()
            else:
                painter.drawText(QtCore.QPointF(x, baseline), character)
            previous_advance = next_advance

    def setPaddingX(self, padding):
        self._padding_x = padding
        self._updateStyleSheet()

    def setPaddingY(self, padding):
        self._padding_y = padding
        self._updateStyleSheet()

    def setAnimationEnabled(self, enabled: bool):
        self._animation_enabled = enabled
        if not enabled:
            self._reset_digit_animations()

    def setAnimationZoomPercent(self, zoom_percent: int):
        self._animation_zoom = max(1.0, zoom_percent / 100)

    def setAnimationStartSeconds(self, seconds: int):
        self._animation_start_seconds = max(0, seconds)

    def start(self, end_time: datetime.datetime):
        self._tick_timer.stop()
        self._reset_digit_animations()
        self.update()
        self._end_time = end_time
        self._active = True
        self._last_display_text = None
        self._update_countdown()
        if self._active:
            self._tick_timer.start(1000)

    def stop(self):
        self._tick_timer.stop()
        self._reset_digit_animations()
        self._active = False
        self.setText("")
        self.finished.emit()

    def cancel(self):
        """Stop timer activity without emitting the finished signal."""
        self._tick_timer.stop()
        self._reset_digit_animations()
        self._active = False

    def _reset_digit_animations(self):
        for animation in self._digit_animations.values():
            animation.stop()
        self._digit_scales.clear()
        self._digit_opacities.clear()
        self._digit_animation_phases.clear()
        self.update()

    def _set_digit_animation_progress(self, index: int, progress: float):
        zoom_in, fade_out = self._digit_animation_phases[index]
        if progress < 0.4 and zoom_in:
            phase = progress * 3
            eased_phase = 1 - (1 - phase) ** 3
            scale = self._animation_zoom + (1 - self._animation_zoom) * eased_phase
            opacity = 1.0
        elif progress >= 0.6 and fade_out:
            phase = (progress - 0.6) * 2.5
            eased_phase = phase**3
            scale = 1.0 - 0.2 * eased_phase
            opacity = 1.0 - eased_phase
        else:
            scale = 1.0
            opacity = 1.0

        self._digit_scales[index] = scale
        self._digit_opacities[index] = opacity
        self.update()

    def _animate_digits(self, previous: str, current: str, next_text: str):
        for index, character in enumerate(current):
            if not character.isdigit():
                continue
            distance_from_right = len(current) - index
            previous_char = (
                previous[-distance_from_right]
                if distance_from_right <= len(previous)
                else None
            )
            next_char = (
                next_text[-distance_from_right]
                if distance_from_right <= len(next_text)
                else None
            )
            zoom_in = character != previous_char
            fade_out = character != next_char
            if not (zoom_in or fade_out):
                continue

            self._digit_animation_phases[index] = (zoom_in, fade_out)
            animation = self._digit_animations.get(index)
            if animation is None:
                animation = QtCore.QVariantAnimation(self)
                animation.valueChanged.connect(
                    lambda value, digit_index=index: self._set_digit_animation_progress(
                        digit_index, float(value)
                    )
                )
                animation.finished.connect(
                    lambda digit_index=index: self._set_digit_animation_progress(
                        digit_index, 1.0
                    )
                )
                self._digit_animations[index] = animation

            animation.stop()
            animation.setDuration(750)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            animation.setEasingCurve(QtCore.QEasingCurve.Type.Linear)
            self._set_digit_animation_progress(index, 0.0)
            animation.start()

    @staticmethod
    def _format_countdown(diff_seconds: int) -> str:
        seconds = diff_seconds % 60
        minutes = diff_seconds // 60
        if minutes >= 60:
            hours = minutes // 60
            minutes %= 60
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def _update_countdown(self):
        if not self._active or self._end_time is None:
            return

        diff_seconds = int((self._end_time - datetime.datetime.now()).total_seconds())
        if diff_seconds < 0:
            self.stop()
            return

        text = self._format_countdown(diff_seconds)
        if diff_seconds == 0:
            self._reset_digit_animations()
            self.setText("")
            self._last_display_text = text
            return

        if self._last_display_text is not None and text != self._last_display_text:
            self._reset_digit_animations()
        self.setText(text)

        if (
            self._animation_enabled
            and self._last_display_text is not None
            and text != self._last_display_text
            and 0 <= diff_seconds <= self._animation_start_seconds
        ):
            next_text = self._format_countdown(diff_seconds - 1)
            self._animate_digits(self._last_display_text, text, next_text)

        self._last_display_text = text

    def closeEvent(self, event):
        self.cancel()
        event.accept()
