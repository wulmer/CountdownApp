import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import QtCore, QtGui, QtWidgets

from countdownapp.gallery import GalleryCountdownWindow


class GallerySettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def make_settings(self, path: Path) -> QtCore.QSettings:
        return QtCore.QSettings(str(path), QtCore.QSettings.Format.IniFormat)

    def test_defaults_are_used_when_settings_are_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            window = GalleryCountdownWindow(
                self.make_settings(Path(tmpdir) / "settings.ini")
            )
            try:
                config = window._config_window
                self.assertEqual(config._end_time_input.text(), "10:00:00")
                self.assertEqual(config._padding_x_slider.value(), 20)
                self.assertEqual(config._padding_y_slider.value(), 20)
                self.assertEqual(config._timer_animation_zoom.value(), 120)
                self.assertEqual(config._timer_animation_start_seconds.value(), 60)
                self.assertEqual(window._timerCorner, 3)
            finally:
                window.close()

    def test_preferences_round_trip_across_window_instances(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            settings_path = root / "settings.ini"
            media_dir = root / "slides"
            media_dir.mkdir()
            image_path = media_dir / "slide.png"
            image_path.write_bytes(b"test image placeholder")
            music_path = root / "music.mp3"
            music_path.write_bytes(b"test audio placeholder")

            first_window = GalleryCountdownWindow(self.make_settings(settings_path))
            config = first_window._config_window
            config._end_time_input.setText("13:14:15")
            config._visible_timer_cb.setChecked(False)
            config._font_size_input.setText("144")
            config._padding_x_slider.setValue(35)
            config._timer_animation_zoom.setValue(150)
            config._timer_animation_start_seconds.setValue(90)
            config._music_fn_label.setText(str(music_path))
            config._dir_label.setText(str(media_dir))
            config._slideshow_paddings.setText("5 20 5 10")
            config._gallery_window.setTimerCorner(7)
            config._timer_color = QtGui.QColor("#123456")
            first_window.close()

            second_window = GalleryCountdownWindow(self.make_settings(settings_path))
            try:
                restored = second_window._config_window
                self.assertEqual(restored._end_time_input.text(), "13:14:15")
                self.assertFalse(restored._visible_timer_cb.isChecked())
                self.assertEqual(restored._font_size_input.text(), "144")
                self.assertEqual(restored._padding_x_slider.value(), 35)
                self.assertEqual(restored._timer_animation_zoom.value(), 150)
                self.assertEqual(restored._timer_animation_start_seconds.value(), 90)
                self.assertEqual(restored._music_fn_label.text(), str(music_path))
                self.assertEqual(restored._dir_label.text(), str(media_dir))
                self.assertEqual(restored._slideshow_paddings.text(), "5 20 5 10")
                self.assertEqual(second_window._timerCorner, 7)
                self.assertEqual(restored._timer_color.name(), "#123456")
                self.assertTrue(second_window._timerWidget.isHidden())
            finally:
                second_window.close()

    def test_invalid_values_fall_back_without_discarding_valid_preferences(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            settings = self.make_settings(Path(tmpdir) / "settings.ini")
            settings.setValue("version", 1)
            settings.setValue("end_time", "not a time")
            settings.setValue("timer_corner", 5)
            settings.setValue("padding_x", 10000)
            settings.setValue("font_size", "huge")
            settings.setValue("animation_zoom", 175)
            settings.setValue("music_file", str(Path(tmpdir) / "missing.mp3"))
            settings.setValue("slideshow_dir", str(Path(tmpdir) / "missing-slides"))
            settings.sync()

            window = GalleryCountdownWindow(settings)
            try:
                config = window._config_window
                self.assertEqual(config._end_time_input.text(), "10:00:00")
                self.assertEqual(window._timerCorner, 3)
                self.assertEqual(config._padding_x_slider.value(), 20)
                self.assertEqual(config._font_size_input.text(), "180")
                self.assertEqual(config._timer_animation_zoom.value(), 175)
                self.assertEqual(config._music_fn_label.text(), "")
                self.assertEqual(config._dir_label.text(), "")
            finally:
                window.close()

    def test_malformed_settings_file_falls_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            settings_path = Path(tmpdir) / "settings.ini"
            settings_path.write_text("[General\nend_time=13:14:15\n", encoding="utf-8")
            window = GalleryCountdownWindow(self.make_settings(settings_path))
            try:
                self.assertEqual(
                    window._config_window._end_time_input.text(), "10:00:00"
                )
                self.assertEqual(window._config_window._padding_x_slider.value(), 20)
            finally:
                window.close()

            recovered_window = GalleryCountdownWindow(self.make_settings(settings_path))
            try:
                self.assertEqual(
                    recovered_window._config_window._end_time_input.text(),
                    "10:00:00",
                )
            finally:
                recovered_window.close()

    def test_reset_requires_confirmation_and_persists_factory_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            settings = self.make_settings(Path(tmpdir) / "settings.ini")
            window = GalleryCountdownWindow(settings)
            config = window._config_window
            config._end_time_input.setText("13:14:15")
            config._visible_timer_cb.setChecked(False)
            config._font_size_input.setText("144")
            config._music_fn_label.setText("old-music.mp3")

            self.assertEqual(config._but_reset.text(), "Zurücksetzen")
            self.assertEqual(config._but_close.text(), "Beenden")

            with patch(
                "countdownapp.gallery.QtWidgets.QMessageBox.question",
                return_value=QtWidgets.QMessageBox.StandardButton.No,
            ):
                config._but_reset.click()
            self.assertEqual(config._end_time_input.text(), "13:14:15")

            with patch(
                "countdownapp.gallery.QtWidgets.QMessageBox.question",
                return_value=QtWidgets.QMessageBox.StandardButton.Yes,
            ):
                config._but_reset.click()

            try:
                self.assertEqual(config._end_time_input.text(), "10:00:00")
                self.assertTrue(config._visible_timer_cb.isChecked())
                self.assertEqual(config._font_size_input.text(), "180")
                self.assertEqual(config._music_fn_label.text(), "")
                self.assertEqual(window._timerCorner, 3)
                self.assertIsNone(window._slidesWidget._view._bg_pic)
                settings.sync()
                self.assertEqual(settings.value("end_time", type=str), "10:00:00")
                self.assertEqual(settings.value("music_file", type=str), "")
            finally:
                window.close()


if __name__ == "__main__":
    unittest.main()
