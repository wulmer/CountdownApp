import datetime
import sys
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtMultimedia, QtMultimediaWidgets, QtWidgets, uic

from .timer import CountdownTimer

IMG_SUFFIXES = {".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".png"}
SETTINGS_ORGANIZATION = "CountdownGallery"
SETTINGS_APPLICATION = "CountdownGallery"
SETTINGS_VERSION = 1


def resource_path(relative_path: str) -> Path:
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = Path(sys._MEIPASS)  # pylint: disable=no-member,protected-access
    except AttributeError:
        base_path = Path(".")

    return base_path.joinpath(relative_path)


class PixmapView(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget):
        super().__init__(parent)

        self._slideshow_paddings = [0, 0, 0, 0]
        self._bg_pic: QtGui.QPixmap | None = None
        self._bg_pic_label = QtWidgets.QLabel(self)
        self._pic: QtGui.QPixmap | None = None
        self._pic_label = QtWidgets.QLabel(self)
        self._pic_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

    def set_background_picture(self, filename: Path):
        self._bg_pic = QtGui.QPixmap(str(filename))
        self.resizeEvent()

    def set_next(self, pixmap: QtGui.QPixmap):
        self._pic = pixmap
        self.resizeEvent()

    def clear(self):
        self._pic = None
        self.resizeEvent()

    def clear_background_picture(self):
        self._bg_pic = None
        self._bg_pic_label.clear()
        self.resizeEvent()

    def calc_margins(self, outside, inside):
        horizontal_margin = int((outside.width() - inside.width()) / 2)
        vertical_margin = int((outside.height() - inside.height()) / 2)
        return QtCore.QMargins(
            -horizontal_margin,
            -vertical_margin,
            -horizontal_margin,
            -vertical_margin,
        )

    def setSlideShowPaddings(self, paddings):
        if len(paddings) == 4:
            self._slideshow_paddings = paddings
            self.resizeEvent()

    def resizeEvent(self, event=None):
        size = self.size()
        if self._bg_pic:
            scaled = self._bg_pic.scaled(
                size,
                QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                QtCore.Qt.TransformationMode.SmoothTransformation,
            )
            self._bg_pic_label.setPixmap(scaled)
            self._bg_pic_label.setContentsMargins(
                self.calc_margins(size, scaled.size())
            )
        else:
            self._bg_pic_label.setStyleSheet("background-color: black")
        self._bg_pic_label.setGeometry(0, 0, size.width(), size.height())

        p = self._slideshow_paddings.copy()
        w = size.width()
        h = size.height()
        p[0] = int(p[0] / 100 * h)
        p[1] = int(p[1] / 100 * w)
        p[2] = int(p[2] / 100 * h)
        p[3] = int(p[3] / 100 * w)
        slides_size = QtCore.QSize(int(w - (p[1] + p[3])), int(h - (p[0] + p[2])))
        if self._pic:
            self._pic_label.show()
            scaled = self._pic.scaled(
                slides_size,
                QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                QtCore.Qt.TransformationMode.SmoothTransformation,
            )
            self._pic_label.setPixmap(scaled)
        else:
            self._pic_label.hide()
        self._pic_label.setGeometry(
            p[3], p[0], slides_size.width(), slides_size.height()
        )


class Slideshow(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget):
        super().__init__(parent)
        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self.timerEvent)
        self._init_ui()

    def start(self, folder: Path):
        self.images = [f for f in folder.iterdir() if f.suffix.lower() in IMG_SUFFIXES]
        if self.images:
            self.images.sort()
            self._image_file = self.images[0]
            self.show_next_image()
            self._timer.start()

    def stop(self):
        self._timer.stop()
        self._view.clear()

    def timerEvent(self):
        self.show_next_image()

    def show_next_image(self):
        index = self.images.index(self._image_file)
        new_index = (index + 1) % len(self.images)
        self._image_file = self.images[new_index]
        pixmap = QtGui.QPixmap(str(self._image_file))
        self.set_pixmap(pixmap)

    def set_pause(self, pause_s):
        if self._timer is not None:
            self._timer.setInterval(pause_s * 1000)

    def set_background_picture(self, filename: Path):
        self._view.set_background_picture(filename)

    def clear_background_picture(self):
        self._view.clear_background_picture()

    def set_pixmap(self, pixmap):
        self._view.set_next(pixmap)

    def _init_ui(self):
        self._view = PixmapView(self)

    def showFrame(self, visible: bool):
        if visible:
            self._view._pic_label.setStyleSheet("border: 1px solid red")
        else:
            self._view._pic_label.setStyleSheet("")

    def resizeEvent(self, event):
        size = self.size()
        self._view.setGeometry(0, 0, size.width(), size.height())


