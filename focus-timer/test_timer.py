import unittest
from PySide6.QtWidgets import QApplication
from timer import Countdown, Stopwatch, Main

class TimerTests(unittest.TestCase):
    def test_pause_resume_reset_and_suspend(self):
        t = [100.0]
        c = Countdown(60, lambda: t[0])
        c.start(); t[0] += 10.2
        self.assertEqual(c.text(), '00:50')
        c.pause(); left = c.remaining(); t[0] += 100
        self.assertEqual(c.remaining(), left)
        c.start(); t[0] += 1000
        self.assertTrue(c.tick()); self.assertFalse(c.tick())
        self.assertEqual(c.text(), '00:00')
        c.reset(); self.assertEqual(c.remaining(), 60)
    def test_stopwatch(self):
        t = [100.0]
        c = Stopwatch(lambda: t[0])
        self.assertEqual(c.text(), '00:00')
        c.start(); t[0] += 61.9
        self.assertEqual(c.text(), '01:01')
        c.pause(); saved = c.elapsed(); t[0] += 100
        self.assertEqual(c.elapsed(), saved)
        c.start(); t[0] += 3600
        self.assertEqual(c.text(), '01:01:01')
        c.reset(); self.assertFalse(c.running)
        self.assertEqual(c.elapsed(), 0)
    def test_ui(self):
        app = QApplication.instance() or QApplication([])
        w = Main(); w.set_mode(0); w.show(); app.processEvents()
        w.model.reset(60); w.toggle(); self.assertIsNotNone(w.model.deadline)
        w.compact(); self.assertTrue(w.mini.isVisible()); self.assertFalse(w.isVisible())
        w.layout_picker.setCurrentIndex(1); self.assertTrue(w.mini.label.isVisible())
        self.assertTrue(w.mini.dial.isHidden())
        self.assertFalse(w.mini.reset_button.isVisible())
        self.assertEqual(w.mini.play.accessibleName(), 'Pause')
        w.toggle(); self.assertIsNone(w.model.deadline)
        self.assertTrue(w.mini.reset_button.isVisible())
        self.assertEqual(w.mini.play.accessibleName(), 'Resume')
        self.assertTrue(w.mini.header.isVisible())
        self.assertTrue(w.mini.controls.isVisible())
        self.assertEqual(w.mini.width(), 210)
        w.reset(); self.assertEqual(w.model.remaining(), 60)
        w.mini.grab().save('/tmp/focus-timer-bar.png')
        w.layout_picker.setCurrentIndex(0); w.mini.grab().save('/tmp/focus-timer-square.png')
        w.restore(); self.assertFalse(w.mini.isVisible())
        w.set_mode(1)
        self.assertIs(w.mini.dial.model, w.stopwatch)
        self.assertTrue(all(spin.isHidden() for spin in w.inputs))
        w.toggle(); self.assertTrue(w.stopwatch.running)
        w.set_mode(0); w.toggle()
        self.assertTrue(w.stopwatch.running)
        self.assertIsNotNone(w.timer_model.deadline)
        w.set_mode(1); w.toggle()
        self.assertFalse(w.stopwatch.running)
        self.assertIsNotNone(w.timer_model.deadline)
        self.assertEqual(w.play.text(), 'Resume')
        w.reset(); self.assertEqual(w.stopwatch.elapsed(), 0)
        self.assertIsNotNone(w.timer_model.deadline)
        # Countdown completion must still be processed on the stopwatch page.
        w.timer_model.deadline = w.timer_model.now() - 1
        from unittest.mock import patch
        with patch.object(w.tray, 'showMessage') as notify:
            w.refresh(); w.refresh()
            self.assertEqual(notify.call_count, 1)
        w.stopwatch.accumulated = 125
        w.refresh()
        w.grab().save('/tmp/focus-stopwatch-main.png')
        w.compact()
        w.mini.grab().save('/tmp/focus-stopwatch-ring.png')
        w.layout_picker.setCurrentIndex(1)
        w.mini.grab().save('/tmp/focus-stopwatch-bar.png')
        w.close()

if __name__ == '__main__': unittest.main()
