import datetime
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import QtCore, QtWidgets

from countdownapp.gallery import GalleryCountdownWindow
from countdownapp.timer import CountdownTimer


class CountdownTimerAnimationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        self.parent = QtWidgets.QWidget()
        self.timer = CountdownTimer(self.parent)
        self.timer._active = True
        self.now = datetime.datetime(2026, 1, 1)

    def tearDown(self):
        self.timer.cancel()
        self.parent.close()

    def tick(self, seconds: int):
        self.timer._end_time = self.now + datetime.timedelta(seconds=seconds)
        with patch("countdownapp.timer.datetime.datetime") as clock:
            clock.now.return_value = self.now
            self.timer._update_countdown()

    def finish_animation(self, index: int):
        animation = self.timer._digit_animations[index]
        animation.setCurrentTime(animation.duration())

    def test_rollover_keeps_tens_digit_visible_until_it_changes(self):
        self.tick(11)
        self.tick(10)
        self.assertEqual(self.timer.text(), "00:10")
        self.assertEqual(self.timer._digit_scales[3], 1.0)
        self.finish_animation(3)
        self.assertEqual(self.timer._digit_opacities[3], 0.0)

        self.tick(9)
        self.assertEqual(self.timer.text(), "00:09")
        self.assertGreater(self.timer._digit_scales[3], 1.0)
        self.finish_animation(3)
        self.finish_animation(4)
        self.assertEqual(self.timer._digit_scales[3], 1.0)
        self.assertEqual(self.timer._digit_opacities[3], 1.0)
        self.assertEqual(self.timer._digit_opacities[4], 0.0)

        self.tick(8)
        self.assertNotIn(3, self.timer._digit_opacities)

    def test_hour_rollover_fades_disappearing_digits(self):
        self.timer.setAnimationStartSeconds(7200)
        self.tick(3601)
        self.tick(3600)
        self.assertEqual(self.timer.text(), "01:00:00")
        for index in (0, 1, 3, 4, 6, 7):
            self.finish_animation(index)
            self.assertEqual(self.timer._digit_opacities[index], 0.0)

        self.tick(3599)
        self.assertEqual(self.timer.text(), "59:59")
        self.finish_animation(0)
        self.assertEqual(self.timer._digit_opacities[0], 1.0)

    def test_zero_only_fades_the_last_digit(self):
        self.tick(1)
        self.tick(0)
        self.assertEqual(self.timer.text(), "00:00")
        self.assertEqual(set(self.timer._digit_opacities), {4})
        self.finish_animation(4)
        self.assertEqual(self.timer._digit_opacities[4], 0.0)

    def test_animation_starts_at_default_and_configured_second(self):
        self.tick(62)
        self.tick(61)
        self.assertFalse(self.timer._digit_animations)
        self.tick(60)
        self.assertTrue(self.timer._digit_animations)
        self.assertEqual(self.timer._digit_animations[4].duration(), 750)

        self.timer.setAnimationStartSeconds(17)
        self.tick(19)
        self.tick(18)
        self.assertFalse(self.timer._digit_opacities)
        self.tick(17)
        self.assertTrue(self.timer._digit_opacities)

    def test_configuration_updates_animation_start_in_seconds(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            settings = QtCore.QSettings(
                str(Path(tmpdir) / "settings.ini"),
                QtCore.QSettings.Format.IniFormat,
            )
            window = GalleryCountdownWindow(settings)
            try:
                self.assertIsNone(
                    window._config_window.findChild(
                        QtWidgets.QSpinBox, "_timer_animation_duration"
                    )
                )
                control = window._config_window._timer_animation_start_seconds
                self.assertEqual(control.value(), 60)
                self.assertEqual(control.suffix(), " s")
                self.assertEqual(window._timerWidget._animation_start_seconds, 60)
                control.setValue(17)
                self.assertEqual(window._timerWidget._animation_start_seconds, 17)
                window._config_window._timer_animation_cb.setChecked(False)
                self.assertFalse(control.isEnabled())
                window._config_window._timer_animation_cb.setChecked(True)
                self.assertTrue(control.isEnabled())
            finally:
                window.close()


if __name__ == "__main__":
    unittest.main()