class GalleryCountdownWindow(QtWidgets.QMainWindow):
    def __init__(self, settings: QtCore.QSettings | None = None):
        super().__init__()
        self._timerWidget: CountdownTimer
        self._slidesWidget: Slideshow
        self._video_widget: QtMultimediaWidgets.QVideoWidget
        self._shortcut_help_label: QtWidgets.QLabel
        self._is_fullscreen: bool = False
        self._timerCorner: int = 3
        self._music_player = QtMultimedia.QMediaPlayer()
        self._music_audio_output = QtMultimedia.QAudioOutput(self._music_player)
        self._music_player.setAudioOutput(self._music_audio_output)
        self._auto_quit: bool = True
        self._resetting_settings = False
        self._init_ui()
        self._config_window = GalleryConfigWindow(self, settings)
        self._config_window.show()

    def _init_ui(self):
        self.setWindowTitle("Countdown Galerie")
        self.resize(900, 700)

        # central stacked widget
        self._stacked_widget = QtWidgets.QStackedWidget()
        self.setCentralWidget(self._stacked_widget)

        # central widget with slideshow and countdown
        self._widget = QtWidgets.QFrame()

        # create slideshow
        self._slidesWidget = Slideshow(self._widget)

        # create timer
        self._timerWidget = CountdownTimer(self._widget)
        self._timerWidget.finished.connect(self._on_timer_finished)

        # create keyboard hint
        self._shortcut_help_label = QtWidgets.QLabel(self)
        self._shortcut_help_label.setText(
            "f = Vollbild\nq = Beenden\nEsc = Vollbild verlassen\n"
            "1...9 = Bildschirmecke"
        )
        self._shortcut_help_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter)
        self._shortcut_help_label.setStyleSheet(
            "color: white; background-color: rgba(0,0,0,60);"
            "border-radius: 20px; padding: 1em"
        )
        self._shortcut_help_label.adjustSize()

        self._stacked_widget.addWidget(self._widget)

        # central video player widget
        self._video_widget = QtMultimediaWidgets.QVideoWidget(self._widget)
        self._video_widget.hide()
        self._video_widget.lower()

        self._video_player = QtMultimedia.QMediaPlayer(self)
        self._video_audio_output = QtMultimedia.QAudioOutput(self._video_player)
        self._video_player.setAudioOutput(self._video_audio_output)
        self._video_player.errorOccurred.connect(
            lambda error, error_string: print(error, error_string)
        )
        self._video_player.setVideoOutput(self._video_widget)
        self._video_player.playbackStateChanged.connect(self._on_video_state_changed)
        self._video_player.mediaStatusChanged.connect(self._media_status_changed)

        self._stacked_widget.addWidget(self._video_widget)

        self._stacked_widget.setCurrentWidget(self._widget)

        self.setFullScreen(self._is_fullscreen)

        QtCore.QMetaObject.connectSlotsByName(self)

    def setRemainingMusicTime(self, diff_seconds):
        mp = self._music_player
        if mp.hasAudio():
            duration = mp.duration()
            seek_time = int(duration - diff_seconds * 1000)
            if seek_time >= 0:
                mp.setPosition(seek_time)
                self._config_window._music_duration_lcd.setStyleSheet("color: black")
            else:
                self._config_window._music_duration_lcd.setStyleSheet("color: red")

    def setTimerPaddingX(self, padding):
        self._timerWidget.setPaddingX(padding)

    def setTimerPaddingY(self, padding):
        self._timerWidget.setPaddingY(padding)

    def setTimerAnimationEnabled(self, enabled: bool):
        self._timerWidget.setAnimationEnabled(enabled)

    def setTimerAnimationZoom(self, zoom_percent: int):
        self._timerWidget.setAnimationZoomPercent(zoom_percent)

    def setTimerAnimationStartSeconds(self, seconds: int):
        self._timerWidget.setAnimationStartSeconds(seconds)

    def set_background_picture(self, filename: Path):
        self._slidesWidget.show()
        return self._slidesWidget.set_background_picture(filename)

    def setFullScreen(self, fullscreen: bool):
        self._is_fullscreen = fullscreen
        if self._is_fullscreen:
            self._shortcut_help_label.setHidden(True)
            self.showFullScreen()
        else:
            self.showNormal()
            self._shortcut_help_label.setHidden(False)

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key.Key_F:
            self.setFullScreen(not self._is_fullscreen)
        elif event.key() == QtCore.Qt.Key.Key_Q:
            self.close()
        elif event.key() == QtCore.Qt.Key.Key_1:
            self.setTimerCorner(1)
        elif event.key() == QtCore.Qt.Key.Key_2:
            self.setTimerCorner(2)
        elif event.key() == QtCore.Qt.Key.Key_3:
            self.setTimerCorner(3)
        elif event.key() == QtCore.Qt.Key.Key_4:
            self.setTimerCorner(4)
        elif event.key() == QtCore.Qt.Key.Key_6:
            self.setTimerCorner(6)
        elif event.key() == QtCore.Qt.Key.Key_7:
            self.setTimerCorner(7)
        elif event.key() == QtCore.Qt.Key.Key_8:
            self.setTimerCorner(8)
        elif event.key() == QtCore.Qt.Key.Key_9:
            self.setTimerCorner(9)
        elif event.key() == QtCore.Qt.Key.Key_Escape:
            self.setFullScreen(False)

    def setTimerCorner(self, corner: int):
        self._timerCorner = corner
        self.resizeEvent()

    def setTimerFont(self, font: QtGui.QFont):
        self._timerWidget.setFont(font)

    def setTimerFontSize(self, size: int):
        self._timerWidget.setFontSize(size)
        self.resizeEvent()

    def resizeEvent(self, event=None):
        size = self.size()
        width = size.width()
        height = size.height()
        if self._timerWidget is not None:
            if self._timerCorner == 1:
                # Place timer in lower left corner
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignLeft
                    | QtCore.Qt.AlignmentFlag.AlignBottom
                )
            elif self._timerCorner == 2:
                # Place timer in bottom center
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignHCenter
                    | QtCore.Qt.AlignmentFlag.AlignBottom
                )
            elif self._timerCorner == 3:
                # Place timer in lower right corner
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignRight
                    | QtCore.Qt.AlignmentFlag.AlignBottom
                )
            elif self._timerCorner == 4:
                # Place timer in left center
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignLeft
                    | QtCore.Qt.AlignmentFlag.AlignVCenter
                )
            elif self._timerCorner == 6:
                # Place timer in right center
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignRight
                    | QtCore.Qt.AlignmentFlag.AlignVCenter
                )
            elif self._timerCorner == 7:
                # Place timer in upper left corner
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignTop
                )
            elif self._timerCorner == 8:
                # Place timer in upper center
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignHCenter
                    | QtCore.Qt.AlignmentFlag.AlignTop
                )
            elif self._timerCorner == 9:
                # Place timer in upper right corner
                self._timerWidget.setAlignment(
                    QtCore.Qt.AlignmentFlag.AlignRight
                    | QtCore.Qt.AlignmentFlag.AlignTop
                )
            self._timerWidget.setGeometry(0, 0, width, height)

        # Make slides full screen
        self._slidesWidget.setGeometry(0, 0, width, height)

        # Shortcuts
        lbl_size = self._shortcut_help_label.size()
        self._shortcut_help_label.move(
            int((width - lbl_size.width()) / 2),
            int((height - lbl_size.height()) / 2),
        )

        # Video
        self._video_widget.setGeometry(0, 0, width, height)

    def _media_status_changed(self, status):
        print(f"media status: {status}")

    def _on_video_state_changed(self, state):
        print(f"video state: {state}")
        if (
            state == QtMultimedia.QMediaPlayer.PlaybackState.StoppedState
            and self._auto_quit
            and not self._resetting_settings
        ):
            self.close()

    def _on_timer_finished(self):
        self._slidesWidget.stop()
        self._music_player.stop()
        video_file = self._config_window._vid_fn_label.text()
        if video_file:
            self._stacked_widget.setCurrentWidget(self._video_widget)
            self._video_player.setSource(QtCore.QUrl.fromLocalFile(video_file))
            self._video_player.play()
        else:
            # no video, check if auto quit
            if self._auto_quit:
                self.close()

    def closeEvent(self, event):
        if self._timerWidget is not None:
            self._timerWidget.cancel()
        self._config_window._save_settings()
        self._config_window.close()
        event.accept()


class GalleryConfigWindow(QtWidgets.QWidget):
    def __init__(
        self,
        gallery_window: GalleryCountdownWindow,
        settings: QtCore.QSettings | None = None,
    ):
        super().__init__()
        self._gallery_window = gallery_window
        self._settings = settings or QtCore.QSettings(
            QtCore.QSettings.Format.IniFormat,
            QtCore.QSettings.Scope.UserScope,
            SETTINGS_ORGANIZATION,
            SETTINGS_APPLICATION,
        )
        self._settings_recovery_needed = False
        self._timer_color = QtGui.QColor("white")
        uic.loadUi(resource_path("config.ui"), self)
        self._create_settings_tabs()

        # Preserve the existing first-run defaults before applying stored values.
        self._padding_x_slider.setValue(20)
        self._padding_y_slider.setValue(20)
        self._settings_defaults = self._collect_settings()
        self._apply_settings(self._load_settings())
        self._init_ui()

        self._initialize_application_from_settings()

        self.show()

    def _initialize_application_from_settings(self):
        # Initialize the application from the (possibly restored) dialog values.
        self.on_end_time_changed()
        self.on_pause_changed()
        self.on_timer_visible_cb_changed()
        self.on_font_changed()
        self._gallery_window._timerWidget.setFontColor(self._timer_color)
        self.on_padding_x_value_changed()
        self.on_padding_y_value_changed()
        self.on_auto_quit_cb_changed()
        self.on_timer_animation_enabled_changed()
        self.on_timer_animation_settings_changed()
        self.on_slideshow_padding_changed()
        self.on_show_slides_frame_cb_changed()

        bg_filename = self._bg_fn_label.text()
        if bg_filename:
            self._gallery_window.set_background_picture(Path(bg_filename))

        slideshow_dir = self._dir_label.text()
        if slideshow_dir:
            self._gallery_window._slidesWidget.start(Path(slideshow_dir))

    def _collect_settings(self) -> dict[str, object]:
        return {
            "end_time": self._end_time_input.text(),
            "font_family": self._font_select.currentText(),
            "font_size": self._font_size_input.text(),
            "font_color": self._timer_color.name(),
            "timer_corner": self._gallery_window._timerCorner,
            "timer_visible": self._visible_timer_cb.isChecked(),
            "padding_x": self._padding_x_slider.value(),
            "padding_y": self._padding_y_slider.value(),
            "auto_quit": self._auto_quit_cb.isChecked(),
            "animation_enabled": self._timer_animation_cb.isChecked(),
            "animation_zoom": self._timer_animation_zoom.value(),
            "animation_start_seconds": self._timer_animation_start_seconds.value(),
            "music_file": self._music_fn_label.text(),
            "background_file": self._bg_fn_label.text(),
            "video_file": self._vid_fn_label.text(),
            "slideshow_dir": self._dir_label.text(),
            "pause_seconds": self._pause_input.text(),
            "slideshow_paddings": self._slideshow_paddings.text(),
            "show_slides_frame": self._cb_show_slides_frame.isChecked(),
        }

    def _load_settings(self) -> dict[str, object]:
        values = self._settings_defaults.copy()
        try:
            self._settings.sync()
            status = self._settings.status()
            if status == QtCore.QSettings.Status.FormatError:
                self._settings_recovery_needed = True
                return values
            if status != QtCore.QSettings.Status.NoError:
                return values
            if not self._settings.contains("version"):
                return values
            if self._settings.value("version", -1, type=int) != SETTINGS_VERSION:
                return values

            for key, default in values.items():
                if not self._settings.contains(key):
                    continue
                try:
                    value = self._settings.value(key, default, type=type(default))
                    values[key] = self._validated_setting(key, value, default)
                except (TypeError, ValueError, OverflowError):
                    # Ignore a bad value without losing other usable preferences.
                    values[key] = default
        except (OSError, RuntimeError, TypeError, ValueError, OverflowError):
            # Settings I/O must never prevent the UI from starting.
            return self._settings_defaults.copy()
        return values

    def _validated_setting(self, key: str, value: object, default: object) -> object:
        if key in {"timer_visible", "auto_quit", "animation_enabled", "show_slides_frame"}:
            return value if type(value) is bool else default

        if key == "end_time":
            if isinstance(value, str):
                try:
                    if len(value) == 8 and value[2] == ":" and value[5] == ":":
                        datetime.time.fromisoformat(value)
                        return value
                except ValueError:
                    pass
            return default

        if key == "font_family":
            if isinstance(value, str) and self._font_select.findText(value) >= 0:
                return value
            return default

        if key == "font_color":
            color = QtGui.QColor(str(value))
            return color.name() if color.isValid() else default

        if key == "timer_corner":
            return value if value in {1, 2, 3, 4, 6, 7, 8, 9} else default

        if key in {"padding_x", "padding_y"}:
            slider = (
                self._padding_x_slider if key == "padding_x" else self._padding_y_slider
            )
            return value if slider.minimum() <= value <= slider.maximum() else default

        if key == "font_size":
            try:
                size = int(value)
                return str(size) if 1 <= size <= 1000 else default
            except (TypeError, ValueError, OverflowError):
                return default

        if key == "animation_zoom":
            return (
                value
                if self._timer_animation_zoom.minimum()
                <= value
                <= self._timer_animation_zoom.maximum()
                else default
            )

        if key == "animation_start_seconds":
            return (
                value
                if self._timer_animation_start_seconds.minimum()
                <= value
                <= self._timer_animation_start_seconds.maximum()
                else default
            )

        if key == "pause_seconds":
            try:
                pause = int(value)
                return str(pause) if 1 <= pause <= 86400 else default
            except (TypeError, ValueError, OverflowError):
                return default

        if key == "slideshow_paddings":
            try:
                paddings = [int(part) for part in str(value).split()]
                if (
                    len(paddings) == 4
                    and all(0 <= padding <= 100 for padding in paddings)
                    and paddings[0] + paddings[2] < 100
                    and paddings[1] + paddings[3] < 100
                ):
                    return " ".join(str(padding) for padding in paddings)
            except (TypeError, ValueError, OverflowError):
                pass
            return default

        if key in {"music_file", "background_file", "video_file", "slideshow_dir"}:
            if not isinstance(value, str) or not value:
                return ""
            path = Path(value).expanduser()
            if key == "slideshow_dir":
                return str(path) if path.is_dir() else ""
            return str(path) if path.is_file() else ""

        return value

    def _apply_settings(self, values: dict[str, object]):
        self._end_time_input.setText(str(values["end_time"]))
        self._font_select.setCurrentText(str(values["font_family"]))
        self._font_size_input.setText(str(values["font_size"]))
        self._timer_color = QtGui.QColor(str(values["font_color"]))
        self._font_color_button.setStyleSheet(
            f"background-color: {self._timer_color.name()}"
        )
        self._gallery_window.setTimerCorner(int(values["timer_corner"]))
        self._visible_timer_cb.setChecked(bool(values["timer_visible"]))
        self._padding_x_slider.setValue(int(values["padding_x"]))
        self._padding_y_slider.setValue(int(values["padding_y"]))
        self._auto_quit_cb.setChecked(bool(values["auto_quit"]))
        self._timer_animation_cb.setChecked(bool(values["animation_enabled"]))
        self._timer_animation_zoom.setValue(int(values["animation_zoom"]))
        self._timer_animation_start_seconds.setValue(
            int(values["animation_start_seconds"])
        )
        self._music_fn_label.setText(str(values["music_file"]))
        self._bg_fn_label.setText(str(values["background_file"]))
        self._vid_fn_label.setText(str(values["video_file"]))
        self._dir_label.setText(str(values["slideshow_dir"]))
        self._pause_input.setText(str(values["pause_seconds"]))
        self._slideshow_paddings.setText(str(values["slideshow_paddings"]))
        self._cb_show_slides_frame.setChecked(bool(values["show_slides_frame"]))

    def _save_settings(self):
        values = self._collect_settings()
        try:
            if self._settings_recovery_needed:
                # A fresh QSettings instance can replace a malformed INI file;
                # keep the app usable and let this close repair the profile.
                self._settings = QtCore.QSettings(
                    self._settings.fileName(), QtCore.QSettings.Format.IniFormat
                )
                self._settings.clear()
                self._settings_recovery_needed = False
            self._settings.setValue("version", SETTINGS_VERSION)
            for key, value in values.items():
                self._settings.setValue(key, value)
            self._settings.sync()
            if self._settings.status() != QtCore.QSettings.Status.NoError:
                print("Warning: could not save CountdownGallery settings", file=sys.stderr)
                return False
            return True
        except (OSError, RuntimeError, TypeError, ValueError, OverflowError) as error:
            print(
                f"Warning: could not save CountdownGallery settings: {error}",
                file=sys.stderr,
            )
            return False

    def on_reset_settings_clicked(self):
        answer = QtWidgets.QMessageBox.question(
            self,
            "Einstellungen zurücksetzen",
            "Alle Einstellungen auf Werkseinstellungen zurücksetzen? "
            "Gespeicherte Werte werden ersetzt.",
            QtWidgets.QMessageBox.StandardButton.Yes
            | QtWidgets.QMessageBox.StandardButton.No,
            QtWidgets.QMessageBox.StandardButton.No,
        )
        if answer != QtWidgets.QMessageBox.StandardButton.Yes:
            return

        gallery = self._gallery_window
        gallery._resetting_settings = True
        try:
            gallery._slidesWidget.stop()
            gallery._slidesWidget.clear_background_picture()
            gallery._music_player.stop()
            gallery._music_player.setSource(QtCore.QUrl())
            gallery._video_player.stop()
            gallery._video_player.setSource(QtCore.QUrl())
            gallery._video_widget.hide()
            gallery._stacked_widget.setCurrentWidget(gallery._widget)
        finally:
            gallery._resetting_settings = False

        self._apply_settings(self._settings_defaults.copy())
        self._initialize_application_from_settings()
        if not self._save_settings():
            QtWidgets.QMessageBox.warning(
                self,
                "Einstellungen",
                "Die Werkseinstellungen wurden übernommen, konnten aber nicht "
                "gespeichert werden.",
            )

    def _create_settings_tabs(self):
        root_layout = self.layout()
        self._settings_tabs = QtWidgets.QTabWidget(self)
        tab_groups = (
            ("Timer", ("groupBox", "_timer_animation_group")),
            ("Bilder && Musik", ("groupBox_4", "groupBox_2", "groupBox_3", "groupBox_5")),
            # ("Hintergrund", ("groupBox_2",)),
            # ("Diashow", ("groupBox_3",)),
            # ("Video", ("groupBox_5",)),
        )

        for title, group_names in tab_groups:
            page = QtWidgets.QWidget(self._settings_tabs)
            page_layout = QtWidgets.QVBoxLayout(page)
            for group_name in group_names:
                group = self.findChild(QtWidgets.QGroupBox, group_name)
                if group is None:
                    raise RuntimeError(f"Missing settings group: {group_name}")
                root_layout.removeWidget(group)
                page_layout.addWidget(group)
            page_layout.addStretch(1)
            self._settings_tabs.addTab(page, title)

        root_layout.insertWidget(0, self._settings_tabs)

    def _init_ui(self):
        self._visible_timer_cb.stateChanged.connect(self.on_timer_visible_cb_changed)
        self._end_time_input.editingFinished.connect(self.on_end_time_changed)
        self._font_size_input.editingFinished.connect(self.on_font_changed)
        self._font_select.currentTextChanged.connect(self.on_font_changed)

        self._font_color_button.setStyleSheet(
            f"background-color: {self._timer_color.name()}"
        )
        self._font_color_button.clicked.connect(self.on_font_color_button_clicked)
        self._corner_1_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_2_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_3_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_4_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_6_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_7_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_8_button.clicked.connect(self.on_corner_button_clicked)
        self._corner_9_button.clicked.connect(self.on_corner_button_clicked)

        self._padding_x_slider.valueChanged.connect(self.on_padding_x_value_changed)
        self._padding_y_slider.valueChanged.connect(self.on_padding_y_value_changed)
        self._auto_quit_cb.stateChanged.connect(self.on_auto_quit_cb_changed)
        self._timer_animation_cb.toggled.connect(
            self.on_timer_animation_enabled_changed
        )
        self._timer_animation_zoom.valueChanged.connect(
            self.on_timer_animation_settings_changed
        )
        self._timer_animation_start_seconds.valueChanged.connect(
            self.on_timer_animation_settings_changed
        )

        self._music_fn_button.setIcon(
            QtWidgets.QApplication.style().standardIcon(
                QtWidgets.QStyle.StandardPixmap.SP_FileIcon
            ),
        )
        self._music_fn_button.clicked.connect(self.on_music_fn_button_clicked)
        self._music_play_button.clicked.connect(self.on_music_play_button_clicked)
        self._gallery_window._music_player.durationChanged.connect(
            self._music_duration_slider.setMaximum
        )
        self._gallery_window._music_player.positionChanged.connect(
            self._music_duration_slider.setValue
        )
        self._gallery_window._music_player.positionChanged.connect(
            self.on_music_position_changed
        )
        self._gallery_window._music_player.playbackStateChanged.connect(
            self.on_music_player_state_changed
        )

        self._bg_fn_button.setIcon(
            QtWidgets.QApplication.style().standardIcon(
                QtWidgets.QStyle.StandardPixmap.SP_FileIcon
            ),
        )
        self._bg_fn_button.clicked.connect(self.on_bg_fn_button_clicked)

        self._dir_button.setIcon(
            QtWidgets.QApplication.style().standardIcon(
                QtWidgets.QStyle.StandardPixmap.SP_DirIcon
            ),
        )
        self._dir_button.clicked.connect(self.on_dir_button_clicked)

        self._pause_input.editingFinished.connect(self.on_pause_changed)

        self._slideshow_paddings.editingFinished.connect(
            self.on_slideshow_padding_changed
        )

        self._vid_fn_button.setIcon(
            QtWidgets.QApplication.style().standardIcon(
                QtWidgets.QStyle.StandardPixmap.SP_FileIcon
            ),
        )
        self._vid_fn_button.clicked.connect(self.on_vid_fn_button_clicked)

        self._but_fullscreen.clicked.connect(
            lambda: self._gallery_window.setFullScreen(True)
        )
        self._but_close.clicked.connect(self.close)
        self._but_reset.clicked.connect(self.on_reset_settings_clicked)

        self._cb_show_slides_frame.stateChanged.connect(
            self.on_show_slides_frame_cb_changed
        )

    def on_auto_quit_cb_changed(self):
        self._gallery_window._auto_quit = self._auto_quit_cb.isChecked()

    def on_timer_animation_enabled_changed(self):
        enabled = self._timer_animation_cb.isChecked()
        self._gallery_window.setTimerAnimationEnabled(enabled)
        self._timer_animation_zoom.setEnabled(enabled)
        self._timer_animation_start_seconds.setEnabled(enabled)

    def on_timer_animation_settings_changed(self):
        self._gallery_window.setTimerAnimationZoom(
            self._timer_animation_zoom.value()
        )
        self._gallery_window.setTimerAnimationStartSeconds(
            self._timer_animation_start_seconds.value()
        )

    def on_timer_visible_cb_changed(self):
        if self._visible_timer_cb.isChecked():
            self._gallery_window._timerWidget.show()
        else:
            self._gallery_window._timerWidget.hide()

    def on_show_slides_frame_cb_changed(self):
        if self._cb_show_slides_frame.isChecked():
            self._gallery_window._slidesWidget.showFrame(True)
        else:
            self._gallery_window._slidesWidget.showFrame(False)

    def on_vid_fn_button_clicked(self):
        (choice, _) = QtWidgets.QFileDialog.getOpenFileName(parent=self)
        if choice:
            self._vid_fn_label.setText(choice)

    def on_music_fn_button_clicked(self):
        (choice, _) = QtWidgets.QFileDialog.getOpenFileName(parent=self)
        if choice:
            self._music_fn_label.setText(choice)

    def on_music_play_button_clicked(self, checked):
        if (
            self._gallery_window._music_player.playbackState()
            == QtMultimedia.QMediaPlayer.PlaybackState.StoppedState
        ):
            music_file = Path(self._music_fn_label.text())
            self._gallery_window._music_player.setSource(
                QtCore.QUrl.fromLocalFile(str(music_file))
            )
            self._gallery_window._music_player.play()
        else:
            self._gallery_window._music_player.stop()

    def on_music_player_state_changed(self, newstate):
        if newstate == QtMultimedia.QMediaPlayer.PlaybackState.PlayingState:
            QtCore.QTimer.singleShot(100, self.on_end_time_changed)
            self._music_play_button.setChecked(True)
        if newstate == QtMultimedia.QMediaPlayer.PlaybackState.StoppedState:
            self._music_play_button.setChecked(False)

    def on_music_position_changed(self, position):
        duration = self._gallery_window._music_player.duration()
        remaining = QtCore.QTime(0, 0, 0).addSecs(int((duration - position) / 1000))
        self._music_duration_lcd.display(remaining.toString("mm:ss"))

    def on_bg_fn_button_clicked(self):
        (choice, _) = QtWidgets.QFileDialog.getOpenFileName(parent=self)
        if choice:
            bg_pic = Path(choice)
            self._bg_fn_label.setText(choice)
            self._gallery_window.set_background_picture(bg_pic)

    def on_corner_button_clicked(self):
        number = int(self.sender().text())
        self._gallery_window.setTimerCorner(number)

    def on_padding_x_value_changed(self):
        x = self._padding_x_slider.value()
        self._gallery_window.setTimerPaddingX(x)

    def on_padding_y_value_changed(self):
        y = self._padding_y_slider.value()
        self._gallery_window.setTimerPaddingY(y)

    def on_font_changed(self):
        try:
            font_size = int(self._font_size_input.text())
        except ValueError:
            font_size = 10
        font_name = self._font_select.currentText()
        font = QtGui.QFont(font_name, font_size)
        self._gallery_window.setTimerFont(font)

    def on_font_color_button_clicked(self):
        color = QtWidgets.QColorDialog.getColor(self._timer_color)
        self._timer_color = color
        self._font_color_button.setStyleSheet(
            f"background-color: {self._timer_color.name()}"
        )
        self._gallery_window._timerWidget.setFontColor(self._timer_color)

    def on_dir_button_clicked(self):
        choice = QtWidgets.QFileDialog.getExistingDirectory(parent=self)
        if choice:
            folder = Path(choice)
            self._dir_label.setText(choice)
            self.on_pause_changed()
            self._gallery_window._slidesWidget.start(folder)
            self._gallery_window._slidesWidget.show()

    def on_slideshow_padding_changed(self):
        padding = self._slideshow_paddings.text()
        try:
            padding_values = [int(p.strip()) for p in padding.split()]
        except ValueError:
            self._slideshow_paddings.setText("0 0 0 0")
            padding_values = [0, 0, 0, 0]
        self._gallery_window._slidesWidget._view.setSlideShowPaddings(padding_values)

    def on_end_time_changed(self):
        text = self._end_time_input.text()
        try:
            current_time = datetime.datetime.now()
            end_time = datetime.datetime.combine(
                current_time.date(), datetime.time.fromisoformat(text)
            )
            diff_seconds = (end_time - current_time).total_seconds()
            if diff_seconds < 0:
                end_time = end_time + datetime.timedelta(days=1)
            self._gallery_window.setRemainingMusicTime(diff_seconds)
            self._gallery_window._timerWidget.start(end_time)
        except ValueError:
            self._end_time_input.setText("10:00:00")

    def on_pause_changed(self):
        text = self._pause_input.text()
        try:
            pause_s = int(text)
            self._gallery_window._slidesWidget.set_pause(pause_s)
            self._gallery_window._slidesWidget.show()
        except ValueError:
            self._gallery_window._slidesWidget.set_pause(99999)
            self._gallery_window._slidesWidget.show()

    def closeEvent(self, event):
        self._gallery_window.close()
        event.accept()
